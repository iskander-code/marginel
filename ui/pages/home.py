"""Главная: промпт, краткость, язык, материалы, состояние подключений и запуск сессии."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QPlainTextEdit, QVBoxLayout

from core.config import BREVITY, LANGUAGES, Config
from core.i18n import t
from core.knowledge import EXTENSIONS
from ui.widgets import Button, Card, Combo, FileRow, Page, Segments, StatusRow, label, pretty


class HomePage(Page):
    start_requested = pyqtSignal()
    end_requested = pyqtSignal()
    prompt_changed = pyqtSignal(str)
    brevity_selected = pyqtSignal(str)
    language_selected = pyqtSignal(str)
    files_changed = pyqtSignal(list)
    setup_requested = pyqtSignal(str)

    def __init__(self, config: Config):
        super().__init__(t("Новая сессия"))
        self.config = config
        self._active = False

        style = Card()
        self.prompt = QPlainTextEdit(config["system_prompt"])
        self.prompt.setPlaceholderText(
            t("Свои указания (необязательно). Например: я Python-разработчик, отвечай с примерами кода")
        )
        self.prompt.setAccessibleName(t("Свои указания"))
        self.prompt.setFixedHeight(92)
        self.prompt.setTabChangesFocus(True)
        self._typing = QTimer(self, singleShot=True, interval=500)
        self._typing.timeout.connect(self._emit_prompt)
        self.prompt.textChanged.connect(self._typing.start)
        self.brevity = Segments({value: t(title) for value, (title, _) in BREVITY.items()})
        self.brevity.selected.connect(self.brevity_selected)
        self.language = Combo()
        self.language.setAccessibleName(t("Язык"))
        self.language.activated.connect(
            lambda _i: self.language_selected.emit(self.language.currentData())
        )
        style.row(t("Системный промпт"), self.prompt)
        style.row(t("Ответ"), self.brevity)
        style.row(t("Язык"), self.language)
        self.body.addWidget(style)

        files = Card()
        top = QHBoxLayout()
        words = QVBoxLayout()
        words.setSpacing(4)
        words.addWidget(label(t("Материалы"), "h2"))
        words.addWidget(label(t("PDF, DOCX, TXT или MD, в том числе сканы. Подходящие фрагменты уйдут модели с вопросом."), "muted", True))
        top.addLayout(words, 1)
        add = Button(t("Добавить файлы"))
        add.clicked.connect(self._choose_files)
        top.addWidget(add)
        files.column.addLayout(top)
        self._files = QVBoxLayout()
        self._files.setSpacing(4)
        files.column.addLayout(self._files)
        self.body.addWidget(files)

        self.model = StatusRow(t("Модель"))
        self.sound = StatusRow(t("Звук"))
        self.model.clicked.connect(lambda: self.setup_requested.emit("model"))
        self.sound.clicked.connect(lambda: self.setup_requested.emit("sound"))
        states = QHBoxLayout()
        states.setSpacing(12)
        states.addWidget(self.model, 1)
        states.addWidget(self.sound, 1)
        self.body.addLayout(states)
        self.body.addStretch(1)

        self.start = Button(t("Начать сессию"), "primary", 46)
        self.start.clicked.connect(self.start_requested)
        self.finish = Button(t("Завершить"), "plain", 46)
        self.finish.clicked.connect(self.end_requested)
        self.hint = label("", "muted", True)
        hint_box = QVBoxLayout()
        hint_box.addWidget(self.hint)
        actions = QHBoxLayout()
        actions.setSpacing(12)
        actions.addLayout(hint_box, 1)
        actions.addWidget(self.finish)
        actions.addWidget(self.start)
        self.body.addLayout(actions)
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
        self.set_active(self._active)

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
        known = self.config["files"]
        if paths:
            self.files_changed.emit(known + [p for p in paths if p not in known])

    def _remove_file(self, path: str) -> None:
        self.files_changed.emit([p for p in self.config["files"] if p != path])

    def show_files(self, documents: list | None) -> None:
        """documents — прочитанные файлы; None, пока чтение идёт."""
        while self._files.count():
            self._files.takeAt(0).widget().setParent(None)
        ready = {d.path: d for d in documents or []}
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
        self.title.setText(t("Сессия идёт") if active else t("Новая сессия"))
        key = pretty(self.config["hotkeys"]["toggle"])
        self.hint.setText(
            t("{0} скрывает и показывает окно.", key)
            if active
            else t("Окно откроется поверх всех. {0} скроет его в любой момент.", key)
        )
