"""Лента разговора: вопросы справа, ответы модели во всю ширину, поле ввода."""
from __future__ import annotations

import base64
import math
from html import escape

from PyQt6.QtCore import QRect, QSize, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QFont, QImage, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QScrollArea, QTextBrowser, QToolButton,
    QVBoxLayout, QWidget,
)

from core import scholar_search as scholar
from core.i18n import t
from core.web_search import used
from ui import theme
from ui.markdown import MarkdownRenderer, code_blocks

COLUMN = 820          # шире строка читается хуже
BUBBLE_CHARS = 1000
SHARP = 12            # у стольких последних вопросов картинки чёткие, у старых — вчетверо легче
PICTURE = QSize(190, 120)
PADDING = 12


def open_link(url: QUrl) -> None:
    """Ссылки пишет модель, поэтому открываем только обычные веб-адреса."""
    if url.scheme() in ("http", "https"):
        QDesktopServices.openUrl(url)


def short_site(name: str) -> str:
    return name if len(name) <= 30 else f"{name[:29]}…"


def tool(slot, tip: str = "", text: str = "") -> QToolButton:
    button = QToolButton(toolTip=tip, text=text)
    button.setAccessibleName(tip or text)
    button.setIconSize(QSize(16, 16))
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    if text:
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    button.clicked.connect(lambda _checked=False: slot())
    return button


def thumbnails(content: list) -> list[QPixmap]:
    """Уменьшенные снимки экрана, которые ушли вместе с вопросом."""
    result = []
    for part in content:
        if part["type"] != "image_url":
            continue
        image = QImage.fromData(base64.b64decode(part["image_url"]["url"].partition(",")[2]))
        if image.isNull():
            continue
        small = image.scaled(
            PICTURE * 2, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        rounded = QPixmap(small.size())
        rounded.fill(Qt.GlobalColor.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        shape = QPainterPath()
        shape.addRoundedRect(0, 0, small.width(), small.height(), 14, 14)
        painter.setClipPath(shape)
        painter.drawImage(0, 0, small)
        painter.end()
        rounded.setDevicePixelRatio(2)
        result.append(rounded)
    return result


class AnswerView(QTextBrowser):
    """Текст ответа. Высота равна содержимому, прокручивается вся лента."""

    copy_requested = pyqtSignal(int)
    run_requested = pyqtSignal(int)
    fix_requested = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        # Иначе клик по относительной ссылке из ответа стирал бы сам ответ.
        self.setOpenLinks(False)
        self.anchorClicked.connect(self._clicked)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def _clicked(self, url: QUrl) -> None:
        ask = {
            "copy": self.copy_requested, "run": self.run_requested, "fix": self.fix_requested,
        }.get(url.scheme())
        if ask is not None and url.path().isdigit():
            ask.emit(int(url.path()))
        else:
            open_link(url)

    def wheelEvent(self, event):
        event.ignore()  # колесо нужно ленте, а с Ctrl — окну

    def fit(self, width: int) -> None:
        self.document().setTextWidth(width)
        self.setFixedSize(width, math.ceil(self.document().size().height()) + 2)


class TurnView(QWidget):
    """Один вопрос и ответ на него."""

    copy_requested = pyqtSignal(str, str)  # текст, что скопировано
    retry_requested = pyqtSignal()
    run_requested = pyqtSignal(object, int)  # вопрос и номер блока кода
    fix_requested = pyqtSignal(object, int)
    pin_requested = pyqtSignal(object)

    def __init__(self, turn, renderer: MarkdownRenderer):
        super().__init__()
        self.turn, self._renderer = turn, renderer
        self.busy = True
        self._last = True
        self._width = 0
        self._pin_colors = (theme.COLOR["text-muted"], theme.COLOR["accent"])
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 14)
        root.setSpacing(9)

        self._tag = QLabel(objectName="tag")
        self._tag.setAlignment(Qt.AlignmentFlag.AlignRight)
        root.addWidget(self._tag)
        self._holders: list[QLabel] = []
        pictures = thumbnails(turn.content)
        if pictures:
            row = QHBoxLayout()
            row.setSpacing(6)
            row.addStretch(1)
            for picture in pictures:
                holder = QLabel()
                holder.setPixmap(picture)
                self._holders.append(holder)
                row.addWidget(holder)
            root.addLayout(row)
        self._pictures = len(pictures)
        text = turn.shown.strip()
        if len(text) > BUBBLE_CHARS:
            # В речи важнее конец фразы, в набранном вопросе — начало.
            text = (
                "…" + text[-BUBBLE_CHARS:] if turn.kind == "Услышано"
                else text[:BUBBLE_CHARS] + "…"
            )
        self.question = QLabel(text, objectName="bubble", wordWrap=True)
        self.question.setTextFormat(Qt.TextFormat.PlainText)
        self.question.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        # Подпись «1 снимок» не нужна, когда видно сам снимок.
        self.question.setVisible(bool(text) and not (pictures and turn.kind == "Экран"))
        root.addWidget(self.question, 0, Qt.AlignmentFlag.AlignRight)

        self.view = AnswerView()
        self.view.copy_requested.connect(self._copy_block)
        self.view.run_requested.connect(lambda number: self.run_requested.emit(self.turn, number))
        self.view.fix_requested.connect(lambda number: self.fix_requested.emit(self.turn, number))
        root.addWidget(self.view)
        self.sources = QLabel(objectName="sources", wordWrap=True)
        self.sources.setTextFormat(Qt.TextFormat.RichText)
        self.sources.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.sources.linkActivated.connect(lambda link: open_link(QUrl(link)))
        self.sources.linkHovered.connect(self.sources.setToolTip)
        root.addWidget(self.sources)
        self._papers = QVBoxLayout()
        self._papers.setSpacing(6)
        root.addLayout(self._papers)
        self.papers: list[QLabel] = []  # карточки статей
        self._foot = QWidget()
        foot = QHBoxLayout(self._foot)
        foot.setContentsMargins(0, 0, 0, 0)
        foot.setSpacing(2)
        self._copy = tool(self._copy_answer, t("Скопировать ответ"))
        self._retry = tool(self.retry_requested.emit, t("Ответить ещё раз"))
        self._info = QLabel(objectName="info")
        foot.addWidget(self._copy)
        foot.addWidget(self._retry)
        self.pin = tool(lambda: self.pin_requested.emit(self.turn))
        self.pin.setCheckable(True)
        self.set_pinned(False)
        foot.addWidget(self.pin)
        foot.addWidget(self._info)
        foot.addStretch(1)
        root.addWidget(self._foot)
        root.addStretch(1)

    def style(self, font: QFont, css: str, masked: bool) -> None:
        document = self.view.document()
        document.setDefaultFont(font)
        document.setDocumentMargin(0)
        document.setIndentWidth(20)
        document.setDefaultStyleSheet(css)
        self.question.setFont(font)
        color = theme.COLOR["masked-text" if masked else "text-muted"]
        self._copy.setIcon(theme.icon("copy", color))
        self._retry.setIcon(theme.icon("retry", color))
        self._pin_colors = color, theme.COLOR["masked-text" if masked else "accent"]
        self.set_pinned(self.pin.isChecked())
        self.render()

    def set_pinned(self, pinned: bool) -> None:
        self.pin.setChecked(pinned)
        text = t("Открепить") if pinned else t("Закрепить вверху окна")
        self.pin.setToolTip(text)
        self.pin.setAccessibleName(text)
        self.pin.setIcon(theme.icon("pin", self._pin_colors[pinned], pinned))

    def render(self) -> None:
        turn, masked = self.turn, self._renderer.masked
        html = self._renderer.render(turn.answer, None if self.busy else turn.runs)
        if self.busy and not turn.answer:
            html = f'<p style="color: {theme.COLOR["text-muted"]};">{escape(turn.stage or t("Думаю…"))}</p>'
        if turn.error:
            color = theme.COLOR["masked-text" if masked else "danger"]
            message = escape(turn.error).replace("\n", "<br>")
            html += f'<p style="color: {color};">{message}</p>'
        self.view.setHtml(html)
        self.view.setVisible(bool(html))
        links = [] if self.busy or not turn.answer else used(turn.answer, turn.sources)
        color = theme.COLOR["masked-text" if masked else "accent"]
        parts = [
            f'[{number}]&nbsp;<a href="{escape(source.url)}" style="color: {color};">'
            f"{escape(short_site(source.site))}</a>" for number, source in links
        ]
        if turn.problem and not self.busy:
            parts.append(escape(turn.problem))
        self.sources.setText(" &nbsp;·&nbsp; ".join(parts))
        self.sources.setVisible(bool(parts))
        self._show_papers(color)
        self._tag.setText(t(turn.kind))
        self._tag.setVisible(turn.kind != "Вопрос")
        self._copy.setVisible(bool(turn.answer))
        self.pin.setVisible(bool(turn.answer))
        self._retry.setVisible(self._last)
        self._info.setText(turn.info())
        self._info.setToolTip("\n".join([turn.info(), *turn.fragments]))
        self._foot.setVisible(not self.busy)
        width, self._width = self._width, 0  # содержимое новое, прежняя мерка не годится
        if width:
            self.set_width(width)

    def _show_papers(self, color: str) -> None:
        """Карточки статей под готовым ответом."""
        turn = self.turn
        papers = [] if self.busy or not turn.answer else scholar.used(turn.answer, turn.papers)
        while len(self.papers) > len(papers):
            self.papers.pop().deleteLater()
        while len(self.papers) < len(papers):
            card = QLabel(objectName="paper", wordWrap=True)
            card.setTextFormat(Qt.TextFormat.RichText)
            card.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
            card.linkActivated.connect(self._on_paper_link)
            self._papers.addWidget(card)
            self.papers.append(card)
        for card, paper in zip(self.papers, papers):
            number = turn.papers.index(paper)

            def link(address: str, text: str) -> str:
                return (
                    f'<a href="{escape(address)}" style="color: {color}; text-decoration: none;">'
                    f"{escape(text).replace(' ', '&nbsp;')}</a>"
                )

            about = [escape(paper.label)]
            if paper.venue:
                about.append(escape(short_site(paper.venue)))
            about.append(t("цитирований: {0}", paper.citations).replace(" ", "&nbsp;"))
            actions = [link(paper.pdf, "PDF")] if paper.pdf else []
            if paper.doi:
                actions.append(link(f"https://doi.org/{paper.doi}", "DOI"))
            actions.append(link(paper.google, t("В Google Scholar")))
            actions.append("&nbsp;".join((
                t("Скопировать цитату") + ":", link(f"apa:{number}", "APA"), "/",
                link(f"bibtex:{number}", "BibTeX"),
            )))
            title = escape(paper.title)
            card.setText(
                f'<a href="{escape(paper.link)}" style="color: {color}; text-decoration: none;">'
                f"<b>{title}</b></a><br>{' · '.join(about)}<br>{' &nbsp;·&nbsp; '.join(actions)}"
            )
            card.show()

    def _on_paper_link(self, link: str) -> None:
        kind, _, number = link.partition(":")
        if kind in ("apa", "bibtex") and number.isdigit():
            paper = self.turn.papers[int(number)]
            text = scholar.apa(paper) if kind == "apa" else scholar.bibtex(paper)
            self.copy_requested.emit(text, t("Цитата скопирована"))
        else:
            open_link(QUrl(link))

    def lighten(self) -> None:
        """Картинка того же размера, но без запаса чёткости: за час их набираются сотни."""
        for holder in self._holders:
            picture = holder.pixmap()
            if picture.devicePixelRatio() > 1:
                small = picture.scaled(
                    picture.size() / 2, Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                small.setDevicePixelRatio(1)
                holder.setFixedSize(holder.size())
                holder.setPixmap(small)

    def set_last(self, last: bool) -> None:
        self._last = last
        self._retry.setVisible(last)
        if not last:
            self.setMinimumHeight(0)

    def set_width(self, width: int) -> None:
        if width == self._width:
            return  # в длинном разговоре меряем только то, что изменилось
        self._width = width
        self.setFixedWidth(width)
        self.view.fit(width)
        # Рядом три кнопки, и в узком окне подпись целиком не помещается.
        self._info.ensurePolished()
        buttons = sum(b.sizeHint().width() + 2 for b in (self._copy, self._retry, self.pin))
        self._info.setText(self._info.fontMetrics().elidedText(
            self.turn.info(), Qt.TextElideMode.ElideRight, width - buttons - 12,
        ))
        self.sources.ensurePolished()
        self.sources.setFixedSize(width, self.sources.heightForWidth(width))
        for card in self.papers:
            card.ensurePolished()
            card.setFixedSize(width, card.heightForWidth(width))
        most = int(width * 0.85)
        frame = 28  # поля пузыря из таблицы стилей
        self.question.ensurePolished()
        wanted = self.question.fontMetrics().boundingRect(
            QRect(0, 0, most - frame, 100_000),
            Qt.TextFlag.TextWordWrap | Qt.TextFlag.TextWrapAnywhere, self.question.text(),
        ).width() + frame + 4
        wide = min(most, wanted)
        self.question.setFixedSize(wide, self.question.heightForWidth(wide))
        self.layout().invalidate()  # иначе лента посчитает прокрутку по старой высоте
        self.layout().activate()

    def natural_height(self) -> int:
        self.layout().activate()
        return self.layout().sizeHint().height()

    def _copy_block(self, number: int) -> None:
        blocks = code_blocks(self.turn.answer)
        if number < len(blocks):
            self.copy_requested.emit(blocks[number], t("Код{0} скопирован", ""))

    def _copy_answer(self) -> None:
        self.copy_requested.emit(self.turn.answer, t("Ответ скопирован"))


class Chat(QScrollArea):
    """Вся переписка. Новый вопрос встаёт у верхнего края, ответ растёт под ним."""

    copy_requested = pyqtSignal(str, str)
    retry_requested = pyqtSignal()
    run_requested = pyqtSignal(object, int)
    fix_requested = pyqtSignal(object, int)
    pin_requested = pyqtSignal(object)
    turn_reached = pyqtSignal(int)  # пользователь сам долистал до этого ответа

    def __init__(self, welcome: QWidget):
        super().__init__()
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMinimumHeight(1)
        self.renderer = MarkdownRenderer()
        self.renderer.copy_links = True
        self.turns: list[TurnView] = []
        self._look: tuple = ()
        self._moving = False
        body = QWidget(objectName="chatBody")
        self._column = QVBoxLayout(body)
        self._column.setContentsMargins(PADDING, 6, PADDING, 0)
        self._column.setSpacing(4)
        self._column.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.welcome = welcome
        self._column.addWidget(welcome)
        self.note = QLabel(objectName="chatNote", wordWrap=True)
        self.note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.hide()
        self._column.addWidget(self.note)
        self.setWidget(body)
        self.down = tool(self.to_end, t("В конец"))
        self.down.setParent(self)
        self.down.setObjectName("down")
        self.down.setFixedSize(32, 32)
        self.down.hide()
        bar = self.verticalScrollBar()
        bar.valueChanged.connect(self._on_scrolled)
        bar.rangeChanged.connect(lambda *_: self._show_down())

    # --- содержимое --------------------------------------------------------

    def set_look(self, font: QFont, css: str, masked: bool) -> None:
        self._look = (font, css, masked)
        self.down.setIcon(theme.icon("down", theme.COLOR["text"]))
        for view in self.turns:
            view.style(*self._look)
        self.relayout()

    def add(self, turn) -> None:
        if self.turns:
            self.turns[-1].set_last(False)
        if len(self.turns) >= SHARP:
            self.turns[-SHARP].lighten()
        view = TurnView(turn, self.renderer)
        view.copy_requested.connect(self.copy_requested)
        view.retry_requested.connect(self.retry_requested)
        view.run_requested.connect(self.run_requested)
        view.fix_requested.connect(self.fix_requested)
        view.pin_requested.connect(self.pin_requested)
        self.turns.append(view)
        self._column.insertWidget(self._column.count() - 1, view, 0, Qt.AlignmentFlag.AlignHCenter)
        view.show()  # скрытое раскладка не считает, и прокрутка промахнулась бы
        self.show_note("")
        view.style(*self._look)
        self.relayout()

    def refresh(self, turn) -> bool:
        """Перерисовывает один ответ. Место чтения не меняется. False — его уже нет."""
        for view in self.turns:
            if view.turn is turn:
                view.render()
                self.relayout()
                return True
        return False

    def remove_last(self) -> None:
        self._drop(self.turns.pop())
        if self.turns:
            self.turns[-1].set_last(True)
        self.relayout()

    def reset(self) -> None:
        for view in self.turns:
            self._drop(view)
        self.turns.clear()
        self.show_note("")
        self.relayout()

    def _drop(self, view: TurnView) -> None:
        self._column.removeWidget(view)
        view.hide()
        view.deleteLater()

    def show_note(self, text: str) -> None:
        """Сообщение, которое не относится к ответу: например, не добавлен ключ."""
        self.note.setText(text)
        self.note.setVisible(bool(text))
        self.relayout()

    # --- раскладка и прокрутка -----------------------------------------------

    def natural_height(self, index: int) -> int:
        """Сколько места нужно этому ответу целиком."""
        height = self._column.contentsMargins().top()
        if self.turns:
            height += self.turns[index].natural_height()
        if self.note.text():
            height += self.note.height() + 8
        return height if self.turns or self.note.text() else 0

    def relayout(self) -> None:
        room = self.viewport().size()
        width = max(120, min(COLUMN, room.width() - 2 * PADDING))
        self._moving = True
        try:
            for view in self.turns:
                view.set_width(width)
            self.note.setFixedSize(width, self.note.heightForWidth(width))
            self.welcome.setFixedWidth(width)
            self.welcome.setVisible(not self.turns and room.height() > 260)
            self._column.setAlignment(
                Qt.AlignmentFlag.AlignHCenter
                | (Qt.AlignmentFlag.AlignTop if self.turns else Qt.AlignmentFlag.AlignVCenter)
            )
            if self.turns:  # чтобы последний вопрос мог встать у верхнего края
                self.turns[-1].setMinimumHeight(max(0, room.height()))
            self._column.invalidate()
            self._column.activate()
            wanted = self._column.sizeHint().height()
            self.widget().resize(room.width(), max(wanted, room.height()))
        finally:
            self._moving = False
        self.down.move((self.width() - self.down.width()) // 2, self.height() - 42)
        self._show_down()

    def go_to(self, index: int) -> None:
        self._move(self.turns[index].y() - 6)

    def to_end(self) -> None:
        self._move(self.verticalScrollBar().maximum())
        if self.turns:
            self.turn_reached.emit(len(self.turns) - 1)

    def page(self, direction: int) -> None:
        bar = self.verticalScrollBar()
        bar.setValue(bar.value() + direction * max(40, int(self.viewport().height() * 0.7)))

    def _move(self, value: int) -> None:
        self._moving = True
        self.verticalScrollBar().setValue(value)
        self._moving = False
        self._show_down()

    def _on_scrolled(self, value: int) -> None:
        self._show_down()
        if self._moving or not self.turns:
            return
        edge = value + 60  # чей вопрос у верхнего края, тот и читают
        reached = [i for i, view in enumerate(self.turns) if view.y() <= edge]
        self.turn_reached.emit(reached[-1] if reached else 0)

    def _show_down(self) -> None:
        bar = self.verticalScrollBar()
        self.down.setVisible(bool(self.turns) and bar.value() < bar.maximum() - 30)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.relayout()

    def showEvent(self, event):
        super().showEvent(event)
        self.relayout()

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            event.ignore()  # прозрачность меняет окно
        else:
            super().wheelEvent(event)


class QuestionField(QPlainTextEdit):
    """Поле вопроса: Enter отправляет, Shift+Enter переносит строку, высота растёт с текстом."""

    submitted = pyqtSignal()
    height_changed = pyqtSignal()
    LINES = 7

    def __init__(self, placeholder: str):
        super().__init__(placeholderText=placeholder)
        self.setAccessibleName(placeholder)
        self.setTabChangesFocus(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.document().setDocumentMargin(2)
        self.document().documentLayout().documentSizeChanged.connect(lambda _size: self.fit())
        self.fit()

    def fit(self) -> None:
        lines = max(1, min(self.LINES, int(self.document().size().height())))
        self.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded if lines == self.LINES
            else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        height = lines * self.fontMetrics().lineSpacing() + 8
        if height != self.height():
            self.setFixedHeight(height)
            self.height_changed.emit()

    def keyPressEvent(self, event):
        enter = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        if enter and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.submitted.emit()
        elif event.key() == Qt.Key.Key_Escape:
            event.ignore()
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            event.ignore()
        else:
            super().wheelEvent(event)


class Welcome(QWidget):
    """Пустой разговор: с чего начать."""

    def __init__(self, actions: list[tuple[str, str, object]]):
        super().__init__()
        root = QVBoxLayout(self)
        root.setSpacing(10)
        title = QLabel(t("Чем помочь?"), objectName="welcome")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(title)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        self._icons = []
        for icon, text, slot in actions:
            button = tool(slot, "", text)
            button.setObjectName("chip")
            self._icons.append((button, icon))
            row.addWidget(button)
        row.addStretch(1)
        root.addLayout(row)

    def paint_icons(self, color: str) -> None:
        for button, icon in self._icons:
            button.setIcon(theme.icon(icon, color))


