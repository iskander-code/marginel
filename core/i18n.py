"""Язык интерфейса. Ключ перевода — русский текст, поэтому русский словарь не нужен."""
from __future__ import annotations

import ctypes

from core.translations import ENGLISH, KAZAKH

UI_LANGUAGES = {"ru": "Русский", "kk": "Қазақша", "en": "English"}
_TABLES: dict[str, dict[str, str]] = {"ru": {}, "kk": KAZAKH, "en": ENGLISH}
_WINDOWS = {0x19: "ru", 0x3F: "kk"}  # основной номер языка Windows


def system_language() -> str:
    primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
    return _WINDOWS.get(primary, "en")


_current = system_language()


def use(code: str) -> None:
    """Выбирает язык. Пустой или неизвестный код — язык Windows."""
    global _current
    _current = code if code in _TABLES else system_language()


def current() -> str:
    return _current


def t(text: str, *values) -> str:
    """Перевод строки. {0}, {1:.1f} в тексте заменяются значениями."""
    text = _TABLES[_current].get(text, text)
    return text.format(*values) if values else text


def plural(count: int, one: str, few: str, many: str) -> str:
    """Число со словом: «1 файл», «2 файла», «5 файлов»; в других языках форм меньше."""
    if _current != "ru":
        form = one if count == 1 else many
    elif count % 10 == 1 and count % 100 != 11:
        form = one
    elif count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        form = few
    else:
        form = many
    return f"{count} {t(form)}"


def decimal(value: float) -> str:
    """Одна цифра после запятой по правилам языка."""
    text = f"{value:.1f}"
    return text if _current == "en" else text.replace(".", ",")
