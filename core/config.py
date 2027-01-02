"""Настройки приложения: загрузка и сохранение config.json."""
from __future__ import annotations

import copy
import json
import math
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

from PyQt6.QtCore import QStandardPaths

from core import i18n
from core.i18n import t

APP_NAME = "Marginel"
APP_DIR = Path(__file__).resolve().parent.parent
FROZEN = bool(getattr(sys, "frozen", False))  # установлена как .exe, а не запущена из исходников


def _data_dir() -> Path:
    """Где лежат настройки и история. У установленной программы — в профиле пользователя."""
    if not FROZEN:
        return APP_DIR
    folder = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / APP_NAME
    folder.mkdir(parents=True, exist_ok=True)
    return folder


DATA_DIR = _data_dir()
CONFIG_PATH = DATA_DIR / "config.json"
MAX_FALLBACKS = 2

# Только адреса сервисов. Модели намеренно не прописаны: их выбирает пользователь.
PRESETS: dict[str, str] = {
    "Google Gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "OpenRouter": "https://openrouter.ai/api/v1",
    "Groq": "https://api.groq.com/openai/v1",
    "Ollama": "http://localhost:11434/v1",
    "Custom": "",
}

# Постоянная часть промпта. К ней добавляются указания пользователя, краткость и язык.
BASE_PROMPT = (
    "Ты — помощник на экране пользователя. Отвечай на языке вопроса. "
    "Если прислан скриншот, найди на нём главный вопрос или задачу и реши её. "
    "Начинай сразу с ответа, без вступлений. Код оформляй блоками Markdown."
)
# Сколько модель размышляет до ответа: название и значения reasoning_effort по порядку.
# Уровни у моделей разные, поэтому неподдерживаемый заменяется следующим; "" — не передавать.
THINKING: dict[str, tuple[str, tuple[str, ...]]] = {
    "fast": ("Минимум: быстрее всего", ("minimal", "low", "")),
    "medium": ("Средне: точнее, но дольше", ("medium", "")),
    "default": ("Как задано у модели", ("",)),
}
BREVITY: dict[str, tuple[str, str]] = {
    "short": ("Кратко", "Отвечай максимально кратко: только суть, точный ответ или тезисы."),
    "normal": ("Обычно", "Дай ответ и короткое пояснение к нему."),
    "long": (
        "Подробно",
        "Отвечай подробно: сначала суть, затем объяснение по шагам, пример и важные оговорки.",
    ),
}
# Эти тексты раньше лежали в поле промпта по умолчанию, пользователь их не писал.
_OLD_PROMPTS = (
    BASE_PROMPT,
    "Ты — помощник на экране пользователя. Отвечай на языке вопроса. "
    "Если прислан скриншот, найди на нём главный вопрос или задачу и реши её. "
    "Сначала дай ответ, затем короткое пояснение. Код оформляй блоками Markdown.",
)

# Код для распознавания речи и название для промпта.
LANGUAGES: dict[str, str] = {
    "": "Определять автоматически",
    "ru": "Русский",
    "en": "English",
    "uk": "Українська",
    "kk": "Қазақша",
    "de": "Deutsch",
    "es": "Español",
    "fr": "Français",
    "it": "Italiano",
    "pt": "Português",
    "pl": "Polski",
    "tr": "Türkçe",
    "zh": "中文",
    "ja": "日本語",
}

DEFAULTS: dict = {
    "version": 5,
    "provider": "Google Gemini",
    # У каждого провайдера свои адрес, ключ и модель, чтобы переключение их не стирало.
    "providers": {
        name: {"base_url": url, "api_key": "", "model": ""}
        for name, url in PRESETS.items()
    },
    "fallbacks": [],  # [{"provider": ..., "model": ...}] — по порядку, если основная не ответила
    # Автовыбор: пустой провайдер в слоте означает основную модель. Резерв общий — fallbacks.
    "routing": {
        "enabled": False,
        "fast": {"provider": "", "model": ""},   # текст и услышанные реплики
        "smart": {"provider": "", "model": ""},  # снимки экрана и сложные задачи
    },
    "system_prompt": "",
    "brevity": "short",
    "thinking": "fast",
    "files": [],  # пути к материалам сессии
    "clipboard_watch": True,
    "save_history": True,
    "auto_export": True,
    "auto_summary": True,
    "auto_update": True,
    "export_dir": "",  # пусто — папка exports рядом с приложением
    "request_timeout": 90,
    "first_answer_timeout": 25,  # сколько ждать начала ответа, если есть резервная модель
    "audio": {
        "source": "system",  # system | mic | both
        "mode": "cloud",  # cloud | local
        "stt_base_url": PRESETS["Google Gemini"],
        "stt_api_key": "",
        "stt_model": "",
        "local_model": "base",
        "language": "",
        "rms_threshold": 0.008,
        "silence_seconds": 1.0,
        "max_phrase_seconds": 18,
        "context_phrases": 4,
        "auto_answer": True,
        "device": "",  # пусто — основное устройство вывода Windows
        "listen_on_start": True,
    },
    "voice": {
        "name": "",  # обращение к программе, пусто — слово по умолчанию
        "with_session": False,  # включать голос вместе с сессией
    },
    "web": {
        "enabled": False,  # включён ли поиск в начале сессии
        "provider": "duckduckgo",  # duckduckgo | tavily
        "tavily_key": "",
        "results": 4,
        "read_links": True,  # открывать страницы по ссылкам из вопроса
    },
    "scholar": {
        "enabled": False,  # включён ли научный поиск в начале сессии
        "provider": "open",  # open | openalex | semantic
        "results": 4,
        "recent": False,  # только за последние 5 лет
    },
    "materials": {
        "semantic": False,  # искать и по смыслу: фрагменты уходят провайдеру эмбеддингов
        "embed_provider": "",  # пусто — как у основной модели
        "embed_model": "",  # пусто — первая подходящая у провайдера
        "past_sessions": False,  # учитывать записи прошлых сессий
    },
    "screen": {
        "monitor": "",  # пусто — тот, на котором курсор
        "max_side": 1920,
        "auto": False,  # снимать самому, когда экран изменился: включён ли в начале сессии
        "auto_interval": 3,  # секунд между проверками
        "auto_cooldown": 8,  # не чаще одного снимка за столько секунд
        "auto_level": 5,  # какой процент картинки должен измениться
    },
    "ui": {
        "language": "",  # интерфейс: ru | kk | en, пусто — язык Windows
        "opacity": 90,
        "font_size": 11,
        "masked": False,
        "hide_from_capture": True,
        "expanded": True,  # большое окно сессии или малое
        "geometry": [],  # малое: x, y, ширина, предел высоты
        "big_geometry": [],
        "prompter_speed": 130,  # суфлёр: слов в минуту
        "prompter_width": 760,
        "prompter_height": 96,
        "prompter_mode": "scroll",  # scroll — прокрутка | phrases — по 2–4 слова
        "prompter_column": 0,  # ширина текста; 0 — вся полоска
        "prompter_large": False,
        "prompter_top": 0,  # отступ от верхнего края экрана
        "prompter_monitor": "",  # пусто — тот, где окно сессии
        "prompter_shift": 0,  # сдвиг от середины, если камера не по центру
        "prompter_follow": False,  # прокрутка идёт за голосом
        "prompter_on_start": False,  # сессия открывается сразу полоской
        "prompter_profile": 0,
        "prompter_profiles": [],  # место и ширина под каждую камеру, см. PROFILE_KEYS
        "low_end": False,  # экономия: меньше кадров, без анимаций, снимки легче
    },
    "hotkeys": {
        "toggle": "Ctrl+\\",
        "screenshot": "Ctrl+Enter",
        "add_screenshot": "Ctrl+Alt+S",
        "ask_clipboard": "Ctrl+Alt+V",
        "focus_input": "Ctrl+Alt+A",
        "listen": "Ctrl+Shift+L",
        "voice": "Ctrl+Alt+M",
        "voice_done": "Ctrl+Alt+D",
        "web": "Ctrl+Alt+G",
        "scholar": "Ctrl+Alt+H",
        "click_through": "Ctrl+M",
        "expand": "Ctrl+Alt+Enter",
        "prompter": "Ctrl+Shift+T",
        "prompter_pause": "Ctrl+Shift+Space",
        "prompter_follow": "Ctrl+Alt+F",
        "prompter_profile": "Ctrl+Alt+P",
        "previous": "Ctrl+[",
        "next": "Ctrl+]",
        "scroll_up": "Ctrl+Shift+Up",
        "scroll_down": "Ctrl+Shift+Down",
        "copy_code": "Ctrl+Alt+C",
        "opacity_up": "Ctrl+Alt+Up",
        "opacity_down": "Ctrl+Alt+Down",
        "move_left": "Ctrl+Left",
        "move_right": "Ctrl+Right",
        "move_up": "Ctrl+Up",
        "move_down": "Ctrl+Down",
        "wipe": "Ctrl+Shift+E",
    },
}
# Сочетания по умолчанию до версии 2.2: меняем только их, свои у пользователя остаются.
_OLD_HOTKEYS = {
    "screenshot": "Ctrl+Shift+S", "click_through": "Ctrl+Shift+C",
    "previous": "Ctrl+Alt+Left", "next": "Ctrl+Alt+Right",
    "scroll_up": "Ctrl+Alt+PageUp", "scroll_down": "Ctrl+Alt+PageDown",
    "move_left": "Ctrl+Alt+Shift+Left", "move_right": "Ctrl+Alt+Shift+Right",
    "move_up": "Ctrl+Alt+Shift+Up", "move_down": "Ctrl+Alt+Shift+Down",
    "wipe": "Ctrl+Alt+Backspace",
}
PROMPTER_SPEED = (40, 400)  # слов в минуту
PROMPTER_WIDTH = (320, 2400)
PROMPTER_HEIGHT = (48, 260)
PROMPTER_COLUMN = (240, 1200)
PROMPTER_TOP = (0, 300)
RECENT_YEARS = 5  # что считать недавними статьями
PROMPTER_SHIFT = (-2000, 2000)
# Профили суфлёра. Значения активного лежат в самих настройках ui.
PROFILE_NAMES = ("Ноутбук", "Внешний монитор", "Запасной")
PROFILE_KEYS = (
    "prompter_monitor", "prompter_width", "prompter_column", "prompter_top", "prompter_shift",
)
# Допустимые значения: config.json могли править вручную.
_RANGES = {
    ("request_timeout",): (5, 600),
    ("first_answer_timeout",): (3, 300),
    ("ui", "opacity"): (15, 100),
    ("ui", "font_size"): (8, 24),
    ("ui", "prompter_speed"): PROMPTER_SPEED,
    ("ui", "prompter_width"): PROMPTER_WIDTH,
    ("ui", "prompter_height"): PROMPTER_HEIGHT,
    ("ui", "prompter_top"): PROMPTER_TOP,
    ("ui", "prompter_shift"): PROMPTER_SHIFT,
    ("scholar", "results"): (3, 5),
    ("screen", "max_side"): (640, 4096),
    ("screen", "auto_interval"): (1, 60),
    ("screen", "auto_cooldown"): (3, 300),
    ("screen", "auto_level"): (1, 60),
    ("web", "results"): (3, 5),
    ("audio", "rms_threshold"): (0.0005, 0.5),
    ("audio", "silence_seconds"): (0.3, 5),
    ("audio", "max_phrase_seconds"): (3, 20),
    ("audio", "context_phrases"): (3, 5),
}


def is_local(url: str) -> bool:
    """Сервер на этом компьютере: ключ не нужен, системный прокси обходим."""
    try:
        return urlsplit(url.strip()).hostname in ("localhost", "127.0.0.1", "::1")
    except ValueError:  # адрес ещё печатают, например «http://[»
        return False


def _merge(base: dict, extra: dict) -> dict:
    """Накладывает сохранённые значения на умолчания, отбрасывая неверные типы."""
    for key, value in extra.items():
        default = base.get(key)
        if isinstance(default, dict):
            if isinstance(value, dict):
                _merge(default, value)
        elif isinstance(default, bool):
            if isinstance(value, bool):
                base[key] = value
        elif isinstance(default, (int, float)):
            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            ):
                # Число фрагментов или секунд должно остаться целым: 4.5 сломало бы срез списка.
                base[key] = round(value) if isinstance(default, int) else value
        elif default is None or isinstance(value, type(default)):
            base[key] = value
    return base


class Config:
    def __init__(self, path: Path = CONFIG_PATH):
        self.path = path
        self.data = copy.deepcopy(DEFAULTS)
        self.load_error = ""
        self._protected = False  # True: файл не прочитан, перезаписывать его нельзя
        self.load()
        i18n.use(self.data["ui"]["language"])

    def load(self) -> None:
        text = self._read()
        if text is None:
            return
        try:
            raw = json.loads(text)
            if not isinstance(raw, dict):
                raise ValueError(t("ожидался объект JSON"))
        except ValueError as exc:
            self._set_aside(exc)
            return
        _merge(self.data, raw)
        version = raw.get("version", 1)
        if not isinstance(version, int):
            version = 1
        if version < 4:
            self._upgrade(raw)
        if version < 5:
            self._upgrade_hotkeys()
        self.data["version"] = DEFAULTS["version"]
        self._repair()

    def _read(self) -> str | None:
        for attempt in range(4):
            try:
                return self.path.read_text(encoding="utf-8-sig")
            except FileNotFoundError:
                return None
            except UnicodeDecodeError as exc:
                self._set_aside(exc)
                return None
            except OSError as exc:  # файл держит антивирус, синхронизация или редактор
                error = exc
                time.sleep(0.15 * (attempt + 1))
        self._protected = True
        self.load_error = (
            t("config.json сейчас занят другой программой ({0}). Взяты настройки по "
              "умолчанию, и сохраняться они не будут, чтобы не стереть ваши ключи. "
              "Перезапустите приложение.", error)
        )
        return None

    def _set_aside(self, exc: Exception) -> None:
        """Повреждённый файл не теряем: в нём могут быть ключи."""
        number, backup = 1, self.path.with_name("config.broken.json")
        while backup.exists():
            number += 1
            backup = self.path.with_name(f"config.broken-{number}.json")
        try:
            os.replace(self.path, backup)
            where = t("старый файл сохранён как {0}", backup.name)
        except OSError:
            self._protected = True
            where = t("новые настройки сохраняться не будут, чтобы не стереть старый файл")
        self.load_error = t("config.json не прочитан ({0}). Взяты настройки по умолчанию, {1}.", exc, where)

    def _upgrade(self, raw: dict) -> None:
        """Переход со старых версий: меняем только то, что пользователь не трогал сам."""
        if self.data["hotkeys"]["toggle"] == "Ctrl+Shift+Space":
            self.data["hotkeys"]["toggle"] = DEFAULTS["hotkeys"]["toggle"]
        if self.data["system_prompt"].strip() in _OLD_PROMPTS:
            self.data["system_prompt"] = ""
        self.data["audio"].pop("prompt", None)
        # Режимов больше нет. Их тексты остаются в файле, а свой промпт переезжает в общее поле.
        modes = self.data.pop("modes", None)
        self.data.pop("mode", None)
        if isinstance(modes, list) and modes:
            self.data["old_modes"] = modes
            for mode in modes:
                if isinstance(mode, dict) and mode.get("name") == "Свой промпт":
                    own = str(mode.get("prompt") or "").strip()
                    parts = (self.data["system_prompt"].strip(), own)
                    self.data["system_prompt"] = "\n\n".join(p for p in parts if p)

    def _upgrade_hotkeys(self) -> None:
        keys = self.data["hotkeys"]
        for action, old in _OLD_HOTKEYS.items():
            new = DEFAULTS["hotkeys"][action]
            if keys.get(action) == old and new.lower() not in (str(k).lower() for k in keys.values()):
                keys[action] = new

    def _repair(self) -> None:
        data = self.data
        for name in [n for n, item in data["providers"].items() if not isinstance(item, dict)]:
            del data["providers"][name]
        for name in [n for n, combo in data["hotkeys"].items() if not isinstance(combo, str)]:
            del data["hotkeys"][name]
        for item in data["providers"].values():
            for field in ("base_url", "api_key", "model"):
                if not isinstance(item.get(field), str):
                    item[field] = ""
        if data["provider"] not in data["providers"]:
            data["provider"] = "Custom"
        data["fallbacks"] = [
            {"provider": f["provider"], "model": f["model"]}
            for f in data["fallbacks"]
            if isinstance(f, dict)
            and f.get("provider") in data["providers"]
            and isinstance(f.get("model"), str)
        ][:MAX_FALLBACKS]
        for name in ("fast", "smart"):
            if data["routing"][name]["provider"] not in data["providers"]:
                data["routing"][name] = {"provider": "", "model": ""}
        data["files"] = [f for f in data["files"] if isinstance(f, str)]
        if data["brevity"] not in BREVITY:
            data["brevity"] = DEFAULTS["brevity"]
        if data["thinking"] not in THINKING:
            data["thinking"] = DEFAULTS["thinking"]
        for path, (low, high) in _RANGES.items():
            owner = data
            for key in path[:-1]:
                owner = owner[key]
            owner[path[-1]] = max(low, min(high, owner[path[-1]]))
        for name, allowed in (("mode", ("cloud", "local")), ("source", ("system", "mic", "both"))):
            if data["audio"][name] not in allowed:
                data["audio"][name] = DEFAULTS["audio"][name]
        if data["web"]["provider"] not in ("duckduckgo", "tavily"):
            data["web"]["provider"] = DEFAULTS["web"]["provider"]
        ui = data["ui"]
        if ui["prompter_mode"] not in ("scroll", "phrases"):
            ui["prompter_mode"] = DEFAULTS["ui"]["prompter_mode"]
        if ui["prompter_column"]:
            low, high = PROMPTER_COLUMN
            ui["prompter_column"] = max(low, min(high, ui["prompter_column"]))
        # Ключи служб, которых больше нет, не должны лежать в файле.
        data["scholar"] = {name: data["scholar"][name] for name in DEFAULTS["scholar"]}
        if data["scholar"]["provider"] not in ("open", "openalex", "semantic"):
            data["scholar"]["provider"] = DEFAULTS["scholar"]["provider"]
        if data["materials"]["embed_provider"] not in data["providers"]:
            data["materials"]["embed_provider"] = ""
        self._repair_profiles()
        for name in ("geometry", "big_geometry"):
            if not all(type(v) is int and abs(v) < 100_000 for v in data["ui"][name]):
                data["ui"][name] = []

    def _repair_profiles(self) -> None:
        ui = self.data["ui"]
        ranges = {key: _RANGES[("ui", key)] for key in PROFILE_KEYS if ("ui", key) in _RANGES}
        fixed = []
        for saved in (ui["prompter_profiles"] + [{}] * len(PROFILE_NAMES))[:len(PROFILE_NAMES)]:
            saved = saved if isinstance(saved, dict) else {}
            profile = {"name": saved["name"][:40] if isinstance(saved.get("name"), str) else ""}
            for key in PROFILE_KEYS:
                value = saved.get(key)
                if type(value) is type(DEFAULTS["ui"][key]):
                    low, high = ranges.get(key, (None, None))
                    profile[key] = value if low is None else max(low, min(high, value))
            if profile.get("prompter_column"):
                low, high = PROMPTER_COLUMN
                profile["prompter_column"] = max(low, min(high, profile["prompter_column"]))
            fixed.append(profile)
        ui["prompter_profiles"] = fixed
        ui["prompter_profile"] = max(0, min(len(fixed) - 1, int(ui["prompter_profile"])))

    def profile_name(self, index: int) -> str:
        saved = self.data["ui"]["prompter_profiles"]
        return (saved[index]["name"] if index < len(saved) else "") or t(PROFILE_NAMES[index])

    def store_profile(self, name: str | None = None) -> None:
        """Запоминает нынешнее место суфлёра в активном профиле."""
        ui = self.data["ui"]
        if not ui["prompter_profiles"]:
            self._repair_profiles()
        profile = ui["prompter_profiles"][ui["prompter_profile"]]
        profile.update({key: ui[key] for key in PROFILE_KEYS})
        if name is not None:
            profile["name"] = "" if name == t(PROFILE_NAMES[ui["prompter_profile"]]) else name[:40]

    def use_profile(self, index: int) -> None:
        """Переключает профиль. Новый начинается с того, что стоит сейчас."""
        self.store_profile()
        ui = self.data["ui"]
        ui["prompter_profile"] = index
        ui.update({k: v for k, v in ui["prompter_profiles"][index].items() if k in PROFILE_KEYS})
        self.store_profile()

    def embed_route(self) -> dict | None:
        """Куда обращаться за эмбеддингами. None — выключено или провайдер не настроен."""
        chosen = self.data["materials"]
        item = self.data["providers"][chosen["embed_provider"] or self.data["provider"]]
        if not chosen["semantic"] or not item["base_url"].strip():
            return None
        if not item["api_key"] and not is_local(item["base_url"]):
            return None
        return {
            "base_url": item["base_url"], "api_key": item["api_key"],
            "model": chosen["embed_model"].strip(),
        }

    def save(self) -> str:
        """Атомарно сохраняет настройки. Возвращает текст ошибки или пустую строку."""
        if self._protected:
            return self.load_error
        tmp = self.path.with_name("config.json.tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as out:
                json.dump(self.data, out, ensure_ascii=False, indent=2)
                out.flush()
                os.fsync(out.fileno())  # иначе после сбоя питания файл может остаться пустым
            for attempt in range(4):
                try:
                    os.replace(tmp, self.path)
                    return ""
                except PermissionError:
                    if attempt == 3:
                        raise
                    time.sleep(0.05)
        except OSError as exc:
            return t("Не удалось сохранить config.json: {0}", exc)
        return ""

    def __getitem__(self, key: str):
        return self.data[key]

    def __setitem__(self, key: str, value) -> None:
        self.data[key] = value

    @property
    def llm(self) -> dict:
        """Адрес, ключ и модель выбранного провайдера."""
        return self.data["providers"][self.data["provider"]]

    def _route(self, choice: dict, role: str) -> dict | None:
        """Модель из слота или резерва. None, если она настроена не до конца."""
        item = self.data["providers"].get(choice["provider"])
        model = choice["model"].strip()
        if not item or not model or not (item["api_key"] or is_local(item["base_url"])):
            return None
        return {**item, "model": model, "provider": choice["provider"], "role": role}

    def routes(self, task: str = "fast") -> list[dict]:
        """Модель под задачу (fast или smart), затем резервные по порядку.

        Без автовыбора, а также если слот пуст, первой идёт основная модель.
        """
        routing = self.data["routing"]
        first = self._route(routing[task], task) if routing["enabled"] else None
        result = [first or {**self.llm, "provider": self.data["provider"], "role": ""}]
        for spare in self.data["fallbacks"]:
            route = self._route(spare, "fallback")
            if route and all(
                any(route[k] != other[k] for k in ("base_url", "api_key", "model"))
                for other in result
            ):
                result.append(route)
        # Быстрой модели размышлять незачем: её выбрали ради скорости.
        quick = first is not None and task == "fast"
        efforts = THINKING["fast" if quick else self.data["thinking"]][1]
        return [{**route, "efforts": efforts} for route in result]

    def llm_problem(self, task: str = "fast") -> str:
        """Чего не хватает, чтобы задать вопрос. Пусто, если всё готово."""
        routes = self.routes(task)
        if routes[0]["role"]:
            return ""  # слот попадает в список, только если настроен до конца
        if len(routes) > 1:
            return ""  # ответит резервная модель
        name = self.data["provider"]
        if not self.llm["base_url"].strip():
            return t("{0}: не указан Base URL", name)
        if not self.llm["api_key"] and not is_local(self.llm["base_url"]):
            return t("{0}: ключ не добавлен", name)
        if not self.llm["model"].strip():
            return t("{0}: не выбрана модель", name)
        return ""

    def full_prompt(self) -> str:
        code = self.data["audio"]["language"].strip()
        language = f"Отвечай на языке: {LANGUAGES.get(code, code)}."
        if not code:  # снимок экрана приходит без вопроса, и язык по нему не понять
            own = i18n.UI_LANGUAGES[i18n.current()]
            language = f"Если язык вопроса неясен, отвечай на языке: {own}."
        parts = (
            BASE_PROMPT,
            self.data["system_prompt"].strip(),
            BREVITY[self.data["brevity"]][1],
            language,
        )
        return "\n\n".join(p for p in parts if p)

    def stt_key(self) -> str:
        """Ключ распознавания; если пуст, берётся ключ провайдера с тем же адресом."""
        audio = self.data["audio"]
        if audio["stt_api_key"]:
            return audio["stt_api_key"]
        url = audio["stt_base_url"].rstrip("/")
        for item in self.data["providers"].values():
            if url and item["base_url"].rstrip("/") == url:
                return item["api_key"]
        return ""

    def export_dir(self) -> Path:
        folder = self.data["export_dir"].strip()
        if folder:
            return Path(folder)
        if FROZEN:  # в профиле программы файлы никто не найдёт
            return Path(QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.DocumentsLocation
            )) / APP_NAME
        return self.path.parent / "exports"
