"""Голосовые команды: обращение по имени, затем команда или вопрос.

Команда узнаётся, только если это вся фраза целиком. Всё остальное после обращения — вопрос.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from core import i18n
from core.i18n import t

# Действие → фразы на каждом языке. Первая фраза показывается в «Помощи».
COMMANDS: dict[str, dict[str, tuple[str, ...]]] = {
    "screenshot": {
        "ru": ("сними экран", "посмотри на экран", "ответь по экрану", "что на экране",
               "сделай скриншот", "скриншот"),
        "kk": ("экранды қара", "экранды түсір", "экранда не тұр", "скриншот жаса"),
        "en": ("look at the screen", "take a screenshot", "screenshot", "what is on the screen"),
    },
    "add_screenshot": {
        "ru": ("добавь снимок", "добавь скриншот", "еще снимок"),
        "kk": ("сурет қос", "тағы түсір"),
        "en": ("add a screenshot", "add screenshot"),
    },
    "answer": {
        "ru": ("ответь", "что ответить", "ответь на вопрос"),
        "kk": ("жауап бер", "не деп жауап берейін"),
        "en": ("answer", "answer that", "what do i say"),
    },
    "ask_clipboard": {
        "ru": ("разбери буфер", "разбери текст", "разбери скопированное"),
        "kk": ("буферді талда", "мәтінді талда"),
        "en": ("explain the clipboard", "explain copied text"),
    },
    "listen_on": {
        "ru": ("слушай звук", "включи звук", "слушай собеседника"),
        "kk": ("дыбысты тыңда", "дыбысты қос"),
        "en": ("listen to audio", "start listening"),
    },
    "listen_off": {
        "ru": ("не слушай звук", "выключи звук"),
        "kk": ("дыбысты тыңдама", "дыбысты өшір"),
        "en": ("stop listening to audio", "stop listening"),
    },
    "prompter_on": {
        "ru": ("включи суфлер", "суфлер", "открой суфлер"),
        "kk": ("суфлерді қос", "суфлерді аш"),
        "en": ("open the teleprompter", "teleprompter", "start teleprompter"),
    },
    "prompter_off": {
        "ru": ("выключи суфлер", "закрой суфлер", "обычное окно"),
        "kk": ("суфлерді өшір", "суфлерді жап", "қалыпты терезе"),
        "en": ("close the teleprompter", "stop teleprompter", "normal window"),
    },
    "stop": {
        "ru": ("стоп", "пауза", "хватит", "остановись", "подожди"),
        "kk": ("тоқта", "кідір", "жетеді"),
        "en": ("stop", "pause", "wait"),
    },
    "resume": {
        "ru": ("продолжай", "продолжи", "поехали"),
        "kk": ("жалғастыр", "кеттік"),
        "en": ("continue", "resume", "go on"),
    },
    "faster": {
        "ru": ("быстрее", "побыстрее"),
        "kk": ("жылдамырақ", "тезірек"),
        "en": ("faster", "speed up"),
    },
    "slower": {
        "ru": ("медленнее", "помедленнее"),
        "kk": ("баяуырақ", "ақырын"),
        "en": ("slower", "slow down"),
    },
    "next": {
        "ru": ("следующий ответ", "следующий", "вперед"),
        "kk": ("келесі жауап", "келесі"),
        "en": ("next answer", "next"),
    },
    "previous": {
        "ru": ("предыдущий ответ", "предыдущий", "прошлый ответ", "назад"),
        "kk": ("алдыңғы жауап", "алдыңғы", "артқа"),
        "en": ("previous answer", "previous", "back"),
    },
    "scroll_down": {
        "ru": ("вниз", "ниже", "дальше", "листай вниз"),
        "kk": ("төмен", "әрі қарай"),
        "en": ("scroll down", "down"),
    },
    "scroll_up": {
        "ru": ("вверх", "выше", "листай вверх"),
        "kk": ("жоғары",),
        "en": ("scroll up", "up"),
    },
    "retry": {
        "ru": ("ответь еще раз", "еще раз", "попробуй еще раз"),
        "kk": ("қайта жауап бер", "тағы бір рет"),
        "en": ("answer again", "try again", "again"),
    },
    "copy": {
        "ru": ("скопируй", "скопируй код", "скопируй ответ"),
        "kk": ("көшір", "кодты көшір", "жауапты көшір"),
        "en": ("copy", "copy the code", "copy the answer"),
    },
    "short": {
        "ru": ("отвечай кратко", "отвечай коротко"),
        "kk": ("қысқа жауап бер",),
        "en": ("answer briefly", "short answers"),
    },
    "normal": {
        "ru": ("отвечай обычно",),
        "kk": ("қалыпты жауап бер",),
        "en": ("answer normally", "normal answers"),
    },
    "long": {
        "ru": ("отвечай подробно",),
        "kk": ("толық жауап бер",),
        "en": ("answer in detail", "detailed answers"),
    },
    "smart_on": {
        "ru": ("умная модель", "включи умную модель"),
        "kk": ("ақылды модель", "ақылды модельді қос"),
        "en": ("smart model", "use the smart model"),
    },
    "smart_off": {
        "ru": ("быстрая модель", "включи быструю модель"),
        "kk": ("жылдам модель", "жылдам модельді қос"),
        "en": ("fast model", "use the fast model"),
    },
    "big": {
        "ru": ("большое окно", "сделай окно больше"),
        "kk": ("үлкен терезе",),
        "en": ("large window", "big window"),
    },
    "small": {
        "ru": ("маленькое окно", "малое окно", "сделай окно меньше"),
        "kk": ("кіші терезе",),
        "en": ("small window",),
    },
    "hide": {
        "ru": ("скрой окно", "скройся", "спрячься"),
        "kk": ("терезені жасыр", "жасырын"),
        "en": ("hide the window", "hide"),
    },
    "show": {
        "ru": ("покажи окно", "покажись"),
        "kk": ("терезені көрсет", "көрін"),
        "en": ("show the window", "show up"),
    },
    "masked_on": {
        "ru": ("включи маскировку",),
        "kk": ("маскировканы қос",),
        "en": ("turn on masking",),
    },
    "masked_off": {
        "ru": ("выключи маскировку",),
        "kk": ("маскировканы өшір",),
        "en": ("turn off masking",),
    },
    "clear": {
        "ru": ("новый разговор", "начни новый разговор"),
        "kk": ("жаңа әңгіме",),
        "en": ("new conversation", "start over"),
    },
    "wipe": {
        "ru": ("сотри все", "сотри и скрой"),
        "kk": ("бәрін өшір",),
        "en": ("erase everything",),
    },
    "end": {
        "ru": ("заверши сессию", "закончи сессию"),
        "kk": ("сессияны аяқта",),
        "en": ("end the session", "end session"),
    },
    "voice_off": {
        "ru": ("выключи голос", "не слушай меня", "выключи микрофон"),
        "kk": ("дауысты өшір", "мені тыңдама"),
        "en": ("turn off voice", "stop listening to me"),
    },
}
# Ошибка распознавания не должна ничего стереть или закрыть: только точное совпадение.
EXACT = {"clear", "wipe", "end", "voice_off", "listen_off", "hide"}
SPEED = ("скорость", "жылдамдық", "speed")
BEFORE = {"эй", "ну", "а", "так", "окей", "ок", "ok", "okay", "hey", "слушай", "әй"}
POLITE = {"пожалуйста", "please", "өтінемін"}
SIMILAR = 0.84
_EXACT_PHRASES = {
    phrase: action
    for action, languages in COMMANDS.items() for phrases in languages.values() for phrase in phrases
}


@dataclass(frozen=True)
class Heard:
    action: str       # имя из COMMANDS, либо call, ask, speed
    text: str = ""    # вопрос для ask, сказанная команда для остальных
    number: int = 0


def call_word(name: str) -> str:
    return name.strip() or t("Компьютер")


def examples() -> list[str]:
    """По одной фразе на команду на языке интерфейса."""
    return [languages[i18n.current()][0] for languages in COMMANDS.values()]


def _plain(word: str) -> str:
    return word.casefold().replace("ё", "е")


def _is_name(words: list[str], name: list[str]) -> bool:
    said, wanted = " ".join(words), " ".join(name)
    names = {"компьютер", "computer"} if wanted in ("компьютер", "computer") else {wanted}
    return any(
        abs(len(said) - len(n)) <= 2 and SequenceMatcher(None, said, n).ratio() >= 0.8
        for n in names
    )


def _command(words: list[str]) -> tuple[str, int] | None:
    words = [w for w in words if w not in POLITE]
    said = " ".join(words)
    if said in _EXACT_PHRASES:
        return _EXACT_PHRASES[said], 0
    if len(words) == 2 and words[0] in SPEED and words[1].isdecimal():
        return "speed", int(words[1][:4])
    if len(said) < 6:  # короткие слова слишком похожи друг на друга
        return None
    score, phrase = max(
        (SequenceMatcher(None, said, phrase).ratio(), phrase) for phrase in _EXACT_PHRASES
    )
    action = _EXACT_PHRASES[phrase]
    # Число слов тоже должно совпасть: «следующий вопрос» — это не «следующий ответ».
    if score < SIMILAR or action in EXACT or len(phrase.split()) != len(words):
        return None
    return action, 0


def parse(text: str, name: str, called: bool = False) -> Heard | None:
    """Разбирает фразу. None — обращались не к программе.

    called: имя прозвучало только что отдельно, и эта фраза идёт сразу за ним.
    """
    spans = [(_plain(m.group()), m.start(), m.end()) for m in re.finditer(r"\w+", text)]
    wanted = [_plain(w) for w in re.findall(r"\w+", call_word(name))]
    start = 0
    while start < len(spans) and spans[start][0] in BEFORE:
        start += 1
    size = max(1, len(wanted))
    named = _is_name([w for w, _, _ in spans[start:start + size]], wanted)
    if named:
        spans = spans[start + size:]
    elif not called:
        return None
    if not spans:
        return Heard("call") if named else None
    rest = text[spans[0][1]:].strip()
    found = _command([w for w, _, _ in spans])
    if found:
        return Heard(found[0], rest.rstrip(" .!?,"), found[1])
    return Heard("ask", rest[0].upper() + rest[1:])
