"""Главная: запуск сессии, что включить на старте, ответы, материалы и состояние подключений."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog, QFrame, QGridLayout, QHBoxLayout, QPlainTextEdit, QSizePolicy, QVBoxLayout,
)

from core.config import BREVITY, LANGUAGES, Config
from core.i18n import plural, t
from core.knowledge import EXTENSIONS
from ui.widgets import (
    Button, Card, Combo, DropZone, FileRow, Page, Segments, StatusRow, Tile, label, pretty,
)


class HomePage(Page):
    start_requested = pyqtSignal()
    end_requested = pyqtSignal()
    prompt_changed = pyqtSignal(str)
    brevity_selected = pyqtSignal(str)
    language_selected = pyqtSignal(str)
    files_changed = pyqtSignal(list)
    setup_requested = pyqtSignal(str)
    starter_changed = pyqtSignal(str, bool)  # что включать вместе с сессией

    def __init__(self, config: Config):
        super().__init__(t("Новая сессия"))
        self.config = config
        self._active = False

        self.start = Button(t("Начать сессию"), "primary", 56)
        self.start.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.start.clicked.connect(self.start_requested)
        self.finish = Button(t("Завершить"), "plain", 56)
        self.finish.clicked.connect(self.end_requested)
        actions = QHBoxLayout()
        actions.setSpacing(12)
        actions.addWidget(self.start, 1)
        actions.addWidget(self.finish)

        self.tip = QFrame(objectName="tip")
        line = QHBoxLayout(self.tip)
        line.setContentsMargins(16, 10, 10, 10)
        line.setSpacing(12)
        self.tip_text = label("", "", True)
        self.tip_button = Button("")
        self.tip_button.clicked.connect(lambda: self.setup_requested.emit("model"))
        line.addWidget(self.tip_text, 1)
        line.addWidget(self.tip_button)
        self.tip.hide()
        self.hint = label("", "muted", True)
        self.body.addWidget(self.tip)
        self.body.addLayout(actions)
        self.body.addWidget(self.hint)

        self.body.addWidget(label(t("Включить на старте"), "h2"))
        tiles = QGridLayout()
        tiles.setSpacing(10)
        self.starters: dict[str, Tile] = {}
        for number, (name, icon, title, tip) in enumerate((
            ("sound", "sound", t("Звук"), t("Слышит разговор и отвечает на вопросы из него")),
            ("web", "globe", t("Поиск в сети"), t("Перед ответом ищет свежие данные в интернете")),
            ("scholar", "scholar", t("Статьи"), t("Перед ответом ищет научные статьи")),
            ("prompter", "prompter", t("Суфлёр"), t("Ответ едет полоской у камеры, как у телеведущих")),
            ("watch", "watch", t("Авто-снимок"), t("Сам снимает экран, когда на нём новый слайд или вопрос")),
        )):
            tile = Tile(icon, title)
            tile.setToolTip(tip)
            tile.toggled.connect(lambda on, n=name: self._switch(n, on))
            self.starters[name] = tile
            # Три плитки в первом ряду, две во втором, ряды одной ширины.
            row, wide = (0, 2) if number < 3 else (1, 3)
            tiles.addWidget(tile, row, (number - 3 * row) * wide, 1, wide)
        self.body.addLayout(tiles)

        style = Card(t("Как отвечать"))
        self.prompt = QPlainTextEdit(config["system_prompt"])
        self.prompt.setPlaceholderText(
            t("Свои указания (необязательно). Например: я Python-разработчик, отвечай с примерами кода")
        )
        self.prompt.setAccessibleName(t("Свои указания"))
        self.prompt.setFixedHeight(76)
        self.prompt.setTabChangesFocus(True)
        self._typing = QTimer(self, singleShot=True, interval=500)
        self._typing.timeout.connect(self._emit_prompt)
        self.prompt.textChanged.connect(self._typing.start)
        self.brevity = Segments({value: t(title) for value, (title, _) in BREVITY.items()})
        self.brevity.selected.connect(self.brevity_selected)
        self.language = Combo()
        self.language.setAccessibleName(t("Язык разговора"))
        self.language.activated.connect(
            lambda _i: self.language_selected.emit(self.language.currentData())
        )
        style.row(t("Инструкции"), self.prompt)
        style.row(t("Длина ответа"), self.brevity)
        style.row(t("Язык разговора"), self.language)
        self.body.addWidget(style)

        files = Card()
        top = QHBoxLayout()
        top.addWidget(label(t("Материалы"), "h2"))
        top.addStretch(1)
        self.count = label("", "count")
        top.addWidget(self.count)
        files.column.addLayout(top)
        self.drop = DropZone(
            t("Перетащите файлы сюда или нажмите, чтобы выбрать"),
            t("PDF, DOCX, TXT, MD. Ответы будут опираться на них"),
        )
        self.drop.clicked.connect(self._choose_files)
        self.drop.dropped.connect(self.add_files)
        files.column.addWidget(self.drop)
        self.refused = label("", "failed", True)
        self.refused.hide()
        files.column.addWidget(self.refused)
        self._files = QVBoxLayout()
        self._files.setSpacing(4)
        files.column.addLayout(self._files)
        self.body.addWidget(files)

        self.model = StatusRow(t("Модель"))
        self.sound = StatusRow(t("Распознавание речи"))
        self.model.clicked.connect(lambda: self.setup_requested.emit("model"))
        self.sound.clicked.connect(lambda: self.setup_requested.emit("sound"))
        states = QHBoxLayout()
        states.setSpacing(12)
        states.addWidget(self.model, 1)
        states.addWidget(self.sound, 1)
        self.body.addLayout(states)
        self.body.addStretch(1)
        self.refresh()

    def refresh(self) -> None:
        self.brevity.select(self.config["brevity"])
        code = self.config["audio"]["language"]
        self.language.clear()
        for value, name in LANGUAGES.items():
            self.language.addItem(t(name), value)
        if code not in LANGUAGES:  # код вписан в config.json вручную
            self.language.addItem(code, code)
        self.language.setCurrentIndex(self.language.findData(code))
        for name, on in (
            ("sound", self.config["audio"]["listen_on_start"]), ("web", self.config["web"]["enabled"]),
            ("scholar", self.config["scholar"]["enabled"]),
            ("prompter", self.config["ui"]["prompter_on_start"]), ("watch", self.config["screen"]["auto"]),
        ):
            tile = self.starters[name]
            tile.blockSignals(True)
            tile.setChecked(on)
            tile.blockSignals(False)
            tile.set_note(t("Включится") if on else t("Выключено"))
        self.set_active(self._active)

    def _switch(self, name: str, on: bool) -> None:
        self.starters[name].set_note(t("Включится") if on else t("Выключено"))
        self.starter_changed.emit(name, on)

    def show_step(self, text: str, button: str = "") -> None:
        """Чего не хватает до первого ответа. Пусто — всё готово."""
        self.tip_text.setText(text)
        self.tip_button.setText(button)
        self.tip.setVisible(bool(text))

    def _emit_prompt(self) -> None:
        self.prompt_changed.emit(self.prompt.toPlainText().strip())

    def flush(self) -> None:
        """Сохраняет промпт, не дожидаясь паузы в наборе."""
        if self._typing.isActive():
            self._typing.stop()
            self._emit_prompt()

    def _choose_files(self) -> None:
        # Диалог рисует Qt, а не Windows: системный попал бы в запись экрана.
        masks = " ".join(f"*{e}" for e in EXTENSIONS)
        paths, _ = QFileDialog.getOpenFileNames(
            self, t("Материалы"), str(Path.home()), t("Документы ({0})", masks),
            options=QFileDialog.Option.DontUseNativeDialog,
        )
        self.add_files(paths)

    def add_files(self, paths: list) -> None:
        """Добавляет подходящие файлы, об остальных говорит."""
        fit = [p for p in paths if Path(p).suffix.lower() in EXTENSIONS and Path(p).is_file()]
        refused = [Path(p).name for p in paths if p not in fit]
        self.refused.setText(t("Не подходит: {0}. Нужны PDF, DOCX, TXT или MD.", ", ".join(refused)))
        self.refused.setVisible(bool(refused))
        known = {str(Path(p)) for p in self.config["files"]}
        new = [p for p in dict.fromkeys(str(Path(p)) for p in fit) if p not in known]
        if new:
            self.files_changed.emit(self.config["files"] + new)

    def _remove_file(self, path: str) -> None:
        self.files_changed.emit([p for p in self.config["files"] if p != path])

    def show_files(self, documents: list | None) -> None:
        """documents — прочитанные файлы; None, пока чтение идёт."""
        while self._files.count():
            self._files.takeAt(0).widget().setParent(None)
        ready = {d.path: d for d in documents or []}
        total = len(self.config["files"])
        self.count.setText(
            t("Прикреплено: {0}", plural(total, "файл", "файла", "файлов")) if total else t("Файлов пока нет")
        )
        for path in self.config["files"]:
            document = ready.get(path)
            if document is None:
                detail, failed = t("читаю…"), False
            elif document.error:
                detail, failed = document.error, True
            else:
                detail, failed = t("{0:.1f} тыс. знаков", len(document.text) / 1000), False
                if document.note:
                    detail += f" · {document.note}"
            row = FileRow(path, Path(path).name, detail, failed)
            row.removed.connect(self._remove_file)
            self._files.addWidget(row)

    def set_active(self, active: bool) -> None:
        self._active = active
        self.start.setText(t("Вернуться к сессии") if active else t("Начать сессию"))
        self.finish.setVisible(active)
        for tile in self.starters.values():
            tile.setEnabled(not active)  # в идущей сессии это меняют кнопки самого окна
        self.title.setText(t("Сессия идёт") if active else t("Новая сессия"))
        key = pretty(self.config["hotkeys"]["toggle"])
        self.hint.setText(
            t("{0} скрывает и показывает окно.", key)
            if active
            else t("Окно откроется поверх всех. {0} скроет его в любой момент.", key)
        )
