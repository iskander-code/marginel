"""Голосовые команды: слово-обращение, затем команда или вопрос.

Обращение — обычное слово, оно звучит и в разговоре. Поэтому оно должно стоять первым во фразе,
а после него должно быть что-то ещё. Команда узнаётся, только если это вся остальная фраза.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from core import i18n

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
    "web_on": {
        "ru": ("включи поиск", "включи поиск в сети"),
        "kk": ("іздеуді қос",),
        "en": ("turn on search", "turn on web search"),
    },
    "web_off": {
        "ru": ("выключи поиск", "выключи поиск в сети"),
        "kk": ("іздеуді өшір",),
        "en": ("turn off search", "turn off web search"),
    },
    "scholar_on": {
        "ru": ("включи научный поиск", "включи школар"),
        "kk": ("ғылыми іздеуді қос",),
        "en": ("turn on scholar", "turn on scholar search"),
    },
    "scholar_off": {
        "ru": ("выключи научный поиск", "выключи школар"),
        "kk": ("ғылыми іздеуді өшір",),
        "en": ("turn off scholar", "turn off scholar search"),
    },
    "follow_on": {
        "ru": ("следи за голосом", "суфлер за голосом"),
        "kk": ("дауысқа ілес",),
        "en": ("follow my voice",),
    },
    "follow_off": {
        "ru": ("не следи за голосом",),
        "kk": ("дауысқа ілеспе",),
        "en": ("stop following my voice",),
    },
    "profile": {
        "ru": ("смени профиль", "другой профиль"),
        "kk": ("профильді ауыстыр",),
        "en": ("switch profile", "change profile"),
    },
    "voice_off": {
        "ru": ("выключи голос", "не слушай меня", "выключи микрофон"),
        "kk": ("дауысты өшір", "мені тыңдама"),
        "en": ("turn off voice", "stop listening to me"),
    },
}
# Ошибка распознавания не должна ничего стереть или закрыть: только точное совпадение.
EXACT = {"follow_on", "follow_off", "clear", "wipe", "end", "voice_off", "listen_off", "hide"}
SPEED = ("скорость", "жылдамдық", "speed")
# После этих слов идёт запрос для поиска в сети. Первое показывается в «Помощи».
SEARCH = {
    "ru": ("погугли", "загугли", "найди", "поищи", "найди в сети", "поищи в сети",
           "найди в интернете", "поищи в интернете"),
    "kk": ("ізде", "гуглда", "интернеттен ізде"),
    "en": ("search", "search for", "google", "look up", "search the web for"),
}
# То же для научного поиска.
SCHOLAR = {
    "ru": ("найди статьи", "найди статью", "найди научные статьи", "поищи статьи", "найди исследования",
           "по школару", "в школаре", "школар", "по сколару", "сколар"),
    "kk": ("мақала тап", "мақалалар тап", "ғылыми мақала тап", "мақала ізде"),
    "en": ("find papers", "find articles", "find studies", "search papers", "search scholar", "scholar"),
}
# «Найди статьи про сон»: предлог к теме не относится.
LINKING = {"про", "о", "об", "по", "on", "about", "for", "туралы"}
# Слово-обращение по умолчанию и то, как его ещё пишет распознавание.
CALL_WORDS = {"ru": ("хорошо",), "kk": ("жарайды",), "en": ("alright", "all right")}
# «Хорошо, спасибо» говорят собеседнику: если после обращения только такие слова, это не вопрос.
SMALL_TALK = {
    "да", "нет", "ну", "ладно", "хорошо", "спасибо", "большое", "понял", "поняла", "поняли",
    "понятно", "ясно", "договорились", "согласен", "согласна", "давай", "давайте", "тогда", "я",
    "yes", "no", "ok", "okay", "thanks", "thank", "you", "got", "it", "sure", "great", "then",
    "иә", "жоқ", "рахмет", "рақмет", "түсіндім", "түсінікті", "жақсы", "келістік",
}
POLITE = {"пожалуйста", "please", "өтінемін"}
SEPARATORS = " \t\n,.:;!?…-–—"
SIMILAR = 0.84
_EXACT_PHRASES = {
    phrase: action
    for action, languages in COMMANDS.items() for phrases in languages.values() for phrase in phrases
}
# Длинные первыми: «найди в сети» раньше, чем «найди».
_SEARCH_WORDS = sorted(
    (
        (phrase.split(), action)
        for action, table in (("search", SEARCH), ("scholar", SCHOLAR))
        for phrases in table.values() for phrase in phrases
    ),
    key=lambda item: len(item[0]), reverse=True,
)


@dataclass(frozen=True)
class Heard:
    action: str       # имя из COMMANDS, либо ask, search, scholar, speed
    text: str = ""    # вопрос для ask и search, сказанная команда для остальных
    number: int = 0


def call_word(name: str) -> str:
    return name.strip() or CALL_WORDS[i18n.current()][0]


def call_title(name: str) -> str:
    word = call_word(name)
    return word[:1].upper() + word[1:]


def examples() -> list[str]:
    """По одной фразе на команду на языке интерфейса."""
    language = i18n.current()
    first, *rest = (phrases[language][0] for phrases in COMMANDS.values())
    return [first, f"{SEARCH[language][0]} …", f"{SCHOLAR[language][0]} …", *rest]


def _plain(word: str) -> str:
    return word.casefold().replace("ё", "е")


def _tokens(text: str) -> list[tuple[str, int]]:
    """Слова и место, где каждое кончается."""
    return [(_plain(m.group()), m.end()) for m in re.finditer(r"\w+", text)]


def _after_name(text: str, name: str) -> str | None:
    """Всё, что сказано после обращения. None, если фраза начинается не с него."""
    said = _tokens(text)
    wanted = " ".join(word for word, _ in _tokens(call_word(name)))
    common = next((words for words in CALL_WORDS.values() if wanted in words), None)
    for variant in common or (wanted,):
        size = len(variant.split())
        start = " ".join(word for word, _ in said[:size])
        # Обычное слово должно совпасть точно: «хороший» — это не обращение.
        # Редкому имени прощаем ошибку распознавания.
        if start == variant or (
            not common and abs(len(start) - len(variant)) <= 2
            and SequenceMatcher(None, start, variant).ratio() >= 0.8
        ):
            return text[said[size - 1][1]:].lstrip(SEPARATORS) if said else None
    return None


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


def _search(rest: str, said: list[tuple[str, int]]) -> tuple[str, str] | None:
    """Где искать и что. Пустой запрос — искать попросили, но не сказали что."""
    words = [word for word, _ in said]
    for start, action in _SEARCH_WORDS:
        size = len(start)
        if words[:size] == start:
            while action == "scholar" and size < len(words) and words[size] in LINKING:
                size += 1
            return action, rest[said[size - 1][1]:].strip(SEPARATORS)
        # По-казахски глагол стоит и в конце: «ауа райын ізде», «ұйқы туралы мақала тап».
        if start[-1] in ("ізде", "тап") and len(words) > size and words[-size:] == start:
            size += words[-size - 1] in LINKING and len(words) > size + 1
            return action, rest[:said[-size - 1][1]]
    return None


def parse(text: str, name: str, called: bool = False) -> Heard | None:
    """Разбирает фразу. None — обращались не к программе.

    called: человек нажал «Я договорил», поэтому обращение не нужно.
    """
    rest = _after_name(text, name)
    if rest is None and called:
        rest = text.strip()
    said = _tokens(rest or "")
    if not said:
        return None
    words = [word for word, _ in said]
    found = _command(words)
    if found:
        return Heard(found[0], rest.rstrip(SEPARATORS), found[1])
    if not called and SMALL_TALK.issuperset(words):
        return None
    asked = _search(rest, said)
    if asked:
        return Heard(*asked) if asked[1] else None
    return Heard("ask", rest[0].upper() + rest[1:])
