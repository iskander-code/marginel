"""Оверлей: статус-бар, контекст, ответ, краткость и поле вопроса."""
from __future__ import annotations

import math
import time
from html import escape

from PyQt6.QtCore import QEvent, QPoint, QRect, QRectF, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QColor, QCursor, QDesktopServices, QFont, QGuiApplication, QLinearGradient, QPainter, QPen,
)
from PyQt6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy,
    QSlider, QTextBrowser, QToolButton, QVBoxLayout, QWidget,
)

from core import winapi
from core.config import APP_NAME, BREVITY
from core.i18n import t
from ui import theme
from ui.markdown import MarkdownRenderer, code_blocks

MIN_OPACITY, MAX_OPACITY = 15, 100
MIN_WIDTH, MIN_LIMIT = 300, 160
CONTEXT_CHARS = 200


class StatusBar(QFrame):
    """Верхняя полоска, за которую перетаскивается окно."""

    def __init__(self):
        super().__init__()
        self._offset: QPoint | None = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._offset = event.globalPosition().toPoint() - self.window().pos()

    def mouseMoveEvent(self, event):
        if self._offset is not None:
            self.window().move(event.globalPosition().toPoint() - self._offset)

    def mouseReleaseEvent(self, _event):
        self._offset = None


class ResizeGrip(QWidget):
    """Уголок: задаёт ширину окна и предел, до которого оно растёт с ответом."""

    dragged = pyqtSignal(QSize)

    def __init__(self):
        super().__init__()
        self.setFixedSize(12, 12)
        self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        self._start: tuple[QPoint, QSize] | None = None

    def mousePressEvent(self, event):
        self._start = (event.globalPosition().toPoint(), self.window().size())

    def mouseMoveEvent(self, event):
        if self._start:
            delta = event.globalPosition().toPoint() - self._start[0]
            self.dragged.emit(self._start[1] + QSize(delta.x(), delta.y()))

    def mouseReleaseEvent(self, _event):
        self._start = None

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(163, 168, 181, 110), 1.2))
        painter.drawLine(10, 3, 3, 10)
        painter.drawLine(10, 7, 7, 10)


class ElidedLabel(QLabel):
    """Однострочная подпись: длинный текст обрезается многоточием, а не растягивает окно."""

    def __init__(self):
        super().__init__()
        self._full = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def set_full_text(self, text: str) -> None:
        self._full = text
        self._elide()

    def full_text(self) -> str:
        return self._full

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elide()

    def _elide(self) -> None:
        width = max(0, self.contentsRect().width() - 10)
        self.setText(
            self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight, width)
        )


def open_link(url: QUrl) -> None:
    """Ссылки пишет модель, поэтому открываем только обычные веб-адреса."""
    if url.scheme() in ("http", "https"):
        QDesktopServices.openUrl(url)


class AnswerView(QTextBrowser):
    """Текст, который сообщает раскладке свою настоящую высоту."""

    def __init__(self):
        super().__init__()
        # Иначе клик по относительной ссылке из ответа стирал бы сам ответ.
        self.setOpenLinks(False)
        self.anchorClicked.connect(open_link)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumHeight(24)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.window().wheelEvent(event)  # иначе Qt менял бы размер шрифта
        else:
            super().wheelEvent(event)

    def sizeHint(self) -> QSize:
        return QSize(200, math.ceil(self.document().size().height()) + 2)


class Overlay(QWidget):
    asked = pyqtSignal(str)
    answer_heard_requested = pyqtSignal()
    clear_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    listen_requested = pyqtSignal()
    click_through_requested = pyqtSignal()
    brevity_selected = pyqtSignal(str)
    opacity_requested = pyqtSignal(int)

    def __init__(self, ui: dict):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.ui = ui
        self.click_through = False
        self._glass = MAX_OPACITY
        self._limit = 440
        self._position = ""
        self._answer = self._error = self._model = ""
        self._busy = False
        self._fitting = False
        self._renderer = MarkdownRenderer()
        self.setWindowTitle(APP_NAME)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMinimumWidth(MIN_WIDTH)
        self._build()
        # Markdown перерисовывается не чаще ~15 раз в секунду, даже если текст идёт быстрее.
        self._render_timer = QTimer(self, singleShot=True, interval=65)
        self._render_timer.timeout.connect(self._render)
        self._notice_timer = QTimer(self, singleShot=True)
        self._notice_timer.timeout.connect(self._show_model)
        self._restore_geometry()
        self.apply_ui()

    # --- раскладка ---------------------------------------------------------

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)
        root.setSpacing(0)

        # Статус-бар: звук, клики сквозь окно, модель, настройки, закрыть.
        bar = StatusBar()
        row = QHBoxLayout(bar)
        row.setContentsMargins(6, 3, 5, 3)
        row.setSpacing(1)
        self.dot = self._tool(self.listen_requested.emit)
        self.pointer = self._tool(self.click_through_requested.emit)
        self.pointer.setToolTip(t("Клики сквозь окно. Вернуть можно только горячей клавишей"))
        self.model = ElidedLabel()
        self.model.setObjectName("model")
        # Подпись не перехватывает мышь, чтобы за неё тоже можно было тащить окно.
        self.model.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.glass = self._tool(self._toggle_glass, t("Прозрачность. Ещё можно Ctrl + колесо мыши"))
        self.gear = self._tool(self.settings_requested.emit, t("Открыть {0}", APP_NAME))
        self.cross = self._tool(self.hide, t("Скрыть"))
        for widget in (self.dot, self.pointer):
            row.addWidget(widget)
        row.addWidget(self.model, 1)
        row.addWidget(self.glass)
        row.addWidget(self.gear)
        row.addWidget(self.cross)
        root.addWidget(bar)

        # Ползунок прозрачности открывается кнопкой в статус-баре.
        self.glass_row = QWidget()
        line = QHBoxLayout(self.glass_row)
        line.setContentsMargins(12, 0, 10, 4)
        line.setSpacing(8)
        self.slider = QSlider(Qt.Orientation.Horizontal, maximum=MAX_OPACITY - MIN_OPACITY)
        self.slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.slider.valueChanged.connect(lambda v: self.opacity_requested.emit(MAX_OPACITY - v))
        self.slider_value = QLabel()
        self.slider_value.setFixedWidth(34)
        line.addWidget(QLabel(t("Прозрачность")))
        line.addWidget(self.slider, 1)
        line.addWidget(self.slider_value)
        self.glass_row.hide()
        root.addWidget(self.glass_row)

        # Контекст: на что отвечаем. Ниже — сам ответ.
        body = QVBoxLayout()
        body.setContentsMargins(12, 2, 8, 6)
        body.setSpacing(6)
        self.context = QLabel(wordWrap=True, objectName="contextText")
        self.context.setTextFormat(Qt.TextFormat.RichText)
        self.context.hide()
        self.rule = QFrame(objectName="rule")
        self.rule.setFixedHeight(1)
        self.rule.hide()
        self.view = AnswerView()
        self.view.hide()
        self.live = ElidedLabel()
        self.live.hide()
        body.addWidget(self.context)
        body.addWidget(self.rule)
        body.addWidget(self.view, 1)
        body.addWidget(self.live)
        root.addLayout(body, 1)

        # Низ исчезает целиком, когда клики проходят сквозь окно.
        self.bottom = QWidget()
        column = QVBoxLayout(self.bottom)
        column.setContentsMargins(8, 0, 4, 4)
        column.setSpacing(5)
        style_row = QHBoxLayout()
        style_row.setSpacing(2)
        self.styles = QButtonGroup(self)
        for number, (value, (title, _)) in enumerate(BREVITY.items()):
            button = QPushButton(t(title), checkable=True)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(lambda _checked, v=value: self.brevity_selected.emit(v))
            self.styles.addButton(button, number)
            style_row.addWidget(button)
        # Что уйдёт вместе со следующим вопросом.
        self.attached = ElidedLabel()
        self.attached.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        style_row.addWidget(self.attached, 1)
        self.trash = self._tool(self.clear_requested.emit, t("Начать разговор заново"))
        style_row.addWidget(self.trash)
        column.addLayout(style_row)
        entry = QHBoxLayout()
        entry.setSpacing(2)
        self.input = QLineEdit(placeholderText=t("Спросить…"))
        self.input.returnPressed.connect(self._submit)
        grip = ResizeGrip()
        grip.dragged.connect(self._resize_by_grip)
        entry.addWidget(self.input, 1)
        entry.addWidget(grip, 0, Qt.AlignmentFlag.AlignBottom)
        column.addLayout(entry)
        root.addWidget(self.bottom)
        self._listening = False

    @staticmethod
    def _tool(slot, tip: str = "") -> QToolButton:
        button = QToolButton(toolTip=tip)
        button.setIconSize(QSize(16, 16))
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(lambda _checked=False: slot())
        return button

    def set_brevity(self, value: str) -> None:
        self.styles.button(list(BREVITY).index(value)).setChecked(True)

    def set_attached(self, text: str) -> None:
        self.attached.set_full_text(text)

    # --- вид ---------------------------------------------------------------

    def apply_ui(self) -> None:
        masked = self.ui["masked"]
        self._renderer.masked = masked
        size = int(self.ui["font_size"])
        if masked:
            size = max(7, size - 3)
        self.setStyleSheet(theme.overlay_qss(masked, size))
        font = QFont()
        font.setFamilies(theme.SANS)
        font.setPointSize(size)
        self._renderer.code_size = max(7, size - 2)
        document = self.view.document()
        document.setDefaultFont(font)
        document.setDocumentMargin(0)
        document.setIndentWidth(20)
        document.setDefaultStyleSheet(theme.answer_css(size, masked))
        self._paint_icons()
        self.set_opacity(self.ui["opacity"])
        self._render()

    def _paint_icons(self) -> None:
        c = theme.COLOR
        idle = c["masked-text"] if self.ui["masked"] else c["text-muted"]
        self.glass.setIcon(theme.icon("opacity", idle))
        self.gear.setIcon(theme.icon("settings", idle))
        self.cross.setIcon(theme.icon("close", idle))
        self.trash.setIcon(theme.icon("clear", idle))
        self.dot.setIcon(
            theme.icon("dot", c["listening"] if self._listening else c["border-input"])
        )
        self.pointer.setIcon(
            theme.icon("pointer", c["warning"], True)
            if self.click_through
            else theme.icon("pointer", c["border-input"])
        )

    def set_opacity(self, percent: float) -> None:
        self.ui["opacity"] = int(max(MIN_OPACITY, min(MAX_OPACITY, percent)))
        percent = self._glass = self.ui["opacity"]
        self.slider.blockSignals(True)
        self.slider.setValue(MAX_OPACITY - percent)
        self.slider.blockSignals(False)
        self.slider_value.setText(f"{MAX_OPACITY - percent}%")
        # Стекло прозрачно на весь диапазон, а текст гаснет не ниже 55%, чтобы читался.
        share = (percent - MIN_OPACITY) / (MAX_OPACITY - MIN_OPACITY)
        self.setWindowOpacity(0.55 + 0.45 * min(1.0, share * 2))
        self.update()

    def _toggle_glass(self) -> None:
        self.glass_row.setVisible(self.glass_row.isHidden())
        self._fit()

    def wheelEvent(self, event):
        step = event.angleDelta().y()
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and step:
            self.opacity_requested.emit(self.ui["opacity"] + (5 if step > 0 else -5))
            event.accept()
        else:
            super().wheelEvent(event)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        base = QColor(theme.COLOR["bg"])
        # Полностью прозрачные точки пропускают мышь, поэтому альфа не опускается до нуля.
        base.setAlpha(round(255 * self._glass / 100))
        painter.setBrush(base)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(area, 12, 12)
        if self.ui["masked"]:
            return
        # Лёгкий блик сверху и тонкая рамка создают ощущение стекла без размытия.
        sheen = QLinearGradient(area.topLeft(), area.bottomLeft())
        sheen.setColorAt(0, QColor(255, 255, 255, 16))
        sheen.setColorAt(min(1.0, 70 / area.height()), QColor(255, 255, 255, 0))
        painter.setBrush(sheen)
        painter.setPen(QPen(QColor(255, 255, 255, 34), 1))
        painter.drawRoundedRect(area, 12, 12)

    def set_click_through(self, enabled: bool) -> None:
        self.click_through = enabled
        winapi.set_click_through(int(self.winId()), enabled)
        if enabled:
            # Иначе нажатия продолжали бы уходить в спрятанное поле ввода.
            winapi.release_focus(int(self.winId()))
        self.bottom.setVisible(not enabled)
        if enabled:
            self.glass_row.hide()
        self._paint_icons()
        self._fit()

    def set_listening(self, active: bool) -> None:
        self._listening = active
        self.dot.setToolTip(t("Слушаю системный звук") if active else t("Слушать системный звук"))
        self._paint_icons()

    def set_model(self, name: str) -> None:
        self._model = name
        self._show_model()

    def set_position(self, text: str) -> None:
        self._position = text
        if not self._notice_timer.isActive():
            self._show_model()

    def _show_model(self) -> None:
        name = self._model or t("модель не выбрана")
        self.model.set_full_text(f"{name}  ·  {self._position}" if self._position else name)

    def notice(self, text: str, msec: int = 1500) -> None:
        """Короткое сообщение на месте имени модели."""
        self.model.set_full_text(text)
        self._notice_timer.start(msec)

    # --- содержимое --------------------------------------------------------

    def show_turn(self, turn, position: str = "", busy: bool = False) -> None:
        """Показывает пару «контекст — ответ»: новую или одну из прошлых."""
        self._answer, self._error, self._busy = turn.answer, turn.error, busy
        self._position = position
        self._set_context(turn.kind, turn.shown)
        if not self._notice_timer.isActive():
            self._show_model()
        self._render()
        self.view.verticalScrollBar().setValue(0)

    def restart_answer(self) -> None:
        """Отвечает другая модель: начатый текст убираем."""
        self._answer = ""
        self._render()

    def code_blocks(self) -> list[str]:
        return code_blocks(self._answer)

    def answer(self) -> str:
        return self._answer

    def _set_context(self, kind: str, text: str) -> None:
        text = " ".join(text.split())
        if len(text) > CONTEXT_CHARS:
            # В речи важнее конец фразы, в набранном вопросе — начало.
            text = (
                "…" + text[-CONTEXT_CHARS:] if kind == "Услышано" else text[:CONTEXT_CHARS] + "…"
            )
        color = theme.COLOR["masked-text" if self.ui["masked"] else "accent"]
        body = f"&nbsp; {escape(text)}" if text else ""
        self.context.setText(f'<span style="color: {color};">{escape(t(kind))}</span>{body}')
        self.context.setVisible(bool(kind))
        self.rule.setVisible(bool(kind))

    def append(self, text: str) -> None:
        self._answer += text
        if not self._render_timer.isActive():
            self._render_timer.start()

    def end_answer(self) -> None:
        self._busy = False
        self._render()

    def show_error(self, text: str) -> None:
        self._error = text
        self._busy = False
        self._render()

    def show_text(self, markdown: str) -> None:
        self._answer, self._error, self._busy = markdown, "", False
        self._position = ""
        self._set_context("", "")
        self._show_model()
        self._render()

    def set_live(self, text: str) -> None:
        """Строка о том, что происходит сейчас и ещё не попало в ответ."""
        if text == self.live.full_text():
            return
        self.live.set_full_text(text)
        self.live.setVisible(bool(text))
        self._fit()

    def scroll(self, direction: int) -> None:
        bar = self.view.verticalScrollBar()
        bar.setValue(bar.value() + direction * max(40, int(self.view.height() * 0.7)))

    def nudge(self, dx: int, dy: int) -> None:
        """Сдвигает окно с клавиатуры, не выпуская его за край монитора."""
        screen = QGuiApplication.screenAt(self.geometry().center()) or self.screen()
        area = screen.availableGeometry()
        x = max(area.left(), min(area.right() - self.width() + 1, self.x() + dx))
        y = max(area.top(), min(area.bottom() - 60, self.y() + dy))
        self.move(x, y)
        self._fit()

    def focus_input(self) -> None:
        if self.click_through:
            self.set_click_through(False)
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()

    def _render(self) -> None:
        self._render_timer.stop()
        started = time.perf_counter()
        bar = self.view.verticalScrollBar()
        position = bar.value()
        html = self._renderer.render(self._answer)
        if self._busy and not self._answer:
            html = f'<p style="color: {theme.COLOR["text-muted"]};">{t("Думаю…")}</p>'
        if self._error:
            color = theme.COLOR["masked-text" if self.ui["masked"] else "danger"]
            message = escape(self._error).replace("\n", "<br>")
            html += f'<p style="color: {color};">{message}</p>'
        self.view.setHtml(html)
        self.view.setVisible(bool(html))
        self._fit()
        bar.setValue(position)  # читают с начала, поэтому текст не прыгает вслед за потоком
        # Длинный ответ рисуется дольше: обновляем реже, чтобы окно не подвисало.
        spent = int((time.perf_counter() - started) * 1000)
        self._render_timer.setInterval(max(65, min(1500, spent * 5)))

    def _submit(self) -> None:
        text = self.input.text().strip()
        if text:
            self.input.clear()
            self.asked.emit(text)
        else:
            self.answer_heard_requested.emit()

    # --- размер и положение ------------------------------------------------

    def _fit(self) -> None:
        """Подгоняет высоту под содержимое. Пока ответ идёт, окно только растёт."""
        if self._fitting:
            return
        self._fitting = True
        try:
            self.view.updateGeometry()
            layout = self.layout()
            layout.activate()
            wanted = layout.sizeHint().height()
            if layout.hasHeightForWidth():
                wanted = layout.totalHeightForWidth(self.width())
            if self._busy:
                wanted = max(wanted, self.height())
            limit = self._limit
            screen = QGuiApplication.screenAt(self.pos())
            if screen:
                limit = min(limit, max(MIN_LIMIT, screen.availableGeometry().bottom() - self.y()))
            self.resize(self.width(), min(wanted, limit))
        finally:
            self._fitting = False

    def _resize_by_grip(self, size: QSize) -> None:
        self._limit = max(MIN_LIMIT, size.height())
        self.resize(max(MIN_WIDTH, size.width()), self.height())
        self._fit()

    def _restore_geometry(self) -> None:
        """Сохраняются положение, ширина и предел высоты."""
        saved = self.ui["geometry"]
        if len(saved) == 4 and all(isinstance(v, int) for v in saved):
            x, y, width, limit = saved
            # Монитор могли отключить: статус-бар должен остаться доступным.
            bar = QRect(x, y, width, 28)
            if any(s.availableGeometry().intersects(bar) for s in QGuiApplication.screens()):
                self._limit = max(MIN_LIMIT, limit)
                self.setGeometry(x, y, max(MIN_WIDTH, width), 100)
                return
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        self.setGeometry(area.right() - 450, area.top() + 48, 420, 100)

    def save_geometry(self) -> None:
        self.ui["geometry"] = [self.x(), self.y(), self.width(), self._limit]

    def showEvent(self, event):
        super().showEvent(event)
        self._fit()

    def event(self, event) -> bool:
        # Qt может пересоздать системное окно, тогда стили WinAPI нужно вернуть.
        if event.type() == QEvent.Type.WinIdChange and getattr(self, "click_through", False):
            winapi.set_click_through(int(self.winId()), True)
        return super().event(event)

    def toggle(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)
