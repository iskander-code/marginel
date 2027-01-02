"""Настройка. Изменения применяются и сохраняются сразу, без отдельной кнопки."""
from __future__ import annotations

import threading

from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QGuiApplication
from PyQt6.QtWidgets import (
    QAbstractSpinBox, QButtonGroup, QDoubleSpinBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QSizePolicy, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from core import i18n, updates, voice
from core.audio_listener import local_whisper_available, loopback_devices
from core.config import (
    APP_NAME, MAX_FALLBACKS, PRESETS, PROFILE_NAMES, PROMPTER_HEIGHT, PROMPTER_SHIFT,
    PROMPTER_SPEED, PROMPTER_TOP, PROMPTER_WIDTH, RECENT_YEARS, THINKING, Config, is_local,
)
from core.hotkeys import parse_hotkey
from core.i18n import UI_LANGUAGES, t
from core.llm_client import describe_error, fetch_models
from core.scholar_search import PROVIDERS as CATALOGS
from core.version import APP_VERSION
from core.web_search import PROVIDERS
from ui.overlay import MAX_OPACITY, MIN_OPACITY
from ui.widgets import Button, Card, CheckBox, Combo, HotkeyField, Page, TabButton, label

HOTKEY_TITLES = {
    "toggle": "Показать или скрыть",
    "screenshot": "Вопрос по экрану",
    "add_screenshot": "Добавить снимок",
    "ask_clipboard": "Разобрать буфер",
    "focus_input": "Напечатать вопрос",
    "listen": "Слушать звук",
    "voice": "Управлять голосом",
    "voice_done": "Я договорил",
    "web": "Поиск в сети",
    "scholar": "Научный поиск",
    "click_through": "Клики сквозь окно",
    "expand": "Размер окна",
    "prompter": "Суфлёр",
    "prompter_pause": "Пауза суфлёра",
    "prompter_follow": "Суфлёр за голосом",
    "prompter_profile": "Профиль суфлёра",
    "previous": "Предыдущий ответ",
    "next": "Следующий ответ",
    "scroll_up": "Листать вверх",
    "scroll_down": "Листать вниз",
    "copy_code": "Скопировать код",
    "opacity_up": "Менее прозрачно",
    "opacity_down": "Более прозрачно",
    "move_left": "Окно влево",
    "move_right": "Окно вправо",
    "move_up": "Окно вверх",
    "move_down": "Окно вниз",
    "wipe": "Стереть и скрыть",
}


MAIN_KEYS = (  # остальные сочетания лежат под «Дополнительно»
    "toggle", "screenshot", "focus_input", "listen", "click_through", "prompter", "previous", "next",
    "scroll_up", "scroll_down", "wipe",
)
TABS = (  # значок, название, карточки
    ("chip", "Модель", ("model", "routing", "spares")),
    ("sound", "Звук и голос", ("sound", "voice")),
    ("prompter", "Суфлёр", ("prompter",)),
    ("search", "Поиск и файлы", ("materials", "web", "scholar")),
    ("window", "Окно и клавиши", ("window", "capture", "hotkeys")),
    ("system", "Система", ("updates", "session")),
)

KEY_PAGES = {  # где получить ключ
    "Google Gemini": "https://aistudio.google.com/apikey",
    "OpenRouter": "https://openrouter.ai/keys",
    "Groq": "https://console.groq.com/keys",
}
TAVILY_PAGE = "https://app.tavily.com"


class Note(QLabel):
    """Пояснение под полем. Пока сказать нечего, строка не занимает места."""

    def setText(self, text: str) -> None:
        super().setText(text)
        card = self.parentWidget()
        while card is not None and not isinstance(card, Card):
            card = card.parentWidget()
        if card is not None:
            card.show_row(self, bool(text))


class CustomizePage(Page):
    changed = pyqtSignal()          # настройки уже в config, можно применять
    opacity_changed = pyqtSignal(int)
    update_check_requested = pyqtSignal()
    recording = pyqtSignal(bool)    # на время записи глобальные клавиши отключаются
    _models_loaded = pyqtSignal(object, list, str)
    _devices_loaded = pyqtSignal(list)

    def __init__(self, config: Config):
        super().__init__(t("Настройка"))
        self.config = config
        self._loading = True
        self._timer = QTimer(self, singleShot=True, interval=500)
        self._timer.timeout.connect(self.changed)
        self._models_loaded.connect(self._on_models)
        self._devices_loaded.connect(self._on_devices)
        self.picks: list[tuple] = []  # карточка, провайдер, модель, ключ
        self.sections = {
            "model": self._model_card(),
            "routing": self._routing_card(),
            "spares": self._spare_card(),
            "window": self._window_card(),
            "capture": self._capture_card(),
            "prompter": self._prompter_card(),
            "sound": self._sound_card(),
            "voice": self._voice_card(),
            "materials": self._materials_card(),
            "web": self._web_card(),
            "scholar": self._scholar_card(),
            "session": self._session_card(),
            "hotkeys": self._hotkeys_card(),
        }
        if updates.installed():
            self.sections["updates"] = self._updates_card()
        for _, _, names in TABS:
            for name in names:
                if name in self.sections:
                    self.body.addWidget(self.sections[name])
        self.body.addStretch(1)
        for note in (self.model_note, self.routing_note, self.spare_note, self.stt_note, self.hotkey_note,
                     self.embed_note, self.materials_note):
            note.setText("")
        self._show_provider()
        self._sync_spares()
        self._sync_sound()
        self._sync_web()
        self._sync_materials()
        self._loading = False
        self._build_tabs()

    # --- вкладки -----------------------------------------------------------

    def _build_tabs(self) -> None:
        """Заголовок и вкладки стоят над прокруткой, поэтому видны всегда."""
        self.head = QWidget(self)
        column = QVBoxLayout(self.head)
        column.setContentsMargins(32, 6, 32, 10)
        column.setSpacing(12)
        line = QHBoxLayout()
        line.setSpacing(12)
        self.body.removeWidget(self.title)
        line.addWidget(self.title)
        line.addWidget(label(t("Изменения сохраняются сразу"), "hint"), 1, Qt.AlignmentFlag.AlignBottom)
        column.addLayout(line)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.tabs = QButtonGroup(self)
        for number, (icon, title, _) in enumerate(TABS):
            button = TabButton(icon, t(title))
            self.tabs.addButton(button, number)
            grid.addWidget(button, number // 3, number % 3)
        column.addLayout(grid)
        self.tabs.idClicked.connect(self.open_tab)
        self.open_tab(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.head.setGeometry(0, 0, self.width(), self.head.sizeHint().height())

    def open_tab(self, number: int) -> None:
        self.tabs.button(number).setChecked(True)
        for index, (_, _, names) in enumerate(TABS):
            for name in names:
                if name in self.sections:
                    self.sections[name].setVisible(index == number)
        self.verticalScrollBar().setValue(0)

    # --- карточки ----------------------------------------------------------

    def _model_card(self) -> Card:
        card = Card(t("Модель"), t("Кто отвечает на вопросы. Выберите сервис, вставьте ключ и загрузите список моделей."))
        self.provider = Combo()
        self.provider.addItems(self.config["providers"])
        self.provider.setCurrentText(self.config["provider"])
        self.provider.currentTextChanged.connect(self._switch_provider)
        self.base_url = self._line()
        self.api_key = self._line(secret=True)
        self.model = Combo(editable=True)
        self.model.editTextChanged.connect(self._touch)
        self.load_models = Button(t("Загрузить модели"))
        self.model_note = self._note()
        self.load_models.clicked.connect(
            lambda: self._fetch(
                self.model, self.load_models, self.model_note,
                self.base_url.text(), self.api_key.text(),
            )
        )
        card.row(t("Провайдер"), self.provider)
        self.key_page = Button(t("Получить ключ"))
        self.key_page.clicked.connect(lambda: self._open_key_page(self.config["provider"]))
        card.row(t("API-ключ"), self._beside(self.api_key, self.key_page))
        card.row(t("Модель"), self._beside(self.model, self.load_models))
        card.row("", self.model_note)
        self.thinking = Combo()
        for value, (title, _) in THINKING.items():
            self.thinking.addItem(t(title), value)
        self.thinking.setCurrentIndex(self.thinking.findData(self.config["thinking"]))
        self.thinking.currentIndexChanged.connect(self._touch)
        card.row(t("Размышление"), self.thinking, t("Чем меньше, тем быстрее первые слова ответа"))
        card.advanced()
        card.row("Base URL", self.base_url, t("Адрес сервиса. Меняйте, только если он свой: подходит любой OpenAI-совместимый"))
        return card

    def _spare_card(self) -> Card:
        card = Card(
            t("Резервные модели"),
            t("Если основная модель упёрлась в лимит или молчит, вопрос уйдёт резервной. "
            "Надёжнее взять её у другого провайдера: тогда сбой одного сервиса не страшен."),
        )
        self.spares: list[tuple[Combo, Combo]] = []
        self.spare_keys: list[QLineEdit] = []
        self.spare_note = self._note()
        saved = self.config["fallbacks"]
        for number in range(MAX_FALLBACKS):
            choice = saved[number] if number < len(saved) else {"provider": "", "model": ""}
            provider, model, key = self._pick(
                card, t("Резерв {0}", number + 1), t("Не использовать"), choice, self.spare_note
            )
            self.spares.append((provider, model))
            self.spare_keys.append(key)
        self.first_timeout = self._spin(
            QSpinBox(minimum=3, maximum=300, suffix=t(" с")), int(self.config["first_answer_timeout"])
        )
        card.row("", self.spare_note)
        card.advanced()
        card.row(t("Ждать ответа"), self.first_timeout, t("Сколько ждать первых слов, прежде чем спросить резервную"))
        return card

    def _routing_card(self) -> Card:
        card = Card(
            t("Автовыбор модели"),
            t("Умную модель можно включить и вручную: кнопка с тремя точками в окне сессии."),
        )
        routing = self.config["routing"]
        self.routing = self._check(
            t("Подбирать модель под задачу"), routing["enabled"]
        )
        self.routing.toggled.connect(self._sync_spares)
        card.row("", self.routing, t("Быстрая отвечает на текст и речь, умная разбирает снимки экрана"))
        self.routing_note = self._note()
        self.slots: dict[str, tuple[Combo, Combo]] = {}
        for name, title in (("fast", t("Быстрая")), ("smart", t("Умная"))):
            provider, model, _ = self._pick(
                card, title, t("Основная модель"), routing[name], self.routing_note
            )
            self.slots[name] = (provider, model)
        card.row("", self.routing_note)
        return card

    def _pick(self, card: Card, title: str, empty: str, choice: dict, note: Note) -> tuple:
        """Выбор модели: провайдер, при необходимости его ключ и Model ID."""
        provider = Combo()
        provider.addItem(empty, "")
        for name in self.config["providers"]:
            provider.addItem(name, name)
        model = Combo(editable=True)
        model.lineEdit().setPlaceholderText(t("Модель"))
        if choice["provider"]:
            provider.setCurrentIndex(provider.findData(choice["provider"]))
            model.setEditText(choice["model"])
        load = Button(t("Загрузить модели"))
        provider.currentIndexChanged.connect(self._sync_spares)
        model.editTextChanged.connect(self._touch)
        load.clicked.connect(lambda: self._fetch_pick(provider, model, load, note))
        provider.setProperty("button", load)
        key = QLineEdit(placeholderText=t("API-ключ"))
        key.setEchoMode(QLineEdit.EchoMode.Password)
        key.textEdited.connect(lambda text: self._set_spare_key(provider, text))
        page = Button(t("Получить ключ"))
        page.clicked.connect(lambda: self._open_key_page(provider.currentData()))
        key.setProperty("button", page)
        row = QWidget()
        row.setLayout(self._beside(key, page))
        row.layout().setContentsMargins(0, 0, 0, 0)
        key.setProperty("row", row)
        card.row(title, provider)
        card.row("", row)
        line = self._beside(model, load)
        provider.setProperty("line", line)
        card.row("", line)
        self.picks.append((card, provider, model, key))
        return provider, model, key

    def _sync_spares(self, *_args) -> None:
        for card, provider, model, _ in self.picks:
            allowed = card is not self.sections["routing"] or self.routing.isChecked()
            used = allowed and bool(provider.currentData())
            provider.setEnabled(allowed)
            model.setEnabled(used)
            provider.property("button").setEnabled(used)
            card.show_row(provider, allowed)
            card.show_row(provider.property("line"), used)
        self._show_spare_keys()
        self._touch()

    def _show_spare_keys(self) -> None:
        """Поле ключа нужно, только если провайдер другой и не на этом компьютере."""
        for card, provider, _, key in self.picks:
            name = provider.currentData()
            item = self.config["providers"].get(name)
            needed = (
                bool(item) and provider.isEnabled()
                and name != self.config["provider"] and not is_local(item["base_url"])
            )
            card.show_row(key.property("row"), needed)
            key.property("button").setVisible(name in KEY_PAGES)
            if needed and key.text() != item["api_key"]:
                key.setText(item["api_key"])

    def _set_spare_key(self, provider: Combo, text: str) -> None:
        self.config["providers"][provider.currentData()]["api_key"] = text.strip()
        self._show_spare_keys()
        self._touch()

    @staticmethod
    def _open_key_page(provider: str) -> None:
        QDesktopServices.openUrl(QUrl(KEY_PAGES[provider]))

    def _fetch_pick(self, provider: Combo, model: Combo, button: Button, note: Note) -> None:
        self._touch()
        item = self.config["providers"][provider.currentData()]
        self._fetch(model, button, note, item["base_url"], item["api_key"])

    def _session_card(self) -> Card:
        card = Card(t("История и записи"), t("Хранятся только на этом компьютере."))
        self.save_history = self._check(
            t("Сохранять историю"), self.config["save_history"]
        )
        self.auto_export = self._check(
            t("Сохранять запись сессии в файл"), self.config["auto_export"]
        )
        self.auto_summary = self._check(
            t("Добавлять итог"), self.config["auto_summary"]
        )
        self.export_dir = self._line(self.config["export_dir"])
        self.export_dir.setPlaceholderText(str(self.config.export_dir()))
        choose = Button(t("Выбрать"))
        choose.clicked.connect(self._choose_folder)
        self.clipboard = self._check(
            t("Замечать скопированный текст во время сессии"), self.config["clipboard_watch"]
        )
        card.row("", self.save_history, t("Прошлые вопросы и ответы видны на экране «История»"))
        card.row("", self.auto_export, t("Ответы и расшифровка разговора в формате .md"))
        card.row("", self.auto_summary, t("Краткий вывод в конце записи, ещё один запрос к модели"))
        card.row("", self.clipboard, t("Текст ждёт в памяти и уходит модели только по вашей команде"))
        card.advanced()
        card.row(t("Папка для файлов"), self._beside(self.export_dir, choose))
        self._sync_session()
        for box in (self.save_history, self.auto_export):
            box.toggled.connect(self._sync_session)
        return card

    def _sync_session(self, *_args) -> None:
        self.auto_export.setEnabled(self.save_history.isChecked())
        self.auto_summary.setEnabled(self.save_history.isChecked())
        self.export_dir.setEnabled(
            self.save_history.isChecked() and self.auto_export.isChecked()
        )

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, t("Папка для файлов"), str(self.config.export_dir().parent),
            options=QFileDialog.Option.DontUseNativeDialog | QFileDialog.Option.ShowDirsOnly,
        )
        if folder:
            self.export_dir.setText(folder)

    def _window_card(self) -> Card:
        ui = self.config["ui"]
        card = Card(t("Окно"))
        self.opacity = QSlider(Qt.Orientation.Horizontal, maximum=MAX_OPACITY - MIN_OPACITY)
        self.opacity.setValue(MAX_OPACITY - ui["opacity"])
        self.opacity_value = label(f"{self.opacity.value()}%", "muted")
        self.opacity_value.setFixedWidth(40)
        self.opacity.valueChanged.connect(self._on_opacity)
        self.font_size = self._spin(QSpinBox(minimum=8, maximum=24), int(ui["font_size"]))
        self.masked = self._check(t("Маскировка"), ui["masked"])
        self.hidden = self._check(
            t("Скрывать окна {0} от записи экрана", APP_NAME), ui["hide_from_capture"]
        )
        self.ui_language = Combo()
        for value, name in UI_LANGUAGES.items():
            self.ui_language.addItem(name, value)
        self.ui_language.setCurrentIndex(self.ui_language.findData(i18n.current()))
        self.ui_language.currentIndexChanged.connect(self._touch)
        # Подпись на трёх языках, чтобы её нашёл каждый.
        card.row("Язык · Тіл · Language", self.ui_language)
        card.row(t("Прозрачность"), self._beside(self.opacity, self.opacity_value))
        card.row(t("Размер шрифта"), self.font_size)
        self.low_end = self._check(
            t("Экономия ресурсов"), ui["low_end"]
        )
        card.row("", self.hidden, t("Окна не видны в Zoom, Teams и на записи. Проверить можно в «Помощи»"))
        card.row("", self.low_end, t("Для слабого ноутбука: без анимаций, снимки экрана менее чёткие"))
        card.row("", self.masked, t("Мелкий приглушённый текст без рамок, незаметный со стороны"))
        return card

    def _capture_card(self) -> Card:
        screen = self.config["screen"]
        card = Card(t("Снимки экрана"))
        self.monitor = Combo()
        self._list_monitors(
            self.monitor, t("Тот, на котором курсор"), self.config["screen"]["monitor"]
        )
        self.monitor.currentIndexChanged.connect(self._touch)
        self.detail = Combo()
        for text, side in ((t("Экономно"), 1280), (t("Обычно"), 1920), (t("Мелкий текст"), 2880)):
            self.detail.addItem(t("{0}, до {1} точек", text, side), side)
        side = self.config["screen"]["max_side"]
        if self.detail.findData(side) < 0:
            self.detail.addItem(t("Своё, до {0} точек", side), side)
        self.detail.setCurrentIndex(self.detail.findData(side))
        self.detail.currentIndexChanged.connect(self._touch)
        self.auto_shot = self._check(t("Авто-снимок при изменении"), screen["auto"])
        self.auto_interval = self._spin(
            QSpinBox(minimum=1, maximum=60, suffix=t(" с")), screen["auto_interval"]
        )
        self.auto_cooldown = self._spin(
            QSpinBox(minimum=3, maximum=300, suffix=t(" с")), screen["auto_cooldown"]
        )
        self.auto_level = Combo()
        for text, level in (
            (t("Высокая: новая строка или окно"), 2), (t("Обычная: новый вопрос или слайд"), 5),
            (t("Низкая: сменился почти весь экран"), 25),
        ):
            self.auto_level.addItem(text, level)
        if self.auto_level.findData(screen["auto_level"]) < 0:
            self.auto_level.addItem(f"{screen['auto_level']}%", screen["auto_level"])
        self.auto_level.setCurrentIndex(self.auto_level.findData(screen["auto_level"]))
        self.auto_level.currentIndexChanged.connect(self._touch)
        card.row("", self.auto_shot, t(
            "В начале сессии. Новый слайд или вопрос на экране сам уходит модели, каждый снимок — "
            "отдельный запрос"
        ))
        card.row(t("Снимать монитор"), self.monitor)
        card.row(t("Чёткость снимка"), self.detail)
        card.advanced()
        card.row(t("Проверять каждые"), self.auto_interval)
        card.row(t("Снимать не чаще"), self.auto_cooldown, t("Один снимок за это время, даже если экран меняется чаще"))
        card.row(t("Чувствительность"), self.auto_level)
        return card

    def _prompter_card(self) -> Card:
        ui = self.config["ui"]
        card = Card(
            t("Суфлёр"),
            t("Ответ едет полоской вверху экрана, под камерой, и взгляд остаётся на собеседнике."),
        )

        def number(limits, step, suffix, value):
            low, high = limits
            box = QSpinBox(minimum=low, maximum=high, singleStep=step, suffix=suffix)
            return self._spin(box, int(value))

        pixels = t(" точек")
        self.prompter_speed = number(PROMPTER_SPEED, 10, t(" слов/мин"), ui["prompter_speed"])
        self.prompter_width = number(PROMPTER_WIDTH, 20, pixels, ui["prompter_width"])
        self.prompter_height = number(PROMPTER_HEIGHT, 4, pixels, ui["prompter_height"])
        self.prompter_top = number(PROMPTER_TOP, 4, pixels, ui["prompter_top"])
        self.prompter_mode = Combo()
        self.prompter_mode.addItem(t("Прокрутка"), "scroll")
        self.prompter_mode.addItem(t("Короткие фразы по 2–4 слова"), "phrases")
        self.prompter_mode.setCurrentIndex(self.prompter_mode.findData(ui["prompter_mode"]))
        self.prompter_mode.currentIndexChanged.connect(self._touch)
        self.prompter_column = Combo()
        self.prompter_column.addItem(t("Во всю полоску"), 0)
        for width in sorted({280, 320, 360, 480, 640, ui["prompter_column"]} - {0}):
            name = f"{width}{pixels}"
            self.prompter_column.addItem(
                t("{0}, около 3 слов в строке", name) if width in (320, 360) else name, width
            )
        self.prompter_column.setCurrentIndex(self.prompter_column.findData(ui["prompter_column"]))
        self.prompter_column.currentIndexChanged.connect(self._sync_prompter)
        self.prompter_large = self._check(t("Крупные буквы"), ui["prompter_large"])
        self.prompter_follow = self._check(t("Прокручивать за голосом"), ui["prompter_follow"])
        self.prompter_start = self._check(t("Начинать сессию с суфлёра"), ui["prompter_on_start"])
        self.profile = Combo()
        for index in range(len(PROFILE_NAMES)):
            self.profile.addItem(self.config.profile_name(index), index)
        self.profile.setCurrentIndex(ui["prompter_profile"])
        self.profile.currentIndexChanged.connect(self._switch_profile)
        self.profile_name = self._line(self.config.profile_name(ui["prompter_profile"]))
        self.profile_name.setMaxLength(40)
        self.prompter_monitor = Combo()
        self._list_monitors(self.prompter_monitor, t("Тот, где окно сессии"), ui["prompter_monitor"])
        self.prompter_monitor.currentIndexChanged.connect(self._touch)
        self.prompter_shift = number(PROMPTER_SHIFT, 10, pixels, ui["prompter_shift"])
        card.row("", self.prompter_start)
        card.row("", self.prompter_follow, t("Вы читаете, и текст едет; вы молчите, и он стоит. Звук с микрофона уходит на распознавание"))
        card.row("", self.prompter_large, t("Видно с вытянутой руки"))
        card.row(t("Показ"), self.prompter_mode, t("Короткие фразы сменяются на одном месте, и глаза не бегают"))
        card.row(t("Скорость"), self.prompter_speed, t("На ходу её меняет колесо мыши над полоской"))
        card.row(t("Ширина текста"), self.prompter_column, t("Узкая колонка держит взгляд у камеры"))
        card.row(t("Профиль"), self.profile, t("У каждой камеры свои монитор, место и ширина"))
        card.row(t("Монитор"), self.prompter_monitor)
        card.advanced()
        card.row(t("Название профиля"), self.profile_name)
        card.row(t("Ширина полоски"), self.prompter_width)
        card.row(t("Высота полоски"), self.prompter_height, t("От неё зависит размер букв"))
        card.row(t("Отступ сверху"), self.prompter_top)
        card.row(t("Сдвиг вбок"), self.prompter_shift, t("Если камера не по центру: минус влево, плюс вправо"))
        card.show_row(self.prompter_width, not ui["prompter_column"])
        return card

    @staticmethod
    def _list_monitors(combo: Combo, first: str, saved: str) -> None:
        combo.addItem(first, "")
        for number, screen in enumerate(QGuiApplication.screens(), start=1):
            size = screen.size() * screen.devicePixelRatio()
            combo.addItem(t("Монитор {0} ({1}×{2})", number, size.width(), size.height()), screen.name())
        if combo.findData(saved) < 0:
            combo.addItem(t("Прежний монитор (не подключён)"), saved)
        combo.setCurrentIndex(combo.findData(saved))

    def _switch_profile(self, index: int) -> None:
        if not self._loading:
            self.config.use_profile(index)
            self.sync()
            self._timer.start()

    def _sync_prompter(self, *_args) -> None:
        self.sections["prompter"].show_row(self.prompter_width, not self.prompter_column.currentData())
        self._touch()

    def _sound_card(self) -> Card:
        audio = self.config["audio"]
        card = Card(
            t("Звук"),
            t("Программа слышит разговор и отвечает на вопросы из него."),
        )
        self.source = Combo()
        for value, text in (
            ("system", t("Звук компьютера")), ("both", t("Компьютер и микрофон")), ("mic", t("Микрофон")),
        ):
            self.source.addItem(text, value)
        self.source.setCurrentIndex(self.source.findData(audio["source"]))
        self.source.currentIndexChanged.connect(self._touch)
        self.device = Combo()
        self.device.addItem(t("Основное устройство Windows"), "")
        if audio["device"]:
            self.device.addItem(self._device_title(audio["device"]), audio["device"])
            self.device.setCurrentIndex(1)
        self.device.currentIndexChanged.connect(self._touch)
        self.stt_mode = Combo()
        self.stt_mode.addItem(t("Облачное"), "cloud")
        installed = local_whisper_available()
        self.stt_mode.addItem(
            t("На этом компьютере") + ("" if installed else t(" (faster-whisper не установлен)")),
            "local",
        )
        self.stt_mode.setCurrentIndex(max(0, self.stt_mode.findData(audio["mode"])))
        self.stt_mode.currentIndexChanged.connect(self._sync_sound)
        self.stt_url = self._line(audio["stt_base_url"])
        self.stt_key = self._line(audio["stt_api_key"], secret=True)
        self.stt_key.setPlaceholderText(t("Пусто — ключ провайдера с тем же адресом"))
        self.stt_model = Combo(editable=True)
        self.stt_model.setEditText(audio["stt_model"])
        self.stt_model.editTextChanged.connect(self._touch)
        self.load_stt = Button(t("Загрузить модели"))
        self.load_stt.clicked.connect(self._fetch_stt)
        self.stt_note = self._note()
        self.local_model = self._line(audio["local_model"])
        self.threshold = self._spin(
            QDoubleSpinBox(decimals=4, minimum=0.0005, maximum=0.5, singleStep=0.001),
            audio["rms_threshold"],
        )
        self.phrases = self._spin(
            QSpinBox(minimum=3, maximum=5), max(3, min(5, int(audio["context_phrases"])))
        )
        self.listen_on_start = self._check(
            t("Слушать с начала сессии"), audio["listen_on_start"]
        )
        self.auto_answer = self._check(
            t("Отвечать самой, без вашей команды"), audio["auto_answer"]
        )
        self.stt_row = self._beside(self.stt_model, self.load_stt)
        card.row("", self.listen_on_start)
        card.row("", self.auto_answer, t("После каждой фразы собеседника. Ваши слова с микрофона ответа не вызывают"))
        card.row(t("Источник"), self.source, t("С микрофоном нужны наушники, иначе он услышит и собеседника"))
        card.row(t("Модель речи"), self.stt_row, t("Превращает речь в текст. Без неё программа не слышит"))
        card.row(t("Локальная модель"), self.local_model, t("Скачается при первом использовании"))
        card.row("", self.stt_note)
        card.advanced()
        card.row(t("Распознавание"), self.stt_mode)
        card.row("Base URL", self.stt_url, t("Сервис распознавания может быть другим, чем у основной модели"))
        card.row(t("API-ключ"), self.stt_key)
        card.row(t("Устройство"), self.device)
        card.row(t("Порог громкости"), self.threshold, t("Речь не слышна — уменьшите. Мешает шум — увеличьте"))
        card.row(t("Фраз в контексте"), self.phrases, t("Сколько последних фраз модель видит вместе с вопросом"))
        return card

    def _voice_card(self) -> Card:
        card = Card(
            t("Управление голосом"),
            t("Скажите обращение и сразу, без паузы, команду или вопрос. Список команд — в «Помощи»."),
        )
        self.voice_name = self._line(self.config["voice"]["name"])
        self.voice_name.setPlaceholderText(voice.call_word(""))
        self.voice_start = self._check(
            t("Включать с начала сессии"), self.config["voice"]["with_session"]
        )
        card.row("", self.voice_start, t("Пока режим включён, фразы с микрофона уходят на распознавание"))
        card.row(t("Обращение"), self.voice_name, t("Слово часто звучит в разговоре и мешает? Впишите своё"))
        return card

    def _web_card(self) -> Card:
        web = self.config["web"]
        card = Card(
            t("Поиск в сети"),
            t("Перед ответом программа ищет по вашему вопросу и показывает источники. Текст вопроса "
            "или услышанная фраза уходит поисковику."),
        )
        self.web_on = self._check(t("Включать с начала сессии"), web["enabled"])
        self.web_links = self._check(t("Читать страницы по ссылкам из вопроса"), web["read_links"])
        self.web_provider = Combo()
        for value, title in PROVIDERS.items():
            self.web_provider.addItem(title, value)
        self.web_provider.setCurrentIndex(self.web_provider.findData(web["provider"]))
        self.web_provider.currentIndexChanged.connect(self._sync_web)
        self.web_key = self._line(web["tavily_key"], secret=True)
        self.web_key.setPlaceholderText(t("Вставьте ключ"))
        get = Button(t("Получить ключ"))
        get.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(TAVILY_PAGE)))
        self.web_key_row = self._beside(self.web_key, get)
        self.web_results = self._spin(QSpinBox(minimum=3, maximum=5), web["results"])
        card.row("", self.web_on, t("В окне сессии поиск включает и выключает глобус"))
        card.row("", self.web_links, t("Работает и без поиска, если в вопросе есть адрес страницы"))
        card.row(t("Поисковик"), self.web_provider)
        card.row(t("API-ключ"), self.web_key_row)
        card.advanced()
        card.row(t("Результатов"), self.web_results)
        return card

    def _sync_web(self, *_args) -> None:
        self.sections["web"].show_row(self.web_key_row, self.web_provider.currentData() == "tavily")
        self._touch()

    def _scholar_card(self) -> Card:
        scholar = self.config["scholar"]
        card = Card(
            t("Научный поиск"),
            t("Перед ответом программа ищет статьи и просит модель ссылаться только на них. Текст "
            "вопроса или услышанная фраза уходит каталогу."),
        )
        self.scholar_on = self._check(t("Включать с начала сессии"), scholar["enabled"])
        self.scholar_provider = Combo()
        for value, title in CATALOGS.items():
            self.scholar_provider.addItem(title, value)
        self.scholar_provider.setCurrentIndex(self.scholar_provider.findData(scholar["provider"]))
        self.scholar_provider.currentIndexChanged.connect(self._touch)
        self.scholar_results = self._spin(QSpinBox(minimum=3, maximum=5), scholar["results"])
        self.scholar_years = Combo()
        self.scholar_years.addItem(t("Все"), False)
        self.scholar_years.addItem(t("Последние {0} лет", RECENT_YEARS), True)
        self.scholar_years.setCurrentIndex(int(scholar["recent"]))
        self.scholar_years.currentIndexChanged.connect(self._touch)
        card.row("", self.scholar_on, t("В окне сессии его включает и выключает шапочка"))
        card.row(t("Каталог"), self.scholar_provider, t("Ключ не нужен. На английском находится больше"))
        card.advanced()
        card.row(t("Статей"), self.scholar_results)
        card.row(t("Годы"), self.scholar_years)
        return card

    def _materials_card(self) -> Card:
        chosen = self.config["materials"]
        card = Card(
            t("Материалы"),
            t("Файлы добавляются на главной. Здесь — как искать в них ответ."),
        )
        self.semantic = self._check(t("Искать и по смыслу"), chosen["semantic"])
        self.semantic.toggled.connect(self._sync_materials)
        self.embed_provider = Combo()
        self.embed_provider.addItem(t("Как у основной модели"), "")
        for name in self.config["providers"]:
            self.embed_provider.addItem(name, name)
        self.embed_provider.setCurrentIndex(
            max(0, self.embed_provider.findData(chosen["embed_provider"]))
        )
        self.embed_provider.currentIndexChanged.connect(self._switch_embed_provider)
        self.embed_model = Combo(editable=True)
        self.embed_model.lineEdit().setPlaceholderText(t("Выбрать автоматически"))
        self.embed_model.setEditText(chosen["embed_model"])
        self.embed_model.editTextChanged.connect(self._touch)
        self.load_embed = Button(t("Загрузить модели"))
        self.load_embed.clicked.connect(self._fetch_embed)
        self.embed_note, self.materials_note = self._note(), self._note()
        self.past_sessions = self._check(
            t("Учитывать прошлые сессии"), chosen["past_sessions"]
        )
        self.embed_row = self._beside(self.embed_model, self.load_embed)
        card.row("", self.past_sessions, t("Подходящие места из сохранённых записей уходят модели вместе с вопросом"))
        card.row("", self.semantic, t("Находит и сказанное другими словами. Файлы, записи сессий и вопросы уходят сервису поиска"))
        card.row("", self.materials_note)
        card.advanced()
        card.row(t("Сервис поиска"), self.embed_provider)
        card.row(t("Модель"), self.embed_row)
        card.row("", self.embed_note)
        return card

    def _sync_materials(self, *_args) -> None:
        card, on = self.sections["materials"], self.semantic.isChecked()
        card.show_row(self.embed_provider, on)
        card.show_row(self.embed_row, on)
        card.fold.setVisible(on)
        if not on:
            self.embed_note.setText("")
        self._touch()

    def _switch_embed_provider(self, *_args) -> None:
        """У другого провайдера свои модели: прежнее имя ему не подойдёт."""
        was, self._loading = self._loading, True
        self.embed_model.clear()
        self.embed_model.setEditText("")
        self._loading = was
        self._touch()

    def _fetch_embed(self) -> None:
        self._touch()
        item = self.config["providers"][self.embed_provider.currentData() or self.config["provider"]]
        self._fetch(self.embed_model, self.load_embed, self.embed_note, item["base_url"], item["api_key"])

    def show_materials(self, text: str) -> None:
        """Состояние поиска по смыслу."""
        self.materials_note.setText(text)

    def _updates_card(self) -> Card:
        card = Card(t("Обновления"), t("Установлена версия {0}.", APP_VERSION))
        self.auto_update = self._check(
            t("Обновлять автоматически"), self.config["auto_update"]
        )
        check = Button(t("Проверить сейчас"))
        check.clicked.connect(self.update_check_requested)
        self.update_note = self._note()
        card.row("", self.auto_update, t("Новая версия скачается сама и поставится при следующем запуске"))
        card.row("", check)
        card.row("", self.update_note)
        return card

    def show_update(self, text: str) -> None:
        if "updates" in self.sections:
            self.update_note.setText(text)

    def _hotkeys_card(self) -> Card:
        card = Card(
            t("Горячие клавиши"),
            t("Нажмите на сочетание, чтобы заменить его. Сочетания с одним Ctrl и стрелками работают, "
              "только пока окно сессии на экране, и не мешают другим программам, когда оно скрыто."),
        )
        self.hotkey_note = self._note()
        card.row("", self.hotkey_note)
        self.hotkeys: dict[str, HotkeyField] = {}
        rare = [name for name in HOTKEY_TITLES if name not in MAIN_KEYS]
        for action in (*MAIN_KEYS, *rare):
            if action == rare[0]:
                card.advanced()
            title = t(HOTKEY_TITLES[action])
            field = HotkeyField(self.config["hotkeys"][action])
            field.setAccessibleName(title)
            field.recording.connect(self.recording)
            field.picked.connect(lambda combo, name=action: self._set_hotkey(name, combo))
            self.hotkeys[action] = field
            card.row(title, field)
        return card

    # --- заготовки полей ---------------------------------------------------

    def _line(self, text: str = "", secret: bool = False) -> QLineEdit:
        field = QLineEdit(text)
        if secret:
            field.setEchoMode(QLineEdit.EchoMode.Password)
        field.textChanged.connect(self._touch)
        return field

    def _check(self, text: str, value: bool) -> CheckBox:
        box = CheckBox(text)
        box.setChecked(value)
        box.toggled.connect(self._touch)
        return box

    def _spin(self, box, value):
        box.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        box.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        box.wheelEvent = lambda event: event.ignore()
        box.setFixedWidth(150)
        box.setValue(value)
        box.valueChanged.connect(self._touch)
        return box

    @staticmethod
    def _note() -> Note:
        note = Note("", objectName="muted", wordWrap=True)
        note.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        return note

    @staticmethod
    def _beside(first, second) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(first, 1)
        row.addWidget(second)
        return row

    @staticmethod
    def _device_title(name: str) -> str:
        return name.removesuffix(" [Loopback]")

    # --- сохранение --------------------------------------------------------

    def _touch(self, *_args) -> None:
        """Переносит поля в config; применение откладывается, пока пользователь печатает."""
        if self._loading:
            return
        config = self.config
        config["providers"][config["provider"]] = {
            "base_url": self.base_url.text().strip(),
            "api_key": self.api_key.text().strip(),
            "model": self.model.currentText().strip(),
        }
        config["fallbacks"] = [
            {"provider": provider.currentData(), "model": model.currentText().strip()}
            for provider, model in self.spares
            if provider.currentData()
        ]
        config["routing"] = {"enabled": self.routing.isChecked()} | {
            name: {"provider": provider.currentData(), "model": model.currentText().strip()}
            for name, (provider, model) in self.slots.items()
        }
        config["thinking"] = self.thinking.currentData()
        config["first_answer_timeout"] = self.first_timeout.value()
        config["save_history"] = self.save_history.isChecked()
        config["auto_export"] = self.auto_export.isChecked()
        config["auto_summary"] = self.auto_summary.isChecked()
        if "updates" in self.sections:
            config["auto_update"] = self.auto_update.isChecked()
        config["export_dir"] = self.export_dir.text().strip()
        config["clipboard_watch"] = self.clipboard.isChecked()
        config["voice"].update(
            name=self.voice_name.text().strip(), with_session=self.voice_start.isChecked()
        )
        config["web"].update(
            enabled=self.web_on.isChecked(), provider=self.web_provider.currentData(),
            tavily_key=self.web_key.text().strip(), results=self.web_results.value(),
            read_links=self.web_links.isChecked(),
        )
        config["scholar"].update(
            enabled=self.scholar_on.isChecked(), provider=self.scholar_provider.currentData(),
            results=self.scholar_results.value(),
            recent=self.scholar_years.currentData(),
        )
        config["materials"].update(
            semantic=self.semantic.isChecked(), embed_provider=self.embed_provider.currentData(),
            embed_model=self.embed_model.currentText().strip(),
            past_sessions=self.past_sessions.isChecked(),
        )
        config["screen"].update(
            monitor=self.monitor.currentData(), max_side=self.detail.currentData(),
            auto=self.auto_shot.isChecked(), auto_interval=self.auto_interval.value(),
            auto_cooldown=self.auto_cooldown.value(), auto_level=self.auto_level.currentData(),
        )
        chosen = self.ui_language.currentData()
        if config["ui"]["language"] or chosen != i18n.current():  # пусто — язык Windows
            config["ui"]["language"] = chosen
        config["ui"].update(
            opacity=MAX_OPACITY - self.opacity.value(),
            font_size=self.font_size.value(),
            masked=self.masked.isChecked(),
            hide_from_capture=self.hidden.isChecked(),
            prompter_speed=self.prompter_speed.value(),
            prompter_width=self.prompter_width.value(),
            prompter_height=self.prompter_height.value(),
            prompter_mode=self.prompter_mode.currentData(),
            prompter_column=self.prompter_column.currentData(),
            prompter_large=self.prompter_large.isChecked(),
            prompter_top=self.prompter_top.value(),
            prompter_monitor=self.prompter_monitor.currentData(),
            prompter_shift=self.prompter_shift.value(),
            prompter_follow=self.prompter_follow.isChecked(),
            prompter_on_start=self.prompter_start.isChecked(),
            low_end=self.low_end.isChecked(),
        )
        config.store_profile(self.profile_name.text().strip())
        self.profile.setItemText(
            self.profile.currentIndex(), config.profile_name(config["ui"]["prompter_profile"])
        )
        config["audio"].update(
            source=self.source.currentData(),
            device=self.device.currentData() or "",
            mode=self.stt_mode.currentData(),
            stt_base_url=self.stt_url.text().strip(),
            stt_api_key=self.stt_key.text().strip(),
            stt_model=self.stt_model.currentText().strip(),
            local_model=self.local_model.text().strip() or "base",
            rms_threshold=self.threshold.value(),
            context_phrases=self.phrases.value(),
            listen_on_start=self.listen_on_start.isChecked(),
            auto_answer=self.auto_answer.isChecked(),
        )
        self._timer.start()

    def flush(self) -> None:
        """Применяет отложенные изменения немедленно."""
        if self._timer.isActive():
            self._timer.stop()
            self.changed.emit()

    def sync(self) -> None:
        """Подхватывает то, что поменяли клавишами или из меню."""
        self._loading = True
        ui = self.config["ui"]
        self.opacity.setValue(MAX_OPACITY - ui["opacity"])
        self.masked.setChecked(ui["masked"])
        self.prompter_mode.setCurrentIndex(self.prompter_mode.findData(ui["prompter_mode"]))
        self.prompter_follow.setChecked(ui["prompter_follow"])
        self.profile.setCurrentIndex(ui["prompter_profile"])
        name = self.config.profile_name(ui["prompter_profile"])
        if self.profile_name.text() != name:
            self.profile_name.setText(name)
        for combo, key in (
            (self.prompter_monitor, "prompter_monitor"), (self.prompter_column, "prompter_column"),
        ):
            if combo.findData(ui[key]) < 0:
                lost = key == "prompter_monitor"
                combo.addItem(
                    t("Прежний монитор (не подключён)") if lost else f"{ui[key]}{t(' точек')}", ui[key]
                )
            combo.setCurrentIndex(combo.findData(ui[key]))
        for box, key in (
            (self.prompter_width, "prompter_width"), (self.prompter_top, "prompter_top"),
            (self.prompter_shift, "prompter_shift"),
        ):
            box.setValue(ui[key])
        self._sync_prompter()
        self._loading = False

    # --- поведение ---------------------------------------------------------

    def _on_opacity(self, value: int) -> None:
        self.opacity_value.setText(f"{value}%")
        if not self._loading:
            self.opacity_changed.emit(MAX_OPACITY - value)
            self._touch()

    def _show_provider(self) -> None:
        was, self._loading = self._loading, True
        name = self.config["provider"]
        item = self.config["providers"][name]
        self.base_url.setText(item["base_url"] or PRESETS.get(name, ""))
        self.api_key.setText(item["api_key"])
        self.api_key.setPlaceholderText(t("Не нужен") if name == "Ollama" else t("Вставьте ключ"))
        self.model.clear()
        self.model.setEditText(item["model"])
        self.model_note.setText("")
        self.key_page.setVisible(name in KEY_PAGES)
        if not self.base_url.text():  # без адреса не начать, поэтому поле сразу на виду
            self.sections["model"].fold.open()
        self._loading = was

    def _switch_provider(self, name: str) -> None:
        self.config["provider"] = name
        self._show_provider()
        self._show_spare_keys()
        self._touch()

    def _sync_sound(self, *_args) -> None:
        cloud = self.stt_mode.currentData() == "cloud"
        for widget in (self.stt_url, self.stt_key, self.stt_model, self.load_stt):
            widget.setEnabled(cloud)
        self.local_model.setEnabled(not cloud)
        card = self.sections["sound"]
        for field in (self.stt_row, self.stt_url, self.stt_key):
            card.show_row(field, cloud)
        card.show_row(self.local_model, not cloud)
        self._touch()

    def _set_hotkey(self, action: str, combo: str) -> None:
        def same(used: str) -> bool:
            try:
                return parse_hotkey(used) == parse_hotkey(combo)
            except ValueError:  # config.json правили вручную
                return False

        for other, used in self.config["hotkeys"].items():
            if other != action and same(used):
                title = t(HOTKEY_TITLES.get(other, other))
                self.hotkey_note.setText(t("Это сочетание уже занято: «{0}».", title))
                return
        self.hotkey_note.setText("")
        self.config["hotkeys"][action] = combo
        self.hotkeys[action].set_combo(combo)
        self._touch()

    # --- фоновые запросы ---------------------------------------------------

    def _in_background(self, work) -> None:
        def run():
            try:
                work()
            except RuntimeError:
                pass  # приложение уже закрывается

        threading.Thread(target=run, daemon=True).start()

    def load_devices(self) -> None:
        def work():
            try:
                names = loopback_devices()
            except Exception:
                names = []  # останется основное устройство
            self._devices_loaded.emit(names)

        self._in_background(work)

    def _on_devices(self, names: list) -> None:
        was, self._loading = self._loading, True
        current = self.config["audio"]["device"]
        self.device.clear()
        self.device.addItem(t("Основное устройство Windows"), "")
        for name in names:
            self.device.addItem(self._device_title(name), name)
        if current and current not in names:
            self.device.addItem(t("{0} (не подключено)", self._device_title(current)), current)
        self.device.setCurrentIndex(max(0, self.device.findData(current)))
        self._loading = was

    def _fetch_stt(self) -> None:
        self._touch()
        self._fetch(
            self.stt_model, self.load_stt, self.stt_note, self.stt_url.text(), self.config.stt_key()
        )

    def _fetch(self, combo: Combo, button: Button, note, url: str, key: str) -> None:
        button.setEnabled(False)
        note.setText(t("Загружаю список…"))
        target = (combo, button, note, self.config["provider"])

        def work():
            models, error = [], ""
            try:
                models = fetch_models(url.strip(), key.strip())
            except Exception as exc:
                error = describe_error(exc)
            self._models_loaded.emit(target, models, error)

        self._in_background(work)

    def _on_models(self, target, models: list, error: str) -> None:
        combo, button, note, provider = target
        button.setEnabled(True)
        spare = any(combo is model for _, _, model, _ in self.picks)
        if combo is self.stt_model:
            button.setEnabled(self.stt_mode.currentData() == "cloud")
            speech = [m for m in models if "whisper" in m.lower() or "transcri" in m.lower()]
            models = speech or models
        elif combo is self.embed_model:
            models = [m for m in models if "embed" in m.lower()] or models
        elif not spare and provider != self.config["provider"]:
            return  # пока шёл запрос, выбрали другого провайдера
        if error:
            note.setText(error)
            return
        self._loading = True
        current = combo.currentText()
        combo.clear()
        combo.addItems(models)
        combo.setEditText(current or (models[0] if combo is self.stt_model and models else ""))
        self._loading = False
        self._touch()
        note.setText(t("Моделей: {0}. Выберите из списка или впишите ID.", len(models)))

    def set_starter(self, name: str, on: bool) -> None:
        """Плитка на главной меняет тот же переключатель, что и здесь."""
        {
            "sound": self.listen_on_start, "web": self.web_on, "scholar": self.scholar_on,
            "prompter": self.prompter_start, "watch": self.auto_shot,
        }[name].setChecked(on)

    def reveal(self, section: str) -> None:
        card = self.sections.get(section)
        for number, (_, _, names) in enumerate(TABS):
            if section in names:
                self.open_tab(number)
        if section == "sound" and not self.config.stt_key() and not is_local(self.stt_url.text()):
            card.fold.open()  # ключ и адрес распознавания лежат там
        # Раскладка новой страницы готова только после показа.
        QTimer.singleShot(
            0, lambda: self.verticalScrollBar().setValue(card.y() - 12 if card else 0)
        )

    def showEvent(self, event):
        super().showEvent(event)
        height = self.head.sizeHint().height()  # точная высота известна, когда применён стиль
        self.setViewportMargins(0, height, 0, 0)
        self.head.setGeometry(0, 0, self.width(), height)
        self.sync()
        self.load_devices()
