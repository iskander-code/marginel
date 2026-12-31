"""Суфлёр: одна-две крупные строки ответа, которые прокручиваются сами."""
from __future__ import annotations

import time

from PyQt6.QtCore import QPointF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QBrush, QColor, QFont, QLinearGradient, QPainter, QPen, QTextDocument, QTextLayout, QTextOption,
)
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.config import PROMPTER_SPEED
from core.i18n import t
from ui import theme
from ui.chat import tool
from ui.markdown import MarkdownRenderer

SIDE = 80          # ширина места под кнопки и имя модели
STEP = 10          # слов в минуту за один шаг колеса
HOLD = 1.2         # секунд до начала прокрутки, чтобы найти глазами первую строку
TWO_LINES_FROM = 72  # в полоске ниже этой высоты помещается только одна строка


def plain(answer: str, renderer: MarkdownRenderer) -> str:
    """Ответ без разметки и пустых строк: так его читают вслух."""
    document = QTextDocument()
    document.setHtml(renderer.render(answer))
    lines = (line.strip() for line in document.toPlainText().splitlines())
    return "\n".join(line for line in lines if line)


class Script(QWidget):
    """Текст, который едет вверх с заданной скоростью. Время считается по часам."""

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self.speed = PROMPTER_SPEED[0]
        self.paused = False
        self.masked = False
        self.offset = 0.0
        self.text = ""
        self._quiet = False      # подсказка вместо ответа: её не прокручиваем
        self._layout = QTextLayout()
        self._line = 1.0         # высота строки
        self._words = 1.0        # слов в строке в среднем
        self._resume = 0.0
        self._last = 0.0
        self._timer = QTimer(self, interval=16)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)

    def set_text(self, text: str, quiet: bool = False, restart: bool = False) -> None:
        if restart or quiet or self._quiet:
            self.offset = 0.0
            self._resume = time.monotonic() + HOLD
        elif text == self.text:
            return
        self.text, self._quiet = text, quiet
        self._arrange()

    def rewind(self, lines: int) -> None:
        """Сдвигает текст на строку назад или вперёд."""
        row = round(self.offset / self._line) + lines
        self.offset = max(0.0, min(self._end(), row * self._line))
        self._resume = time.monotonic() + HOLD
        self.update()
        self.sync()

    def sync(self) -> None:
        """Таймер работает, только когда есть что прокручивать."""
        moving = (
            self.isVisible() and not self.paused and not self._quiet and self.offset < self._end()
        )
        if moving and not self._timer.isActive():
            self._last = time.monotonic()
            self._timer.start()
        elif not moving:
            self._timer.stop()

    def _end(self) -> float:
        return max(0.0, self._layout.lineCount() * self._line - self._rows() * self._line)

    def _rows(self) -> int:
        return 2 if self.height() >= TWO_LINES_FROM - 2 else 1

    def _arrange(self) -> None:
        self._line = max(12.0, (self.height() - 8) / self._rows())
        font = QFont()
        font.setFamilies(theme.SANS)
        font.setPixelSize(max(10, int(self._line * 0.72)))
        font.setWeight(QFont.Weight.Medium)
        option = QTextOption(Qt.AlignmentFlag.AlignHCenter)
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self._layout = QTextLayout(self.text.replace("\n", "\u2028"), font)
        self._layout.setTextOption(option)
        self._layout.beginLayout()
        row = 0
        while (line := self._layout.createLine()).isValid():
            line.setLineWidth(max(50, self.width()))
            line.setPosition(QPointF(0, row * self._line + (self._line - line.height()) / 2))
            row += 1
        self._layout.endLayout()
        self._words = max(1.0, len(self.text.split()) / max(1, row))
        self.offset = min(self.offset, self._end())
        self.update()
        self.sync()

    def _tick(self) -> None:
        now = time.monotonic()
        passed, self._last = min(0.25, now - self._last), now
        if now < self._resume:
            return
        self.offset = min(self._end(), self.offset + passed * self.speed / 60 / self._words * self._line)
        self.update()
        self.sync()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        color = QColor(theme.COLOR[
            "masked-text" if self.masked else "text-muted" if self._quiet else "text"
        ])
        clear = QColor(color)
        clear.setAlpha(0)
        # Строка у края не обрезается резко, а растворяется.
        fade = QLinearGradient(0, 0, 0, self.height())
        for place, tone in ((0, clear), (0.09, color), (0.91, color), (1, clear)):
            fade.setColorAt(place, tone)
        painter.setPen(QPen(QBrush(fade), 1))
        ratio = self.devicePixelRatioF()
        rows = self._rows() * self._line
        top = round(((self.height() - rows) / 2 - self.offset) * ratio) / ratio
        for number in range(self._layout.lineCount()):
            line = self._layout.lineAt(number)
            if -self._line < top + line.y() < self.height():
                line.draw(painter, QPointF(0, top))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._arrange()

    def showEvent(self, event):
        super().showEvent(event)
        self.sync()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._timer.stop()


class Prompter(QWidget):
    """Полоска суфлёра: текст, пауза, выход и имя модели."""

    close_requested = pyqtSignal()
    voice_requested = pyqtSignal()

    def __init__(self, speed: int):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.renderer = MarkdownRenderer()
        self._default = 0
        self._turn = None
        self._label = ""
        row = QHBoxLayout(self)
        # Слева отступ такой же, как место под кнопки справа: строка ровно под камерой.
        row.setContentsMargins(SIDE + 18, 0, 8, 0)
        row.setSpacing(10)
        self.script = Script()
        row.addWidget(self.script, 1)
        side = QVBoxLayout()
        side.setSpacing(0)
        side.addStretch(1)
        buttons = QHBoxLayout()
        buttons.setSpacing(2)
        buttons.addStretch(1)
        self.pause = tool(self.toggle_pause)
        self.back = tool(self.close_requested.emit, t("Выйти из суфлёра"))
        self.mic = tool(self.voice_requested.emit, t("Выключить управление голосом"))
        for button in (self.mic, self.pause, self.back):
            button.setIconSize(QSize(16, 16))
            buttons.addWidget(button)
        side.addLayout(buttons)
        self.label = QLabel(objectName="info")
        self.label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.label.setFixedWidth(SIDE)
        side.addWidget(self.label)
        side.addStretch(1)
        row.addLayout(side)
        self._notice = QTimer(self, singleShot=True, interval=1500)
        self._notice.timeout.connect(self._show_label)
        self.set_default_speed(speed)

    def set_default_speed(self, speed: int) -> None:
        """Скорость из настроек. Колесо меняет её только до следующей правки там."""
        if speed != self._default:
            self._default = self.script.speed = speed

    def look(self, masked: bool, idle: str) -> None:
        self.script.masked = masked
        self._idle = idle
        self.back.setIcon(theme.icon("close", idle))
        self._paint_pause()
        self.script.update()

    def _paint_pause(self) -> None:
        paused = self.script.paused
        self.pause.setIcon(theme.icon("play" if paused else "pause", self._idle))
        self.pause.setToolTip(t("Продолжить (пробел)") if paused else t("Пауза (пробел)"))

    def show_turn(self, turn) -> None:
        """Показывает ответ. Пока это тот же вопрос, место чтения сохраняется."""
        fresh, self._turn = turn is not self._turn, turn
        if turn.answer or turn.error:
            text = plain(turn.answer, self.renderer) if turn.answer else turn.error
            self.script.set_text(text, restart=fresh)
        else:
            self.script.set_text(t("Думаю…"), quiet=True)

    def show_note(self, text: str) -> None:
        self._turn = None
        self.script.set_text(text, quiet=True)

    def set_label(self, text: str) -> None:
        self._label = text
        if not self._notice.isActive():
            self._show_label()

    def notice(self, text: str) -> None:
        self._put(text)
        self._notice.start()

    def _show_label(self) -> None:
        self._put(self._label)

    def _put(self, text: str) -> None:
        self.label.setToolTip(text)
        self.label.setText(
            self.label.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, SIDE - 4)
        )

    def toggle_pause(self) -> None:
        self.script.paused = not self.script.paused
        self._paint_pause()
        self.script.sync()

    def change_speed(self, steps: int) -> None:
        self.set_speed(self.script.speed + steps * STEP)

    def set_speed(self, speed: int) -> None:
        low, high = PROMPTER_SPEED
        self.script.speed = max(low, min(high, speed))
        self.notice(t("{0} слов/мин", self.script.speed))

    def wheelEvent(self, event):
        step = event.angleDelta().y()
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier or not step:
            event.ignore()  # прозрачность меняет окно
            return
        self.change_speed(1 if step > 0 else -1)
        event.accept()

    def mousePressEvent(self, _event):
        self.setFocus()  # после щелчка по полоске работает пробел

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space:
            if not event.isAutoRepeat():
                self.toggle_pause()
        elif event.key() == Qt.Key.Key_Escape:
            self.close_requested.emit()
        else:
            super().keyPressEvent(event)
