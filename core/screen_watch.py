"""Слежение за экраном: замечает, что картинка сменилась и успокоилась.

Поток снимает крошечную серую копию монитора и сравнивает её с последней отправленной.
Полный снимок делает и отправляет уже приложение.
"""
from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImage

WIDTH, HEIGHT = 160, 90
STEP = 16          # на сколько должна измениться яркость точки, чтобы её считать
SETTLE = 0.7       # секунд между проверками, пока картинка ещё движется
MOVING = 1.0       # процент точек: меньше — картинка стоит на месте

_user = ctypes.WinDLL("user32")
_gdi = ctypes.WinDLL("gdi32")
_user.GetDC.restype = wintypes.HDC
_user.GetDC.argtypes = [wintypes.HWND]
_user.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_user.MonitorFromPoint.restype = wintypes.HMONITOR
_user.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
_gdi.CreateCompatibleDC.restype = wintypes.HDC
_gdi.CreateCompatibleDC.argtypes = [wintypes.HDC]
_gdi.CreateCompatibleBitmap.restype = wintypes.HBITMAP
_gdi.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
_gdi.SelectObject.restype = wintypes.HGDIOBJ
_gdi.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
_gdi.SetStretchBltMode.argtypes = [wintypes.HDC, ctypes.c_int]
_gdi.StretchBlt.argtypes = [
    wintypes.HDC, *[ctypes.c_int] * 4, wintypes.HDC, *[ctypes.c_int] * 4, wintypes.DWORD,
]
_gdi.GetDIBits.argtypes = [
    wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
    ctypes.c_void_p, wintypes.UINT,
]
_gdi.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_gdi.DeleteDC.argtypes = [wintypes.HDC]


class _Monitor(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD), ("area", wintypes.RECT), ("work", wintypes.RECT),
        ("flags", wintypes.DWORD),
    ]


_user.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_Monitor)]


def monitor_at(x: int, y: int) -> tuple[int, int, int, int]:
    """Место монитора с этой точкой в настоящих точках экрана: x, y, ширина, высота."""
    info = _Monitor(size=ctypes.sizeof(_Monitor))
    _user.GetMonitorInfoW(_user.MonitorFromPoint(wintypes.POINT(x, y), 2), ctypes.byref(info))
    area = info.area
    return area.left, area.top, area.right - area.left, area.bottom - area.top


def _under_cursor() -> tuple[int, int, int, int]:
    point = wintypes.POINT()
    _user.GetCursorPos(ctypes.byref(point))
    return monitor_at(point.x, point.y)


def preview(area: tuple[int, int, int, int]) -> bytes:
    """Серая копия 160×90. Пусто, если Windows не дала снять экран, например он заблокирован.

    Окна программы в копию не попадают: они скрыты от захвата.
    """
    screen = _user.GetDC(None)
    if not screen:
        return b""
    memory = _gdi.CreateCompatibleDC(screen)
    bitmap = _gdi.CreateCompatibleBitmap(screen, WIDTH, HEIGHT)
    try:
        before = _gdi.SelectObject(memory, bitmap)
        _gdi.SetStretchBltMode(memory, 4)  # HALFTONE: усредняет, а не выбирает точки
        done = _gdi.StretchBlt(memory, 0, 0, WIDTH, HEIGHT, screen, *area, 0x00CC0020)
        _gdi.SelectObject(memory, before)
        header = (ctypes.c_uint32 * 10)(40, WIDTH, 2 ** 32 - HEIGHT, 1 | 32 << 16)
        pixels = ctypes.create_string_buffer(WIDTH * HEIGHT * 4)
        if not done or not _gdi.GetDIBits(memory, bitmap, 0, HEIGHT, pixels, header, 0):
            return b""
    finally:
        _gdi.DeleteObject(bitmap)
        _gdi.DeleteDC(memory)
        _user.ReleaseDC(None, screen)
    image = QImage(pixels.raw, WIDTH, HEIGHT, WIDTH * 4, QImage.Format.Format_RGB32)
    gray = image.convertToFormat(QImage.Format.Format_Grayscale8)
    return bytes(gray.constBits().asarray(WIDTH * HEIGHT))  # 160 делится на 4, строки без полей


def difference(before: bytes, after: bytes) -> float:
    """Процент точек, яркость которых заметно изменилась."""
    changed = sum(abs(a - b) > STEP for a, b in zip(before, after))
    return 100 * changed / max(1, len(after))


class ScreenWatcher(QThread):
    """Пока поток не запущен, режим не тратит ничего."""

    changed = pyqtSignal(object)  # копия, которую надо вернуть в accept(), когда снимок отправлен

    def __init__(self, area, interval: float, cooldown: float, level: float, parent=None):
        """area — место выбранного монитора или None: тот, на котором курсор."""
        super().__init__(parent)
        self._area, self._interval, self._cooldown, self._level = area, interval, cooldown, level
        self._stop = threading.Event()
        self._sent = b""          # что модель уже видела
        self._sent_at = 0.0

    def stop(self) -> None:
        self._stop.set()

    def accept(self, frame: bytes) -> None:
        """Снимок ушёл модели: дальше сравниваем с ним. Не принят — сообщим ещё раз."""
        self._sent, self._sent_at = frame, time.monotonic()

    def grab(self) -> tuple[tuple, bytes]:
        # Разрешение могли сменить, поэтому размер узнаём каждый раз.
        area = monitor_at(*self._area[:2]) if self._area else _under_cursor()
        return area, preview(area)

    def run(self) -> None:
        place, last, wait = None, b"", self._interval
        while True:
            area, frame = self.grab()
            if frame and area != place:  # курсор ушёл на другой монитор: начинаем с него заново
                place, self._sent = area, frame
            wait = self._interval
            if frame and last and difference(self._sent, frame) >= self._level:
                if difference(last, frame) >= MOVING:
                    # Страница ещё листается. Видео не остановится никогда, и снимка не будет.
                    wait = min(SETTLE, self._interval)
                elif time.monotonic() - self._sent_at >= self._cooldown:
                    self.changed.emit(frame)
            last = frame
            if self._stop.wait(wait):
                return
