"""Вызовы WinAPI: защита окон от захвата, сквозные клики, фокус, основное аудиоустройство."""
from __future__ import annotations

import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")

WDA_NONE = 0x00
WDA_EXCLUDEFROMCAPTURE = 0x11  # Windows 10 2004 и новее
GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
DWMWA_TRANSITIONS_FORCEDISABLED = 3
DWMWA_CLOAKED = 14
GW_HWNDNEXT = 2

user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.SetWindowDisplayAffinity.restype = wintypes.BOOL
user32.GetWindowDisplayAffinity.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowDisplayAffinity.restype = wintypes.BOOL
# В 32-битном Python функций с суффиксом Ptr нет.
_get_style = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
_set_style = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
_get_style.argtypes = [wintypes.HWND, ctypes.c_int]
_get_style.restype = ctypes.c_ssize_t
_set_style.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
_set_style.restype = ctypes.c_ssize_t
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetWindow.restype = wintypes.HWND
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsWindow.argtypes = [wintypes.HWND]
dwmapi.DwmGetWindowAttribute.argtypes = [
    wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
]
dwmapi.DwmSetWindowAttribute.argtypes = [
    wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
]


def set_capture_hidden(hwnd: int, hidden: bool) -> bool:
    """Скрывает окно от захвата экрана и проверяет, что Windows это применила."""
    wanted = WDA_EXCLUDEFROMCAPTURE if hidden else WDA_NONE
    user32.SetWindowDisplayAffinity(hwnd, wanted)
    actual = wintypes.DWORD()
    return bool(user32.GetWindowDisplayAffinity(hwnd, ctypes.byref(actual))) and (
        actual.value == wanted
    )


def is_capture_hidden(hwnd: int) -> bool:
    actual = wintypes.DWORD()
    user32.GetWindowDisplayAffinity(hwnd, ctypes.byref(actual))
    return actual.value == WDA_EXCLUDEFROMCAPTURE


GCL_STYLE, CS_DROPSHADOW = -26, 0x20000
user32.GetClassLongW.restype = wintypes.DWORD
user32.GetClassLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetClassLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]


def set_click_through(hwnd: int, enabled: bool) -> None:
    style = _get_style(hwnd, GWL_EXSTYLE) | WS_EX_LAYERED
    style = style | WS_EX_TRANSPARENT if enabled else style & ~WS_EX_TRANSPARENT
    _set_style(hwnd, GWL_EXSTYLE, style)


def is_click_through(hwnd: int) -> bool:
    return bool(_get_style(hwnd, GWL_EXSTYLE) & WS_EX_TRANSPARENT)


def remove_shadow(hwnd: int) -> None:
    """Тень меню и подсказок Windows рисует отдельным окном, и в записи экрана оно было бы видно."""
    style = user32.GetClassLongW(hwnd, GCL_STYLE)
    if style & CS_DROPSHADOW:
        user32.SetClassLongW(hwnd, GCL_STYLE, style & ~CS_DROPSHADOW)


def disable_animation(hwnd: int) -> None:
    value = ctypes.c_int(1)
    dwmapi.DwmSetWindowAttribute(
        hwnd, DWMWA_TRANSITIONS_FORCEDISABLED, ctypes.byref(value), ctypes.sizeof(value)
    )


def foreground() -> int:
    """Окно, которое сейчас получает нажатия клавиш."""
    return user32.GetForegroundWindow() or 0


def give_focus(hwnd: int) -> None:
    if user32.IsWindow(hwnd):
        user32.SetForegroundWindow(hwnd)


def release_focus(hwnd: int) -> None:
    """Отдаёт клавиатуру следующему окну, если сейчас её держит hwnd."""
    if user32.GetForegroundWindow() != hwnd:
        return
    other = user32.GetWindow(hwnd, GW_HWNDNEXT)
    while other:
        cloaked = wintypes.DWORD()  # окна других рабочих столов «видимы», но скрыты
        dwmapi.DwmGetWindowAttribute(other, DWMWA_CLOAKED, ctypes.byref(cloaked), 4)
        if (
            user32.IsWindowVisible(other)
            and not user32.IsIconic(other)
            and not cloaked.value
            and not _get_style(other, GWL_EXSTYLE) & (WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT)
        ):
            user32.SetForegroundWindow(other)
            return
        other = user32.GetWindow(other, GW_HWNDNEXT)


class _Guid(ctypes.Structure):
    _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD),
                ("d", ctypes.c_ubyte * 8)]


def _guid(text: str) -> _Guid:
    value = _Guid()
    ole32.CLSIDFromString(text, ctypes.byref(value))
    return value


ole32 = ctypes.WinDLL("ole32")
ole32.CLSIDFromString.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p]
ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
ole32.CoCreateInstance.argtypes = [
    ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
]
ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
_ENUMERATOR = _guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
_IENUMERATOR = _guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")


def _method(obj: ctypes.c_void_p, index: int, *types):
    """Метод COM-объекта по номеру в таблице."""
    table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    call = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *types)(table[index])
    return lambda *args: call(obj, *args)


def com_start() -> None:
    ole32.CoInitializeEx(None, 0)


def com_stop() -> None:
    ole32.CoUninitialize()


def default_audio_id(capture: bool = False) -> str:
    """ID основного устройства вывода (или микрофона). Пусто, если его нет.

    Нужен, чтобы заметить смену наушников: сам поток захвата о ней не сообщает.
    Поток, из которого вызвано, должен выполнить com_start().
    """
    enumerator, device, name = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    if ole32.CoCreateInstance(ctypes.byref(_ENUMERATOR), None, 23, ctypes.byref(_IENUMERATOR),
                              ctypes.byref(enumerator)):
        return ""
    try:
        get_default = _method(enumerator, 4, ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
        if get_default(int(capture), 0, ctypes.byref(device)) or not device:
            return ""
        try:
            if _method(device, 5, ctypes.c_void_p)(ctypes.byref(name)) or not name:
                return ""
            text = ctypes.wstring_at(name)
            ole32.CoTaskMemFree(name)
            return text
        finally:
            _method(device, 2)()
    finally:
        _method(enumerator, 2)()


_kernel = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel.CreateMutexW.restype = _kernel.OpenMutexW.restype = wintypes.HANDLE
_kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
_kernel.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
_kernel.CloseHandle.argtypes = [wintypes.HANDLE]


def mark_running(name: str) -> int:
    """Именованный мьютекс живёт до unmark() или до выхода из процесса."""
    return _kernel.CreateMutexW(None, False, name)


def unmark(handle: int) -> None:
    _kernel.CloseHandle(handle)


def is_marked(name: str) -> bool:
    handle = _kernel.OpenMutexW(0x100000, False, name)  # SYNCHRONIZE
    if handle:
        _kernel.CloseHandle(handle)
    return bool(handle)
