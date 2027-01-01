"""Суфлёр за голосом: ищет место в тексте по последним сказанным словам."""
from __future__ import annotations

import queue
import re
from difflib import SequenceMatcher
from functools import lru_cache

from PyQt6.QtCore import QThread, pyqtSignal

SPOKEN = 10        # сколько последних слов сравниваем
BACK, AHEAD = 12, 30   # окно вокруг места чтения, слов
FAR = 90           # окно, когда место потеряно
ALIKE = 0.72       # насколько похожи слова, чтобы считать их одним


def normal(word: str) -> str:
    return re.sub(r"\W+", "", word.casefold().replace("ё", "е"))


@lru_cache(maxsize=4096)
def _alike(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if min(len(a), len(b)) < 3 or abs(len(a) - len(b)) > 4:
        return 0.0
    share = SequenceMatcher(None, a, b).ratio()
    return share if share >= ALIKE else 0.0


def match(words: list[str], spoken: str, place: int, lost: bool = False, before: str = "") -> int | None:
    """Номер слова, следующего за последним сказанным. None — это не чтение текста.

    Слова можно пропускать, добавлять и произносить неточно: это выравнивание
    по Смиту — Ватерману, где ближние места важнее дальних. before — прошлая фраза:
    она подсказывает место, но сама за новую не считается.
    """
    fresh = [w for w in map(normal, spoken.split()) if w][-SPOKEN:]
    said = [*(w for w in map(normal, before.split()) if w), *fresh][-SPOKEN:]
    old = len(said) - len(fresh)
    start = max(0, place - BACK)
    end = min(len(words), place + (FAR if lost else AHEAD) + len(said))
    line = [(i, w) for i, w in ((i, normal(words[i])) for i in range(start, end)) if w]
    if not fresh or not line:
        return None
    above = [(0.0, 0, 0)] * (len(line) + 1)  # счёт, сколько слов совпало, сколько из них новых
    best, found, hits, new = 0.0, None, 0, 0
    for row, word in enumerate(said):
        current = [(0.0, 0, 0)]
        for column, (index, wanted) in enumerate(line, start=1):
            share = _alike(word, wanted)
            weight = 0.5 if len(wanted) < 3 else 1.0
            score, count, recent = above[column - 1]
            paths = [
                (score + 2 * weight * share, count + 1, recent + (row >= old)) if share
                else (score - 0.8, count, recent),
                (above[column][0] - 0.5, *above[column][1:]),      # лишнее слово в речи
                (current[-1][0] - 0.4, *current[-1][1:]),          # слово пропустили
                (0.0, 0, 0),
            ]
            top = max(paths)
            current.append(top)
            if share and row >= old:
                # Важен конец сказанного: там человек находится сейчас.
                value = top[0] - 0.5 * (len(said) - 1 - row) - 0.03 * abs(index - place)
                if value > best:
                    best, found, (hits, new) = value, index + 1, top[1:]
        above = current
    if found is None or new < (2 if len(fresh) > 3 else 1):
        return None
    near = abs(found - place) <= 8
    enough = 1 if near and len(said) == 1 and len(said[0]) > 4 else 2 if near else 3
    return found if hits >= enough and best >= (1.0 if near else 2.5) else None


class SpeechFollower(QThread):
    """Сопоставляет речь с текстом вне потока окна. Пока речи нет, поток спит."""

    found = pyqtSignal(int, float)  # номер слова, когда его договорили
    missed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tasks: queue.Queue = queue.Queue()

    def feed(self, text: str, spoken: str, place: int, ended: float, lost: bool, before="") -> None:
        self._tasks.put((text, spoken, place, ended, lost, before))

    def stop(self) -> None:
        self._tasks.put(None)

    def run(self) -> None:
        text, words = "", []
        while task := self._tasks.get():
            fresh, spoken, place, ended, lost, before = task
            if fresh != text:
                text, words = fresh, fresh.split()
            word = match(words, spoken, place, lost, before)
            if word is None:
                self.missed.emit()
            else:
                self.found.emit(word, ended)
