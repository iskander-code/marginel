"""Проверка кода из ответа: отдельный процесс с пониженными правами, пределом времени и памяти.

Процесс запускается на низком уровне целостности Windows: он не может менять и удалять файлы
пользователя, пишет только в свою временную папку. Читать файлы и выходить в сеть он может,
поэтому код запускается только по нажатию кнопки, а ключи в его окружение не попадают.
"""
from __future__ import annotations

import ctypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import winreg
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from core.config import FROZEN
from core.i18n import t

LANGUAGES = {
    "python": "python", "py": "python", "python3": "python",
    "js": "js", "javascript": "js", "node": "js",
}
SECONDS = 5.0
OUTPUT = 64 * 1024         # байт вывода, после которых процесс останавливается
SHOWN_LINES, SHOWN_CHARS = 10, 600
DETAILS = 3000             # сколько текста ошибки уходит модели
MEMORY = 1024 ** 3
PROCESSES = 8
_KEEP = (  # остальное окружение программе не нужно, а в нём бывают ключи
    "SystemRoot", "SystemDrive", "ComSpec", "PATHEXT", "ProgramFiles", "ProgramData",
    "USERPROFILE", "APPDATA", "LOCALAPPDATA", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
)
_SUSPENDED = 0x4


@dataclass
class Run:
    """Чем закончилась проверка. state: running | ok | error | missing (запустить нечем)."""

    state: str = "running"
    output: str = ""   # что напечатала программа, коротко
    error: str = ""    # одна строка для человека
    details: str = ""  # полный текст ошибки для модели


# --- чем запускать ---------------------------------------------------------


def _on_path(name: str) -> str:
    """Ищет программу в PATH, пропуская заглушки, которые открывают Microsoft Store."""
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        if folder and "windowsapps" not in folder.lower():
            found = shutil.which(name, path=folder)
            if found and Path(found).is_absolute():
                return found
    return ""


def _registered_python() -> str:
    """Python, установленный без галочки «Add to PATH»."""
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, r"Software\Python\PythonCore") as core:
                names = [winreg.EnumKey(core, n) for n in range(winreg.QueryInfoKey(core)[0])]
                names.sort(key=lambda n: [int(x) for x in re.findall(r"\d+", n)], reverse=True)
                for name in names:
                    try:
                        folder = winreg.QueryValue(core, rf"{name}\InstallPath")
                    except OSError:
                        continue
                    path = Path(folder) / "python.exe"
                    if path.is_file():
                        return str(path)
        except OSError:
            continue
    return ""


def interpreter(language: str) -> str:
    """Полный путь к python или node. Пусто — на компьютере его нет."""
    if language == "js":
        return _on_path("node.exe")
    if not FROZEN:
        return getattr(sys, "_base_executable", "") or sys.executable
    return _on_path("python.exe") or _registered_python()


# --- права и пределы -------------------------------------------------------

_kernel = ctypes.WinDLL("kernel32", use_last_error=True)
_advapi = ctypes.WinDLL("advapi32", use_last_error=True)
_ntdll = ctypes.WinDLL("ntdll")
_kernel.CreateJobObjectW.restype = wintypes.HANDLE
_kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
_kernel.SetInformationJobObject.argtypes = [
    wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
]
_kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
_kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
_kernel.CloseHandle.argtypes = [wintypes.HANDLE]
_kernel.LocalFree.argtypes = [ctypes.c_void_p]
_kernel.SetDllDirectoryW.argtypes = [wintypes.LPCWSTR]
_advapi.OpenProcessToken.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE),
]
_advapi.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
_advapi.GetLengthSid.argtypes = [ctypes.c_void_p]
_advapi.SetTokenInformation.argtypes = [
    wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
]
_ntdll.NtResumeProcess.argtypes = [wintypes.HANDLE]


class _Basic(ctypes.Structure):
    _fields_ = [
        ("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", wintypes.DWORD),
        ("min_set", ctypes.c_size_t), ("max_set", ctypes.c_size_t),
        ("processes", wintypes.DWORD), ("affinity", ctypes.c_size_t),
        ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD),
    ]


class _Limits(ctypes.Structure):
    _fields_ = [
        ("basic", _Basic), ("io", ctypes.c_uint64 * 6), ("process_memory", ctypes.c_size_t),
        ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t),
        ("peak_job", ctypes.c_size_t),
    ]


class _Label(ctypes.Structure):
    _fields_ = [("sid", ctypes.c_void_p), ("attributes", wintypes.DWORD)]


def _check(done) -> None:
    if not done:
        raise ctypes.WinError(ctypes.get_last_error())


def _job() -> int:
    """Закроется — завершатся и программа, и всё, что она запустила."""
    job = _kernel.CreateJobObjectW(None, None)
    _check(job)
    limits = _Limits()
    # KILL_ON_JOB_CLOSE | DIE_ON_UNHANDLED_EXCEPTION | JOB_MEMORY | ACTIVE_PROCESS
    limits.basic.flags = 0x2000 | 0x400 | 0x200 | 0x8
    limits.basic.processes, limits.job_memory = PROCESSES, MEMORY
    _check(_kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
    return job


def _lower(process: int) -> None:
    """Низкий уровень целостности: писать в файлы и окна пользователя процесс не может."""
    token, sid = wintypes.HANDLE(), ctypes.c_void_p()
    _check(_advapi.OpenProcessToken(process, 0x80 | 0x8, ctypes.byref(token)))
    try:
        _check(_advapi.ConvertStringSidToSidW("S-1-16-4096", ctypes.byref(sid)))
        label = _Label(sid, 0x20)  # SE_GROUP_INTEGRITY
        size = ctypes.sizeof(label) + _advapi.GetLengthSid(sid)
        _check(_advapi.SetTokenInformation(token, 25, ctypes.byref(label), size))
    finally:
        _kernel.LocalFree(sid)
        _kernel.CloseHandle(token)


def _environment(folder: str) -> dict[str, str]:
    own = str(getattr(sys, "_MEIPASS", "")).lower()
    path = [
        p for p in os.environ.get("PATH", "").split(os.pathsep)
        if p and not (own and p.lower().startswith(own))
    ]
    return {
        **{name: os.environ[name] for name in _KEEP if name in os.environ},
        "PATH": os.pathsep.join(path), "TEMP": folder, "TMP": folder,
        "MPLBACKEND": "Agg",  # график в отдельном окне был бы виден в записи экрана
        "NO_COLOR": "1",
    }


# --- запуск ----------------------------------------------------------------


def _clean(text: str, folder: str) -> str:
    """Убирает из вывода пути с именем пользователя: текст ошибки уходит модели."""
    for path, name in ((folder + os.sep, ""), (folder, ""), (str(Path.home()), "~")):
        # В сообщениях Python косая черта двойная, у Node бывает прямая.
        for form in (path.replace("\\", "\\\\"), path, path.replace("\\", "/")):
            text = re.sub(re.escape(form), lambda _: name, text, flags=re.IGNORECASE)
    return text.replace("\r\n", "\n").strip()


def _short(text: str) -> str:
    lines = text.splitlines()
    shown = "\n".join(lines[:SHOWN_LINES])[:SHOWN_CHARS]
    return shown + ("\n…" if len(shown) < len(text) else "")


def _reason(text: str) -> str:
    """Строка с самой ошибкой из трассировки Python или Node."""
    found = re.findall(r"^(?:Uncaught )?[\w.]*(?:Error|Exception|Interrupt|Exit)\b.*", text, re.M)
    lines = [line for line in text.splitlines() if line.strip()]
    line = found[-1] if found else lines[-1] if lines else ""
    return line.strip()[:300]


class CodeRunner(QThread):
    """Одна проверка. Результат приходит сигналом, окно в это время не ждёт."""

    done = pyqtSignal(object)

    def __init__(self, language: str, code: str, parent=None, seconds: float = SECONDS):
        super().__init__(parent)
        self._language, self._code, self._seconds = language, code, seconds
        self._job = 0
        self._lock = threading.Lock()
        self._cancelled = False

    def cancel(self) -> None:
        with self._lock:
            self._cancelled = True
            self._kill()

    def _kill(self) -> None:
        if self._job:
            _kernel.TerminateJobObject(self._job, 1)

    def run(self) -> None:
        try:
            result = self._run()
        except Exception as exc:
            result = Run("missing", error=t("Код не запущен: {0}", exc))
        self.done.emit(result)

    def _run(self) -> Run:
        program = interpreter(self._language)
        if not program:
            return Run("missing", error=(
                t("Для проверки JavaScript нужен Node.js, а его на компьютере нет: nodejs.org")
                if self._language == "js"
                else t("Для проверки нужен Python, а его на компьютере нет: python.org")
            ))
        with tempfile.TemporaryDirectory(prefix="marginel-", ignore_cleanup_errors=True) as folder:
            folder = os.path.realpath(folder)
            # Только в эту папку процесс с низкими правами сможет писать.
            subprocess.run(
                [Path(os.environ["SystemRoot"]) / "System32/icacls.exe", folder, "/setintegritylevel", "(OI)(CI)L"], check=True,
                capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10,
            )
            script = Path(folder) / ("main.js" if self._language == "js" else "main.py")
            script.write_text(self._code, encoding="utf-8")
            options = [] if self._language == "js" else ["-X", "utf8", "-B"]
            return self._watch([program, *options, str(script)], folder)

    def _watch(self, command: list[str], folder: str) -> Run:
        job = _job()
        try:
            process = self._start(command, folder, job)
            if process is None:
                return Run("error", error=t("Остановлено"))
            texts, full = [b"", b""], threading.Event()

            def read(number: int, pipe) -> None:
                while piece := pipe.read1(8192):
                    texts[number] += piece
                    if len(texts[number]) > OUTPUT:
                        full.set()
                        with self._lock:
                            self._kill()
                        break

            readers = [
                threading.Thread(target=read, args=(n, pipe), daemon=True)
                for n, pipe in enumerate((process.stdout, process.stderr))
            ]
            for reader in readers:
                reader.start()
            late = False
            try:
                process.wait(self._seconds)
            except subprocess.TimeoutExpired:
                late = True
            _kernel.TerminateJobObject(job, 1)  # и то, что программа оставила работать
            process.wait()
            for reader in readers:
                reader.join(2)
            process.stdout.close()
            process.stderr.close()
        finally:
            with self._lock:
                self._job = 0
            _kernel.CloseHandle(job)
        output, errors = (_clean(raw.decode("utf-8", "replace"), folder) for raw in texts)
        if full.is_set():
            error = t("Слишком много вывода, программа остановлена")
        elif late:
            error = t("Не закончилась за {0} с. Возможно, бесконечный цикл", round(self._seconds))
        elif process.returncode == 0:
            return Run("ok", _short(output))
        else:
            error = _reason(errors) or t("Программа завершилась с кодом {0}", process.returncode)
        return Run("error", _short(output), error, f"{error}\n\n{errors[-DETAILS:]}".strip())

    def _start(self, command: list[str], folder: str, job: int) -> subprocess.Popen | None:
        """Процесс стартует остановленным: до первой команды права уже снижены."""
        with self._lock:
            if self._cancelled:
                return None
            if FROZEN:  # иначе процесс искал бы библиотеки в папке программы
                _kernel.SetDllDirectoryW(None)
            try:
                process = subprocess.Popen(
                    command, cwd=folder, env=_environment(folder), stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NO_WINDOW | _SUSPENDED,
                )
            finally:
                if FROZEN:
                    _kernel.SetDllDirectoryW(getattr(sys, "_MEIPASS", None))
            try:
                handle = int(process._handle)
                _check(_kernel.AssignProcessToJobObject(job, handle))
                _lower(handle)
                if _ntdll.NtResumeProcess(handle) < 0:
                    raise OSError("NtResumeProcess")
            except BaseException:  # без защиты код не запускаем
                process.kill()
                process.wait()
                process.stdout.close()
                process.stderr.close()
                raise
            self._job = job
            return process
