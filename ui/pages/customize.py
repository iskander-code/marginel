"""Настройка. Изменения применяются и сохраняются сразу, без отдельной кнопки."""
from __future__ import annotations

import threading

from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QGuiApplication
from PyQt6.QtWidgets import (
    QAbstractSpinBox, QDoubleSpinBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QSizePolicy, QSlider, QSpinBox, QWidget,
)

from core.audio_listener import local_whisper_available, loopback_devices
from core.config import APP_NAME, MAX_FALLBACKS, PRESETS, THINKING, Config, is_local
from core.hotkeys import parse_hotkey
from core.llm_client import describe_error, fetch_models
from ui.overlay import MAX_OPACITY, MIN_OPACITY
from ui.widgets import Button, Card, CheckBox, Combo, HotkeyField, Page, label

HOTKEY_TITLES = {
    "toggle": "Показать или скрыть",
    "screenshot": "Вопрос по экрану",
    "add_screenshot": "Добавить снимок",
    "ask_clipboard": "Разобрать буфер",
    "focus_input": "Напечатать вопрос",
    "listen": "Слушать звук",
    "click_through": "Клики сквозь окно",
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


KEY_PAGES = {  # где получить ключ
    "Google Gemini": "https://aistudio.google.com/apikey",
    "OpenRouter": "https://openrouter.ai/keys",
    "Groq": "https://console.groq.com/keys",
}


class Note(QLabel):
    """Пояснение под полем. Пока сказать нечего, строка не занимает места."""

    def setText(self, text: str) -> None:
        super().setText(text)
        form = self.parentWidget().form if isinstance(self.parentWidget(), Card) else None
        if form is not None:
            form.setRowVisible(self, bool(text))


class CustomizePage(Page):
    changed = pyqtSignal()          # настройки уже в config, можно применять
    opacity_changed = pyqtSignal(int)
    recording = pyqtSignal(bool)    # на время записи глобальные клавиши отключаются
    _models_loaded = pyqtSignal(object, list, str)
    _devices_loaded = pyqtSignal(list)

    def __init__(self, config: Config):
        super().__init__("Настройка", "Изменения сохраняются сразу.")
        self.config = config
        self._loading = True
        self._timer = QTimer(self, singleShot=True, interval=500)
        self._timer.timeout.connect(self.changed)
        self._models_loaded.connect(self._on_models)
        self._devices_loaded.connect(self._on_devices)
        self.sections = {
            "model": self._model_card(),
            "spares": self._spare_card(),
            "window": self._window_card(),
            "sound": self._sound_card(),
            "session": self._session_card(),
            "hotkeys": self._hotkeys_card(),
        }
        for card in self.sections.values():
            self.body.addWidget(card)
        self.body.addStretch(1)
        for note in (self.model_note, self.spare_note, self.stt_note, self.hotkey_note):
            note.setText("")
        self._show_provider()
        self._sync_spares()
        self._sync_sound()
        self._loading = False

    # --- карточки ----------------------------------------------------------

    def _model_card(self) -> Card:
        card = Card("Модель", "Подходит любой сервис с OpenAI-совместимым API.")
        self.provider = Combo()
        self.provider.addItems(self.config["providers"])
        self.provider.setCurrentText(self.config["provider"])
        self.provider.currentTextChanged.connect(self._switch_provider)
        self.base_url = self._line()
        self.api_key = self._line(secret=True)
        self.model = Combo(editable=True)
        self.model.editTextChanged.connect(self._touch)
        self.load_models = Button("Загрузить модели")
        self.model_note = self._note()
        self.load_models.clicked.connect(
            lambda: self._fetch(
                self.model, self.load_models, self.model_note,
                self.base_url.text(), self.api_key.text(),
            )
        )
        card.row("Провайдер", self.provider)
        card.row("Base URL", self.base_url)
        card.row("API Key", self.api_key)
        card.row("Model ID", self._beside(self.model, self.load_models))
        card.row("", self.model_note)
        self.thinking = Combo()
        for value, (title, _) in THINKING.items():
            self.thinking.addItem(title, value)
        self.thinking.setCurrentIndex(self.thinking.findData(self.config["thinking"]))
        self.thinking.currentIndexChanged.connect(self._touch)
        card.row("Размышление", self.thinking)
        return card

    def _spare_card(self) -> Card:
        card = Card(
            "Резервные модели",
            "Если основная модель упёрлась в лимит или молчит, вопрос уйдёт резервной. "
            "Надёжнее взять её у другого провайдера: тогда сбой одного сервиса не страшен.",
        )
        self.spares: list[tuple[Combo, Combo]] = []
        self.spare_keys: list[QLineEdit] = []
        saved = self.config["fallbacks"]
        for number in range(MAX_FALLBACKS):
            provider = Combo()
            provider.addItem("Не использовать", "")
            for name in self.config["providers"]:
                provider.addItem(name, name)
            model = Combo(editable=True)
            model.lineEdit().setPlaceholderText("Model ID")
            if number < len(saved):
                provider.setCurrentIndex(provider.findData(saved[number]["provider"]))
                model.setEditText(saved[number]["model"])
            load = Button("Загрузить модели")
            provider.currentIndexChanged.connect(self._sync_spares)
            model.editTextChanged.connect(self._touch)
            load.clicked.connect(lambda _c, m=model, p=provider, b=load: self._fetch_spare(p, m, b))
            self.spares.append((provider, model))
            key = QLineEdit(placeholderText="API Key")
            key.setEchoMode(QLineEdit.EchoMode.Password)
            key.textEdited.connect(lambda text, p=provider: self._set_spare_key(p, text))
            page = Button("Получить ключ")
            page.clicked.connect(lambda _c, p=provider: self._open_key_page(p))
            key.setProperty("button", page)
            self.spare_keys.append(key)
            card.row(f"Резерв {number + 1}", provider)
            row = QWidget()
            row.setLayout(self._beside(key, page))
            row.layout().setContentsMargins(0, 0, 0, 0)
            key.setProperty("row", row)
            card.row("", row)
            card.row("", self._beside(model, load))
            provider.setProperty("button", load)
        self.spare_note = self._note()
        self.first_timeout = self._spin(
            QSpinBox(minimum=3, maximum=300, suffix=" с"), int(self.config["first_answer_timeout"])
        )
        card.row("", self.spare_note)
        card.row("Ждать ответа", self.first_timeout)
        return card

    def _sync_spares(self, *_args) -> None:
        for provider, model in self.spares:
            used = bool(provider.currentData())
            model.setEnabled(used)
            provider.property("button").setEnabled(used)
        self._show_spare_keys()
        self._touch()

    def _show_spare_keys(self) -> None:
        """Поле ключа нужно, только если резерв у другого провайдера и не на этом компьютере."""
        for (provider, _), key in zip(self.spares, self.spare_keys):
            name = provider.currentData()
            item = self.config["providers"].get(name)
            needed = bool(item) and name != self.config["provider"] and not is_local(item["base_url"])
            self.sections["spares"].form.setRowVisible(key.property("row"), needed)
            key.property("button").setVisible(name in KEY_PAGES)
            if needed and key.text() != item["api_key"]:
                key.setText(item["api_key"])

    def _set_spare_key(self, provider: Combo, text: str) -> None:
        self.config["providers"][provider.currentData()]["api_key"] = text.strip()
        self._show_spare_keys()
        self._touch()

    def _open_key_page(self, provider: Combo) -> None:
        QDesktopServices.openUrl(QUrl(KEY_PAGES[provider.currentData()]))

    def _fetch_spare(self, provider: Combo, model: Combo, button: Button) -> None:
        self._touch()
        item = self.config["providers"][provider.currentData()]
        self._fetch(model, button, self.spare_note, item["base_url"], item["api_key"])

    def _session_card(self) -> Card:
        card = Card("Сессия")
        self.save_history = self._check(
            "Сохранять историю на этом компьютере", self.config["save_history"]
        )
        self.auto_export = self._check(
            "После сессии сохранять запись в файл .md", self.config["auto_export"]
        )
        self.auto_summary = self._check(
            "Добавлять итог (ещё один запрос к модели)", self.config["auto_summary"]
        )
        self.export_dir = self._line(self.config["export_dir"])
        self.export_dir.setPlaceholderText(str(self.config.export_dir()))
        choose = Button("Выбрать")
        choose.clicked.connect(self._choose_folder)
        self.clipboard = self._check(
            "Замечать скопированный текст во время сессии", self.config["clipboard_watch"]
        )
        self.monitor = Combo()
        self.monitor.addItem("Тот, на котором курсор", "")
        for number, screen in enumerate(QGuiApplication.screens(), start=1):
            size = screen.size() * screen.devicePixelRatio()
            self.monitor.addItem(f"Монитор {number} ({size.width()}×{size.height()})", screen.name())
        saved = self.config["screen"]["monitor"]
        if self.monitor.findData(saved) < 0:
            self.monitor.addItem("Прежний монитор (не подключён)", saved)
        self.monitor.setCurrentIndex(self.monitor.findData(saved))
        self.monitor.currentIndexChanged.connect(self._touch)
        self.detail = Combo()
        for text, side in (("Экономно", 1280), ("Обычно", 1920), ("Мелкий текст", 2880)):
            self.detail.addItem(f"{text}, до {side} точек", side)
        side = self.config["screen"]["max_side"]
        if self.detail.findData(side) < 0:
            self.detail.addItem(f"Своё, до {side} точек", side)
        self.detail.setCurrentIndex(self.detail.findData(side))
        self.detail.currentIndexChanged.connect(self._touch)
        for box in (self.save_history, self.auto_export, self.auto_summary):
            card.row("", box)
        card.row("Папка для файлов", self._beside(self.export_dir, choose))
        card.row("Буфер обмена", self.clipboard)
        card.row("Снимать монитор", self.monitor)
        card.row("Чёткость снимка", self.detail)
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
            self, "Папка для файлов", str(self.config.export_dir().parent),
            options=QFileDialog.Option.DontUseNativeDialog | QFileDialog.Option.ShowDirsOnly,
        )
        if folder:
            self.export_dir.setText(folder)

    def _window_card(self) -> Card:
        ui = self.config["ui"]
        card = Card("Окно")
        self.opacity = QSlider(Qt.Orientation.Horizontal, maximum=MAX_OPACITY - MIN_OPACITY)
        self.opacity.setValue(MAX_OPACITY - ui["opacity"])
        self.opacity_value = label(f"{self.opacity.value()}%", "muted")
        self.opacity_value.setFixedWidth(40)
        self.opacity.valueChanged.connect(self._on_opacity)
        self.font_size = self._spin(QSpinBox(minimum=8, maximum=24), int(ui["font_size"]))
        self.masked = self._check("Маскировка: мелкий приглушённый текст без рамок", ui["masked"])
        self.hidden = self._check(
            f"Скрывать окна {APP_NAME} от записи экрана", ui["hide_from_capture"]
        )
        card.row("Прозрачность", self._beside(self.opacity, self.opacity_value))
        card.row("Размер шрифта", self.font_size)
        for box in (self.masked, self.hidden):
            card.row("", box)
        return card

    def _sound_card(self) -> Card:
        audio = self.config["audio"]
        card = Card(
            "Звук",
            "Автоответ приходит только на звук компьютера. Ваши фразы с микрофона дают "
            "контекст. С микрофоном используйте наушники, иначе он услышит и собеседника.",
        )
        self.source = Combo()
        for value, text in (
            ("system", "Звук компьютера"), ("both", "Компьютер и микрофон"), ("mic", "Микрофон"),
        ):
            self.source.addItem(text, value)
        self.source.setCurrentIndex(self.source.findData(audio["source"]))
        self.source.currentIndexChanged.connect(self._touch)
        self.device = Combo()
        self.device.addItem("Основное устройство Windows", "")
        if audio["device"]:
            self.device.addItem(self._device_title(audio["device"]), audio["device"])
            self.device.setCurrentIndex(1)
        self.device.currentIndexChanged.connect(self._touch)
        self.stt_mode = Combo()
        self.stt_mode.addItem("Облачное", "cloud")
        installed = local_whisper_available()
        self.stt_mode.addItem(
            "На этом компьютере" + ("" if installed else " (faster-whisper не установлен)"),
            "local",
        )
        self.stt_mode.setCurrentIndex(max(0, self.stt_mode.findData(audio["mode"])))
        self.stt_mode.currentIndexChanged.connect(self._sync_sound)
        self.stt_url = self._line(audio["stt_base_url"])
        self.stt_key = self._line(audio["stt_api_key"], secret=True)
        self.stt_key.setPlaceholderText("Пусто — ключ провайдера с тем же адресом")
        self.stt_model = Combo(editable=True)
        self.stt_model.setEditText(audio["stt_model"])
        self.stt_model.editTextChanged.connect(self._touch)
        self.load_stt = Button("Загрузить модели")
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
            "Начинать слушать вместе с сессией", audio["listen_on_start"]
        )
        self.auto_answer = self._check(
            "Отвечать автоматически после каждой фразы", audio["auto_answer"]
        )
        card.row("Источник", self.source)
        card.row("Устройство", self.device)
        card.row("Распознавание", self.stt_mode)
        card.row("Base URL", self.stt_url)
        card.row("API Key", self.stt_key)
        card.row("Модель речи", self._beside(self.stt_model, self.load_stt))
        card.row("", self.stt_note)
        card.row("Локальная модель", self.local_model)
        card.row("Порог громкости", self.threshold)
        card.row("Фраз в контексте", self.phrases)
        card.row("", self.listen_on_start)
        card.row("", self.auto_answer)
        return card

    def _hotkeys_card(self) -> Card:
        card = Card("Горячие клавиши", "Нажмите на сочетание, чтобы заменить его.")
        self.hotkeys: dict[str, HotkeyField] = {}
        for action, title in HOTKEY_TITLES.items():
            field = HotkeyField(self.config["hotkeys"][action])
            field.setAccessibleName(title)
            field.recording.connect(self.recording)
            field.picked.connect(lambda combo, name=action: self._set_hotkey(name, combo))
            self.hotkeys[action] = field
            card.row(title, field)
        self.hotkey_note = self._note()
        card.row("", self.hotkey_note)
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
        config["thinking"] = self.thinking.currentData()
        config["first_answer_timeout"] = self.first_timeout.value()
        config["save_history"] = self.save_history.isChecked()
        config["auto_export"] = self.auto_export.isChecked()
        config["auto_summary"] = self.auto_summary.isChecked()
        config["export_dir"] = self.export_dir.text().strip()
        config["clipboard_watch"] = self.clipboard.isChecked()
        config["screen"].update(
            monitor=self.monitor.currentData(), max_side=self.detail.currentData()
        )
        config["ui"].update(
            opacity=MAX_OPACITY - self.opacity.value(),
            font_size=self.font_size.value(),
            masked=self.masked.isChecked(),
            hide_from_capture=self.hidden.isChecked(),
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
        self.api_key.setPlaceholderText("Не нужен" if name == "Ollama" else "Вставьте ключ")
        self.model.clear()
        self.model.setEditText(item["model"])
        self.model_note.setText("")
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
        self._touch()

    def _set_hotkey(self, action: str, combo: str) -> None:
        for other, used in self.config["hotkeys"].items():
            if other != action and parse_hotkey(used) == parse_hotkey(combo):
                title = HOTKEY_TITLES.get(other, other)
                self.hotkey_note.setText(f"Это сочетание уже занято: «{title}».")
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
        self.device.addItem("Основное устройство Windows", "")
        for name in names:
            self.device.addItem(self._device_title(name), name)
        if current and current not in names:
            self.device.addItem(f"{self._device_title(current)} (не подключено)", current)
        self.device.setCurrentIndex(max(0, self.device.findData(current)))
        self._loading = was

    def _fetch_stt(self) -> None:
        self._touch()
        self._fetch(
            self.stt_model, self.load_stt, self.stt_note, self.stt_url.text(), self.config.stt_key()
        )

    def _fetch(self, combo: Combo, button: Button, note, url: str, key: str) -> None:
        button.setEnabled(False)
        note.setText("Загружаю список…")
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
        spare = any(combo is model for _, model in self.spares)
        if combo is self.stt_model:
            button.setEnabled(self.stt_mode.currentData() == "cloud")
            speech = [m for m in models if "whisper" in m.lower() or "transcri" in m.lower()]
            models = speech or models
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
        note.setText(f"Моделей: {len(models)}. Выберите из списка или впишите ID.")

    def reveal(self, section: str) -> None:
        card = self.sections.get(section)
        # Раскладка новой страницы готова только после показа.
        QTimer.singleShot(
            0, lambda: self.verticalScrollBar().setValue(card.y() - 12 if card else 0)
        )

    def showEvent(self, event):
        super().showEvent(event)
        self.sync()
        self.load_devices()
