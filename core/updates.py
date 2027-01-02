"""Обновление установленной программы: проверка, загрузка и запуск установщика.

Файл берётся только из релизов проекта и запускается, только если его SHA-256 совпал
с указанным на GitHub. Ничего о пользователе не отправляется.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import logging
import re
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path

import httpx
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from core.config import DATA_DIR, FROZEN
from core.i18n import t
from core.version import APP_VERSION

# Номер проекта на GitHub постоянный. Имя владельца можно сменить, а старое может занять чужой.
RELEASES = "https://api.github.com/repositories/1519215481/releases"
FOLDER = DATA_DIR / "updates"
MAX_BYTES = 300_000_000
FIRST_CHECK = 15_000            # мс: не мешать запуску
NEXT_CHECK = 6 * 60 * 60 * 1000

log = logging.getLogger("overlay")


def installed() -> bool:
    """Обновлять можно только то, что поставил установщик."""
    return FROZEN and (Path(sys.executable).parent / "unins000.exe").exists()


def _numbers(version: str) -> tuple[int, ...]:
    found = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version)
    return tuple(map(int, found.groups())) if found else ()


def _sha256(path: Path) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def pending() -> dict:
    """Скачанное обновление новее этой версии: {"version", "file", "sha256", "tried"} или {}."""
    try:
        info = json.loads((FOLDER / "ready.json").read_text(encoding="utf-8"))
        path = FOLDER / Path(info["file"]).name
        if _numbers(info["version"]) > _numbers(APP_VERSION) and _sha256(path) == info["sha256"]:
            return info
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {}


def clean() -> None:
    """Удаляет уже установленное или повреждённое."""
    if FOLDER.exists() and not pending():
        for path in FOLDER.iterdir():
            try:
                path.unlink()
            except OSError:  # установщик ещё завершается, удалится в следующий раз
                pass


def install(info: dict) -> bool:
    """Запускает установщик. После этого программа должна сразу закрыться."""
    # Если установка сорвётся, при следующем запуске она не начнётся сама ещё раз.
    _write(info | {"tried": True})
    ctypes.windll.kernel32.SetDllDirectoryW(None)  # иначе установщик унаследует папку программы
    try:
        subprocess.Popen(
            [
                str(FOLDER / Path(info["file"]).name), "/SILENT", "/SUPPRESSMSGBOXES",
                "/NORESTART", "/RELAUNCH=1", f"/DIR={Path(sys.executable).parent}",
            ],
            cwd=tempfile.gettempdir(),
        )
    except OSError as exc:
        log.error("Установщик не запустился: %s", exc)
        return False
    return True


def _write(info: dict) -> None:
    (FOLDER / "ready.json").write_text(json.dumps(info), encoding="utf-8")


def fetch(started: Callable[[str], None]) -> str:
    """Скачивает новую версию, если она есть. Возвращает её номер или пустую строку."""
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        reply = client.get(f"{RELEASES}/latest")
        reply.raise_for_status()
        release = reply.json()
        numbers = _numbers(release["tag_name"])
        if not numbers or numbers <= _numbers(APP_VERSION):
            return ""
        version = ".".join(map(str, numbers))
        if pending().get("version") == version:
            return version
        name = f"Marginel-Setup-{version}.exe"
        asset = next((a for a in release["assets"] if a["name"] == name), None)
        digest = (asset or {}).get("digest") or ""
        if not digest.startswith("sha256:") or not isinstance(asset["id"], int):
            raise ValueError(f"no verifiable installer in {release['tag_name']}")
        started(version)
        FOLDER.mkdir(parents=True, exist_ok=True)
        part, size, found = FOLDER / "download.part", 0, hashlib.sha256()
        request = client.stream(
            "GET", f"{RELEASES}/assets/{asset['id']}",
            headers={"accept": "application/octet-stream"},  # сам файл, а не его описание
        )
        with request as stream, open(part, "wb") as out:
            stream.raise_for_status()
            for block in stream.iter_bytes(1 << 16):
                size += len(block)
                if size > MAX_BYTES:
                    raise ValueError("installer is too large")
                found.update(block)
                out.write(block)
    sha256 = digest.removeprefix("sha256:").lower()
    if found.hexdigest() != sha256:
        part.unlink(missing_ok=True)
        raise ValueError("checksum mismatch")
    part.replace(FOLDER / name)
    _write({"version": version, "file": name, "sha256": sha256, "tried": False})
    return version


class Updater(QObject):
    """Проверяет обновления в фоне: вскоре после запуска и каждые шесть часов."""

    status = pyqtSignal(str)  # что показать в настройке
    ready = pyqtSignal(str)   # версия скачана и проверена

    def __init__(self, enabled: Callable[[], bool], parent: QObject | None = None):
        super().__init__(parent)
        self._enabled = enabled
        self._busy = threading.Lock()
        self._timer = QTimer(self, interval=NEXT_CHECK)
        self._timer.timeout.connect(self._automatic)

    def start(self) -> None:
        QTimer.singleShot(FIRST_CHECK, self._automatic)
        self._timer.start()

    def _automatic(self) -> None:
        if self._enabled():
            self.check()

    def check(self) -> None:
        if self._busy.acquire(blocking=False):
            self.status.emit(t("Проверяю обновления…"))
            threading.Thread(target=self._work, daemon=True).start()

    def _work(self) -> None:
        version = ""
        try:
            version = fetch(lambda v: self.status.emit(t("Скачиваю версию {0}…", v)))
            text = (
                t("Версия {0} готова к установке.", version) if version
                else t("У вас последняя версия.")
            )
        except httpx.HTTPError as exc:
            log.warning("Обновление: %r", exc)
            text = t("Нет связи с GitHub. Проверю позже.")
        except Exception as exc:  # любой сбой обновления не должен мешать работе
            log.warning("Обновление: %r", exc)
            text = t("Не удалось скачать обновление. Проверю позже.")
        finally:
            self._busy.release()
        try:
            self.status.emit(text)
            if version:
                self.ready.emit(version)
        except RuntimeError:  # программа уже закрывается
            pass
