"""История: прошлые сессии, поиск, экспорт и удаление."""
from __future__ import annotations

import threading
from html import escape
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QStackedWidget,
    QTextBrowser, QVBoxLayout, QWidget,
)

from core.history import HistoryStore, search_text, title, to_markdown, when, whole
from core.i18n import t
from ui import theme
from ui.markdown import MarkdownRenderer
from ui.chat import open_link
from ui.widgets import Button, Card, ConfirmButton, label


class HistoryPage(QWidget):
    message = pyqtSignal(str)
    cards_requested = pyqtSignal(dict)
    _loaded = pyqtSignal(int, list)

    def __init__(self, store: HistoryStore):
        super().__init__(objectName="pageBody")
        self.store = store
        self._sessions: list[dict] = []
        self._all: list[tuple[dict, str]] = []  # сессия и её текст для поиска
        self._reading = 0
        self._loaded.connect(self._on_loaded)
        self._typing = QTimer(self, singleShot=True, interval=180)
        self._typing.timeout.connect(self._fill)
        self._current: dict | None = None
        self._renderer = MarkdownRenderer()
        self._renderer.code_size = 9
        self._renderer.code_background = theme.COLOR["bg"]

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 6, 32, 28)
        root.setSpacing(14)
        top = QHBoxLayout()
        top.addWidget(label(t("История"), "h1"), 1)
        self.search = QLineEdit(placeholderText=t("Найти в вопросах и ответах"))
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(260)
        self.search.textChanged.connect(self._typing.start)
        top.addWidget(self.search)
        root.addLayout(top)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        self.empty = label("", "muted", True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(self.empty)

        content = QWidget(objectName="pageBody")
        columns = QHBoxLayout(content)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(14)
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(236)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.currentRowChanged.connect(self._show)
        left.addWidget(self.list, 1)
        self.wipe = ConfirmButton(t("Удалить всю историю"), t("Удалить без возврата?"))
        self.wipe.confirmed.connect(self._clear)
        left.addWidget(self.wipe)
        columns.addLayout(left)

        card = Card()
        self.view = QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.anchorClicked.connect(open_link)
        font = QFont()
        font.setFamilies(theme.SANS)
        font.setPointSize(10)
        self.view.setFont(font)
        self.view.setStyleSheet("font-size: 10pt;")
        self.view.document().setIndentWidth(20)
        self.view.document().setDefaultStyleSheet(theme.answer_css(10, False))
        card.column.addWidget(self.view, 1)
        actions = QHBoxLayout()
        self.export = Button(t("Экспорт в Markdown"))
        self.export.clicked.connect(self._export)
        self.remove = ConfirmButton(t("Удалить"), t("Точно удалить?"))
        self.remove.confirmed.connect(self._delete)
        self.cards = Button(t("Экспорт в Anki (.csv)"))
        self.cards.setToolTip(t("Модель сделает из сессии карточки «вопрос — ответ», это один запрос"))
        self.cards.clicked.connect(lambda: self._current and self.cards_requested.emit(self._current))
        actions.addWidget(self.export)
        actions.addStretch(1)
        actions.addWidget(self.remove)
        card.column.addLayout(actions)
        below = QHBoxLayout()  # в узком окне три кнопки в один ряд не помещаются
        below.addWidget(self.cards)
        below.addStretch(1)
        card.column.addLayout(below)
        columns.addWidget(card, 1)
        self.stack.addWidget(content)

    def showEvent(self, event):
        super().showEvent(event)
        self.reload()

    def reload(self) -> None:
        """Читает файлы в фоне: длинная история не должна подвешивать окно."""
        self._reading += 1
        number = self._reading
        if not self._all:
            self.empty.setText(t("Загружаю…"))
            self.stack.setCurrentIndex(0)

        def work():
            rows = [(session, search_text(session)) for session in self.store.load_all()]
            try:
                self._loaded.emit(number, rows)
            except RuntimeError:
                pass  # приложение закрывается

        threading.Thread(target=work, daemon=True).start()

    def _on_loaded(self, number: int, rows: list) -> None:
        if number == self._reading:
            self._all = rows
            self._fill()

    def _fill(self) -> None:
        keep = self._current["id"] if self._current else ""
        words = self.search.text().lower().split()
        self._sessions = [s for s, text in self._all if all(w in text for w in words)]
        self.list.blockSignals(True)
        self.list.clear()
        for session in self._sessions:
            item = QListWidgetItem(f"{when(session)}\n{title(session)[:60]}")
            item.setSizeHint(QSize(200, 62))
            self.list.addItem(item)
        self.list.blockSignals(False)
        if not self._sessions:
            self._current = None
            self.empty.setText(
                t("Ничего не найдено. Попробуйте другие слова.")
                if self._all
                else t("Здесь появятся ответы ваших сессий.")
            )
            self.stack.setCurrentIndex(0)
            return
        self.stack.setCurrentIndex(1)
        ids = [s["id"] for s in self._sessions]
        row = ids.index(keep) if keep in ids else 0
        self.list.setCurrentRow(row)
        self._show(row)

    def _show(self, row: int) -> None:
        if not 0 <= row < len(self._sessions):
            return
        session = self._sessions[row]
        same = self._current is not None and self._current["id"] == session["id"]
        self._current = session
        position = self.view.verticalScrollBar().value() if same else 0
        self.view.setHtml(self._html(session))
        self.view.verticalScrollBar().setValue(position)
        self.remove.reset()

    def _html(self, session: dict) -> str:
        """Каждый ответ: время и вид приглушённо, вопрос выделен, ниже сам ответ."""
        muted = theme.COLOR["text-muted"]
        parts = [f'<p style="color: {muted};">{escape(session["model"])}</p>']
        if session["summary"]:
            parts.append(f"<p><strong>{t('Итог')}</strong></p>{self._renderer.render(session['summary'])}")
        for item in session["items"]:
            meta = f"{item['time'][11:16]} · {t(item['kind'])}"
            if item["model"] and item["model"] != session["model"]:
                meta += f" · {item['model']}"
            question = escape(item["question"]).replace("\n", "<br>")
            parts.append(
                f'<p style="color: {theme.COLOR["accent"]}; margin-top: 10px; '
                f'margin-bottom: 2px;">{escape(meta)}</p>'
                f"<p><strong>{question}</strong></p>{self._renderer.render(item['answer'])}"
            )
        if session["transcript"]:
            parts.append(f'<p style="margin-top: 10px;"><strong>{t("Расшифровка")}</strong></p>')
            parts += [
                f'<p><span style="color: {muted};">{row["time"][11:16]} {escape(t(row["speaker"]))}:'
                f'</span> {escape(row["text"])}</p>'
                for row in session["transcript"]
            ]
        return "".join(parts)

    def _export(self) -> None:
        if not self._current:
            return
        # Диалог рисует Qt, а не Windows: системный попал бы в запись экрана.
        path, _ = QFileDialog.getSaveFileName(
            self, t("Экспорт сессии"), str(Path.home() / f"session-{self._current['id']}.md"),
            "Markdown (*.md)", options=QFileDialog.Option.DontUseNativeDialog,
        )
        if path:
            self.export_to(path if path.lower().endswith(".md") else path + ".md")

    def export_to(self, path: str) -> None:
        try:
            Path(path).write_text(whole(to_markdown(self._current)), encoding="utf-8")
            self.message.emit(t("Сохранено: {0}", path))
        except OSError as exc:
            self.message.emit(t("Не удалось сохранить файл: {0}", exc))

    def _delete(self) -> None:
        if self._current:
            self._remove(lambda: self.store.delete(self._current["id"]))

    def _clear(self) -> None:
        self._remove(self.store.clear)

    def _remove(self, action) -> None:
        try:
            action()
        except OSError as exc:
            self.message.emit(t("Не удалось удалить: {0}", exc))
        self._current = None
        self.reload()
