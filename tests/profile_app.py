"""Замер памяти и процессора в основных сценариях: python tests/profile_app.py [секунд] [lite]

Запросы идут на поддельный сервер в этом же процессе, снимки экрана никуда не уходят.
Процессор — доля одного ядра, программе оставлены два ядра, как на слабом ноутбуке.
"""
import ctypes
import gc
import json
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
SECONDS = float(next((a for a in sys.argv[1:] if a.replace(".", "").isdigit()), 6))
LITE = "lite" in sys.argv

import fake_server as fake

from core import config as cc
from core import history as ch

BOX = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
cc.Config.__init__.__defaults__ = (Path(BOX.name) / "config.json",)
ch.HistoryStore.__init__.__defaults__ = (Path(BOX.name) / "history",)
D = cc.DEFAULTS
D["provider"] = "Custom"
D["providers"]["Custom"] = {"base_url": fake.URL, "api_key": "good", "model": "a-model"}
D["audio"]["listen_on_start"] = D["audio"]["auto_answer"] = D["auto_summary"] = False
D["ui"]["language"] = "ru"
if LITE:
    D["ui"]["low_end"] = True

import main
from PyQt6.QtCore import QEventLoop
from PyQt6.QtWidgets import QApplication

kernel32 = ctypes.WinDLL("kernel32")
kernel32.GetCurrentProcess.restype = wintypes.HANDLE
kernel32.SetProcessAffinityMask.argtypes = (wintypes.HANDLE, ctypes.c_size_t)
kernel32.SetProcessAffinityMask(kernel32.GetCurrentProcess(), 0b0101)


class Counters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            "peak_set", "working_set", "peak_paged", "paged", "peak_nonpaged", "nonpaged",
            "pagefile", "peak_pagefile", "private",
        )
    ]


kernel32.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)


def memory() -> float:
    """Собственная память процесса, МБ."""
    found = Counters(cb=ctypes.sizeof(Counters))
    kernel32.K32GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(found), found.cb)
    return found.private / 2**20


kernel32.QueryProcessCycleTime.argtypes = (wintypes.HANDLE, ctypes.POINTER(ctypes.c_ulonglong))


def cycles() -> int:
    """Такты процессора. Обычный счётчик времени не замечает работы короче 15 мс."""
    count = ctypes.c_ulonglong()
    kernel32.QueryProcessCycleTime(kernel32.GetCurrentProcess(), ctypes.byref(count))
    return count.value


def core_speed() -> float:
    """Тактов в секунду у полностью занятого ядра."""
    start, end = cycles(), time.perf_counter() + 0.3
    while time.perf_counter() < end:
        pass
    return (cycles() - start) / 0.3


SPEED = core_speed()

main.HotkeyManager.start = lambda self: None  # не занимаем клавиши запущенной программы
app = QApplication([])
app.setStyle("Fusion")
app.setPalette(main.theme.palette())
app.setQuitOnLastWindowClosed(False)
c = main.Controller(app)
c.start()
o = c.overlay
result = {}


def run(seconds: float, done=None) -> None:
    """Настоящий цикл событий: он спит, когда делать нечего."""
    loop = QEventLoop()  # не app.exec(): его выход программа считает закрытием
    limit = main.QTimer(singleShot=True, interval=int(seconds * 1000))
    limit.timeout.connect(loop.quit)
    limit.start()
    timer = main.QTimer(interval=15)
    timer.timeout.connect(lambda: done() and loop.quit())
    if done:
        timer.start()
    loop.exec()
    timer.stop()
    limit.stop()


def measure(name: str, seconds: float = SECONDS) -> None:
    run(0.5)
    gc.collect()
    cpu, wall = cycles(), time.monotonic()
    run(seconds)
    share = (cycles() - cpu) / SPEED / (time.monotonic() - wall) * 100
    result[name] = {"cpu": round(share, 2), "mb": round(memory(), 1)}


def ready() -> None:
    run(8, lambda: not c.request)


measure("главное окно")
c.launcher.hide()
measure("в трее, сессии нет")
c.start_session()
measure("сессия открыта, простой")
c.ask_text("вопрос")
ready()
text = "Индекс ускоряет поиск, но замедляет запись. " * 60
c.turns[-1].answer = text
o.toggle_prompter()
measure("суфлёр едет")
assert o.prompter.script.offset > 0, "суфлёр стоит"
if "prompter_mode" in D["ui"]:
    c.config["ui"]["prompter_mode"] = "phrases"
    o.apply_ui()
    measure("суфлёр фразами")
    c.config["ui"]["prompter_mode"] = "scroll"
    o.apply_ui()
o.prompter.toggle_pause()
measure("суфлёр на паузе")
o.prompter.toggle_pause()
o.toggle_prompter()
c.start_listening()
run(2)  # запуск звука и загрузка numpy не в счёт
measure("слушаем звук")
c.stop_listening()
run(0.6)

c.clear()
before = memory()
for number in range(100):
    c.ask_text(f"вопрос {number}")
    c.llm.cancel()
    c.turns[-1].answer = "**Ответ** со списком:\n\n- один\n- два\n\n```python\nprint(1)\n```\n\n" + text[:600]
    c._complete()
started = time.perf_counter()
o.refresh_answer()
o._render_last()
redraw = (time.perf_counter() - started) * 1000
fake.seen.clear()
measure("100 ответов в чате")
result["100 ответов в чате"]["перерисовка, мс"] = round(redraw, 1)
c.clear()
run(0.5)
gc.collect()
result["чат очищен"] = {"mb": round(memory(), 1), "было": round(before, 1)}

sizes, peak = [], 0.0
before = memory()
for _ in range(10):
    count = len(c.turns)
    c.ask_screenshot()
    run(4, lambda: len(c.turns) > count)
    ready()
    peak = max(peak, memory())
    sizes.append(len(json.dumps(fake.chats()[-1])) // 1024)
    fake.seen.clear()
gc.collect()
result["10 снимков подряд"] = {
    "mb": round(memory(), 1), "пик": round(peak, 1), "было": round(before, 1), "запрос, КБ": max(sizes),
}
c.clear()
run(0.5)
gc.collect()
result["снимки очищены"] = {"mb": round(memory(), 1)}
c.end_session()
c.shutdown()
for name, values in result.items():
    print(f"{name:26}", "  ".join(f"{k} {v}" for k, v in values.items()))
