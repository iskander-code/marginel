"""Закреплённые ответы: до двух плашек над лентой, которые остаются на виду."""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.i18n import t
from ui import theme
from ui.chat import AnswerView, tool
from ui.markdown import MarkdownRenderer

MOST = 2
ROOM, SMALL_ROOM = 170, 84  # высота текста плашки в большом и малом окне


class PinBody(AnswerView):
    """Текст плашки: у длинного своя прокрутка."""

    def __init__(self):
        super().__init__()
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.room = ROOM

    def fit_height(self) -> None:
        self.document().setTextWidth(max(50, self.viewport().width()))
        height = min(self.room, int(self.document().size().height()) + 3)
        if height != self.height():
            self.setFixedHeight(height)
            self.updateGeometry()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_height()

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            event.ignore()  # прозрачность меняет окно
        else:
            super(AnswerView, self).wheelEvent(event)
            event.accept()  # иначе у края плашки поехала бы лента под ней


class PinCard(QFrame):
    closed = pyqtSignal(object)
    resized = pyqtSignal()

    def __init__(self, turn, renderer: MarkdownRenderer):
        super().__init__(objectName="pinCard")
        self.turn, self._renderer = turn, renderer
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 3, 5, 4)
        root.setSpacing(2)
        row = QHBoxLayout()
        row.setSpacing(2)
        self.fold = tool(self.toggle)
        title = " ".join((turn.answer if turn.kind == "Экран" else turn.shown).split())
        self.title = QLabel(objectName="pinTitle")
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.title.setText(title[:200])
        self.title.setToolTip(title[:400])
        self.cross = tool(lambda: self.closed.emit(self.turn), t("Открепить"))
        row.addWidget(self.fold)
        row.addWidget(self.title, 1)
        row.addWidget(self.cross)
        root.addLayout(row)
        self.body = PinBody()
        root.addWidget(self.body)

    def style(self, font: QFont, css: str, color: str) -> None:
        document = self.body.document()
        document.setDefaultFont(font)
        document.setDocumentMargin(0)
        document.setIndentWidth(20)
        document.setDefaultStyleSheet(css)
        self.body.setHtml(self._renderer.render(self.turn.answer))
        self._color = color
        self.cross.setIcon(theme.icon("close", color))
        self._show_fold()
        self.body.fit_height()

    def _show_fold(self) -> None:
        folded = self.body.isHidden()
        self.fold.setIcon(theme.icon("right" if folded else "down", self._color))
        text = t("Развернуть") if folded else t("Свернуть")
        self.fold.setToolTip(text)
        self.fold.setAccessibleName(text)

    def toggle(self) -> None:
        self.body.setVisible(self.body.isHidden())
        self._show_fold()
        self.resized.emit()


class Pins(QWidget):
    """Хранит плашки. Третья заменяет самую старую."""

    changed = pyqtSignal()  # что-то закрепили, открепили или свернули

    def __init__(self):
        super().__init__()
        self._column = QVBoxLayout(self)
        self._column.setContentsMargins(8, 0, 8, 4)
        self._column.setSpacing(4)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.renderer = MarkdownRenderer()
        self.cards: list[PinCard] = []
        self._look: tuple = ()
        self._room = ROOM
        self.hide()

    def turns(self) -> list:
        return [card.turn for card in self.cards]

    def set_look(self, font: QFont, css: str, masked: bool, code_size: int) -> None:
        self.renderer.masked, self.renderer.code_size = masked, code_size
        self._look = font, css, theme.COLOR["masked-text" if masked else "text-muted"]
        for card in self.cards:
            card.style(*self._look)

    def set_big(self, big: bool) -> None:
        self._room = ROOM if big else SMALL_ROOM
        for card in self.cards:
            card.body.room = self._room
            card.body.fit_height()

    def toggle(self, turn) -> None:
        for card in self.cards:
            if card.turn is turn:
                self._drop(card)
                break
        else:
            if len(self.cards) == MOST:
                self._drop(self.cards[0])
            card = PinCard(turn, self.renderer)
            card.closed.connect(self.toggle)
            card.resized.connect(self.changed)
            card.body.room = self._room
            self.cards.append(card)
            self._column.addWidget(card)
            card.style(*self._look)
        self.changed.emit()

    def clear(self) -> None:
        for card in list(self.cards):
            self._drop(card)
        self.changed.emit()

    def _drop(self, card: PinCard) -> None:
        self.cards.remove(card)
        self._column.removeWidget(card)
        card.hide()
        card.deleteLater()
