"""Поиск по смыслу: эмбеддинги через OpenAI-совместимый /embeddings и их кэш на диске.

В кэше лежат только числа, без текста документов. Если сервис не ответил, материалы
по-прежнему ищутся по словам: см. KnowledgeBase.pick.
"""
from __future__ import annotations

import hashlib
import logging
import os
import threading
import time
from pathlib import Path

import httpx
from PyQt6.QtCore import QThread, pyqtSignal

from core.config import DATA_DIR
from core.i18n import t
from core.knowledge import CHUNK, OVERLAP, Document
from core.llm_client import (
    ApiError, _client, _headers, _http_error, _timeout, _url, describe_error, fetch_models,
)

log = logging.getLogger("overlay")
CACHE_DIR = DATA_DIR / "rag_cache"
BATCH = 32             # фрагментов в одном запросе
MAX_CHUNKS = 4000      # больше по смыслу не считаем: долго и дорого
QUERY_TIMEOUT = 3      # секунд: вопрос не должен ждать поиска по материалам
WAITS = 4              # сколько раз ждать, если сервис просит помедленнее
KEEP_DAYS = 90         # столько живёт кэш, к которому не обращались


def find_model(route: dict) -> str:
    """Первая модель эмбеддингов в списке провайдера: имена в программе не прописаны."""
    names = [m for m in fetch_models(route["base_url"], route["api_key"]) if "embed" in m.lower()]
    stable = [m for m in names if "preview" not in m.lower() and "exp" not in m.lower()]
    if not names:
        raise ApiError(t("у провайдера нет моделей для поиска по смыслу"))
    return (stable or names)[0]


def embed(route: dict, texts: list[str], timeout: float = 30):
    """Векторы единичной длины, по строке на текст. Блокирующий вызов."""
    import numpy as np

    response = _client(route["base_url"]).post(
        _url(route["base_url"], "embeddings"), headers=_headers(route["api_key"]),
        json={"model": route["model"], "input": texts}, timeout=_timeout(timeout),
    )
    if response.status_code != 200:
        raise _http_error(response)
    try:
        rows = sorted(response.json()["data"], key=lambda row: row.get("index", 0))
        found = np.array([row["embedding"] for row in rows], dtype=np.float32)
        if found.ndim != 2 or len(found) != len(texts) or not np.isfinite(found).all():
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ApiError(t("неожиданный ответ сервиса эмбеддингов")) from None
    return found / np.maximum(np.linalg.norm(found, axis=1, keepdims=True), 1e-9)


def _cache_path(document: Document, route: dict) -> Path:
    mark = "|".join((
        "1", document.digest, route["base_url"].rstrip("/"), route["model"], str(CHUNK), str(OVERLAP),
        hashlib.sha256("\0".join(document.chunks).encode()).hexdigest(),
    ))
    return CACHE_DIR / f"{hashlib.sha256(mark.encode()).hexdigest()[:40]}.npy"


def _load(path: Path, count: int):
    """Посчитанное раньше, возможно не до конца. None, если ничего нет или файл испорчен."""
    import numpy as np

    try:
        rows = np.load(path, allow_pickle=False)
        if rows.ndim == 2 and 0 < len(rows) <= count and rows.dtype == np.float32:
            os.utime(path)
            return rows
    except (OSError, ValueError, EOFError):
        pass
    return None


def _store(path: Path, rows) -> None:
    import numpy as np

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with tmp.open("wb") as out:
            np.save(out, rows, allow_pickle=False)
        os.replace(tmp, path)
    except OSError as exc:  # без кэша просто посчитаем ещё раз
        log.warning("Кэш материалов: %s", exc)


def prune() -> None:
    """Убирает кэш файлов, которыми давно не пользовались."""
    old = time.time() - KEEP_DAYS * 86400
    for path in CACHE_DIR.glob("*.npy"):
        try:
            if path.stat().st_mtime < old:
                path.unlink()
        except OSError:
            pass


class Indexer(QThread):
    """Считает векторы документов в фоне. До этого они ищутся по словам."""

    progress = pyqtSignal(int, int)      # готово, всего фрагментов
    done = pyqtSignal(object, int, str)  # настройки с найденной моделью, готово, ошибка

    def __init__(self, documents: list[Document], route: dict, parent=None):
        super().__init__(parent)
        self._documents, self._route = list(documents), dict(route)
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:
        ready, error = 0, ""
        try:
            prune()
            if not self._route["model"]:
                self._route["model"] = find_model(self._route)
            total = min(MAX_CHUNKS, sum(len(d.chunks) for d in self._documents))
            for document in self._documents:
                if self._cancel.is_set():
                    return
                if ready + len(document.chunks) > MAX_CHUNKS:
                    error = t("материалов слишком много, часть ищется только по словам")
                    continue
                self._index(document, ready, total)
                ready += len(document.chunks)
        except Exception as exc:
            error = describe_error(exc).splitlines()[0] if isinstance(
                exc, (ApiError, httpx.HTTPError)
            ) else t("внутренняя ошибка")
            log.warning("Поиск по смыслу: %s", type(exc).__name__)
        if not self._cancel.is_set():
            self.done.emit(self._route, ready, error)

    def _index(self, document: Document, before: int, total: int) -> None:
        import numpy as np

        path, texts = _cache_path(document, self._route), document.windows()
        rows = _load(path, len(texts))
        while (count := 0 if rows is None else len(rows)) < len(texts):
            self.progress.emit(before + count, total)
            fresh = self._embed(texts[count:count + BATCH])
            if fresh is None:
                return
            rows = fresh if rows is None else np.concatenate([rows, fresh])
            _store(path, rows)  # прерванный счёт продолжится с этого места
        if not self._cancel.is_set():
            document.vectors = rows

    def _embed(self, texts: list[str]):
        for attempt in range(WAITS + 1):
            if self._cancel.is_set():
                return None
            try:
                return embed(self._route, texts)
            except ApiError as exc:
                if exc.code != 429 or attempt == WAITS:
                    raise
                if self._cancel.wait(min(60, exc.retry_after or 15)):
                    return None
        return None
