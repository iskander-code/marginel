"""Глобальные горячие клавиши через WinAPI RegisterHotKey (без перехвата клавиатуры)."""
from __future__ import annotations

import ctypes
import threading
from ctypes import wintypes

from PyQt6.QtCore import QObject, pyqtSignal

from core.i18n import t

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetMessageW.argtypes = [
    ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT,
]
user32.GetMessageW.restype = ctypes.c_int
user32.PeekMessageW.argtypes = [*user32.GetMessageW.argtypes, wintypes.UINT]
user32.PostThreadMessageW.argtypes = [
    wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
]
kernel32.GetCurrentThreadId.restype = wintypes.DWORD

WM_QUIT = 0x0012
WM_HOTKEY = 0x0312
WM_WINDOW = 0x8001  # наше: окно сессии показали или скрыли
MOD_NOREPEAT = 0x4000
MODIFIERS = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "win": 0x8}
KEYS = {
    "space": 0x20, "enter": 0x0D, "tab": 0x09, "backspace": 0x08, "esc": 0x1B, "insert": 0x2D, "delete": 0x2E,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "\\": 0xDC, "`": 0xC0,  # физические клавиши, раскладка не важна
    "[": 0xDB, "]": 0xDD,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},
}
REPEATABLE = {  # эти можно удерживать
    "opacity_up", "opacity_down", "scroll_up", "scroll_down",
    "move_left", "move_right", "move_up", "move_down",
}

# Нужны, только пока окно сессии на экране. Иначе Ctrl+стрелка не работала бы в других программах.
WITH_WINDOW = {
    "previous", "next", "scroll_up", "scroll_down", "move_left", "move_right", "move_up", "move_down",
}


def needs_window(action: str, mods: int) -> bool:
    """С одним Ctrl — тоже: Ctrl+Enter и Ctrl+M заняты почти везде. Кроме возврата самого окна."""
    return action in WITH_WINDOW or (mods == MODIFIERS["ctrl"] and action != "toggle")


def parse_hotkey(text: str) -> tuple[int, int]:
    """'Ctrl+Shift+S' → (модификаторы, код клавиши)."""
    mods = vk = 0
    for part in (p.strip().lower() for p in text.split("+")):
        if part in MODIFIERS:
            mods |= MODIFIERS[part]
        elif part in KEYS:
            vk = KEYS[part]
        elif len(part) == 1 and part.isascii() and part.isalnum():
            vk = ord(part.upper())
        else:
            raise ValueError(t("неизвестная клавиша «{0}»", part))
    if not mods or not vk:
        raise ValueError(t("нужны модификатор и клавиша"))
    return mods, vk


class HotkeyManager(QObject):
    pressed = pyqtSignal(str)
    problem = pyqtSignal(str)

    def __init__(self, bindings: dict[str, str], parent: QObject | None = None, window: bool = False):
        super().__init__(parent)
        self._window = window
        self._bindings = dict(bindings)
        self._thread: threading.Thread | None = None
        self._thread_id = 0
        self._ready = threading.Event()

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        self._ready.wait(2)

    def stop(self) -> None:
        if self._thread and self._thread.is_alive():
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
            self._thread.join(2)

    def set_window(self, visible: bool) -> None:
        """Окно сессии на экране: его клавиши включаются и отдаются обратно вместе с ним."""
        if self._thread and self._thread.is_alive():
            user32.PostThreadMessageW(self._thread_id, WM_WINDOW, int(visible), 0)

    def _register(self, keys: list[tuple], actions: dict[int, str]) -> list[str]:
        errors = []
        for number, action, combo, mods, vk in keys:
            if number in actions:
                continue
            if user32.RegisterHotKey(None, number, mods | (0 if action in REPEATABLE else MOD_NOREPEAT), vk):
                actions[number] = action
            else:
                errors.append(t("{0}: занята другой программой", combo))
        return errors

    def _tell(self, errors: list[str]) -> None:
        if errors:
            self.problem.emit(t("Не работают горячие клавиши:\n\n- ") + "\n- ".join(errors))

    def _loop(self) -> None:
        # Клавиши принадлежат потоку, который их зарегистрировал: здесь же и цикл сообщений.
        self._thread_id = kernel32.GetCurrentThreadId()
        msg = wintypes.MSG()
        # Очередь сообщений появляется при первом обращении; без неё stop() был бы не услышан.
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        actions: dict[int, str] = {}
        errors: list[str] = []
        always, windowed = [], []
        for number, (action, combo) in enumerate(self._bindings.items(), start=1):
            try:
                mods, vk = parse_hotkey(combo)
            except ValueError as exc:
                errors.append(f"{combo}: {exc}")
                continue
            (windowed if needs_window(action, mods) else always).append((number, action, combo, mods, vk))
        errors += self._register(always + (windowed if self._window else []), actions)
        told = self._window
        self._ready.set()
        try:
            self._tell(errors)
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_WINDOW and msg.wParam:
                    errors = self._register(windowed, actions)
                    if not told:  # об одном и том же достаточно сказать один раз
                        told = True
                        self._tell(errors)
                elif msg.message == WM_WINDOW:
                    for number, *_ in windowed:
                        if actions.pop(number, None):
                            user32.UnregisterHotKey(None, number)
                if msg.message == WM_HOTKEY and msg.wParam in actions:
                    self.pressed.emit(actions[msg.wParam])
        except RuntimeError:
            pass  # объект Qt удалён при выходе
        finally:
            for number in actions:
                user32.UnregisterHotKey(None, number)
