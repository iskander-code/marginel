"""Суфлёр: одна-две крупные строки ответа, которые прокручиваются сами, или короткие фразы."""
from __future__ import annotations

import math
import re
import time
from bisect import bisect_right
from collections import deque

from PyQt6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import (
    QBrush, QColor, QCursor, QFont, QLinearGradient, QPainter, QPen, QTextDocument, QTextLayout, QTextOption,
    QTransform,
)
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from core.config import PROMPTER_SPEED
from core.i18n import t
from core.scholar_search import without_labels
from core.web_search import without_numbers
from ui import theme
from ui.chat import tool
from ui.markdown import MarkdownRenderer
from ui.widgets import pretty

SIDE = 80          # ширина места под кнопки и имя модели
MARGINS = 2 * (SIDE + 19)  # всё, что по бокам от текста, вместе с рамкой окна
STEP = 10          # слов в минуту за один шаг колеса
PANEL = 44         # высота панели с вопросом
SLIDE = 140        # мс, за которые она выезжает
HOVER_OPEN, HOVER_CLOSE = 250, 500  # мс под мышью до показа и без мыши до скрытия
EASE = 0.8         # секунд, за которые прокрутка набирает скорость
HOLD = 1.2         # секунд до начала прокрутки, чтобы найти глазами первую строку
FRAME, LITE_FRAME = 16, 50  # мс между кадрами прокрутки: обычно и в режиме экономии
LARGE = 1.35       # во сколько раз выше полоска и буквы в крупном размере
PHRASE_WORDS, PHRASE_CHARS = 4, 24
PHRASE_HOLD = 0.6  # первая фраза держится дольше
SENTENCE_END = ".!?…:;"
CATCH_UP = 0.5     # за сколько секунд прокрутка примерно догоняет голос
REREAD = 1.5       # на сколько строк назад надо вернуться в чтении, чтобы текст поехал обратно
TEMPO = (0.8, 5.5)  # слов в секунду: пределы для темпа, измеренного по голосу
MISSES = 2         # столько раз подряд сказано не по тексту: ждём, пока вернутся к нему
SOFT = 36          # ширина мягкого края подложки
LONG_WORD = 24     # букв: слово длиннее можно переносить
TWO_LINES_FROM = 72  # в полоске ниже этой высоты помещается только одна строка


def plain(answer: str, renderer: MarkdownRenderer) -> str:
    """Ответ без разметки и пустых строк: так его читают вслух."""
    document = QTextDocument()
    document.setHtml(renderer.render(answer))
    lines = (line.strip() for line in document.toPlainText().splitlines())
    return "\n".join(line for line in lines if line)


def phrases(text: str) -> list[tuple[int, str]]:
    """Делит текст на порции по 2–4 слова: (номер первого слова, порция).

    Порция кончается вместе с предложением или на запятой, не обрывается
    на предлоге и не оставляет последнее слово в одиночестве.
    """
    result, done = [], 0
    for line in text.splitlines():
        words, start = line.split(), 0
        while start < len(words):
            count, size = 0, 0
            for word in words[start:start + PHRASE_WORDS]:
                if count >= 2 and size + len(word) > PHRASE_CHARS:
                    break
                count += 1
                size += len(word) + 1
                numbered = count == 1 and word[:-1].isdigit()  # «1.» — это номер пункта
                if word[-1] in SENTENCE_END and not numbered or count >= 2 and word[-1] in ",—–":
                    break
            last = words[start + count - 1]
            rest = len(words) - start - count
            if last[-1] not in SENTENCE_END + ",—–":
                if count > 2 and rest and len(last) <= 2:
                    count -= 1
                elif rest == 1 or rest and words[start + count][-1] in SENTENCE_END:
                    count += 1 if count < PHRASE_WORDS else -1
            result.append((done + start, " ".join(words[start:start + count])))
            start += count
        done += len(words)
    return result


def breakable(text: str) -> str:
    """Слишком длинным словам (ссылки, код) разрешает перенос внутри."""
    return re.sub(
        r"\S{%d,}" % (LONG_WORD + 1),
        lambda found: "\u200b".join(
            found[0][i:i + LONG_WORD] for i in range(0, len(found[0]), LONG_WORD)
        ),
        text,
    )


class Script(QWidget):
    """Текст суфлёра: едет вверх или сменяется фразами. Время считается по часам.

    Таймер одноразовый: в прокрутке он ждёт сдвига на следующую точку экрана,
    во фразах — следующей фразы. Когда двигать нечего, он не работает вовсе.
    """

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self.speed = PROMPTER_SPEED[0]
        self.paused = False
        self.masked = False
        self.lite = False        # экономия: кадров меньше
        self.by_phrases = False
        self.offset = 0.0
        self.index = 0           # номер фразы
        self.text = ""
        self._phrases: list[tuple[int, str]] = []
        self._left = 0.0         # сколько ещё показывать фразу
        self._quiet = False      # подсказка вместо ответа: её не прокручиваем
        self._layout = QTextLayout()
        self._line = 1.0         # высота строки
        self._words = 1.0        # слов в строке в среднем
        self._resume = 0.0
        self._last = 0.0
        self._drawn = 0          # на сколько точек экрана сдвинут нарисованный текст
        self.following = False   # текст идёт за голосом
        self.voiced = False      # сейчас говорят
        self.misses = 0
        self._goal = 0.0         # слово, которое сейчас произносят
        self._tempo = self.speed / 60
        self._match: tuple[int, float] | None = None  # последнее узнанное слово и его время
        self._speech: deque[list] = deque(maxlen=12)  # когда говорили: начало, конец
        self._starts: list[int] = [0]  # номер первого слова в каждой строке
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._tick)
        self.set_lite(False)

    def set_lite(self, lite: bool) -> None:
        self.lite = lite
        self._timer.setTimerType(Qt.TimerType.CoarseTimer if lite else Qt.TimerType.PreciseTimer)

    def set_mode(self, by_phrases: bool) -> None:
        """Меняет способ показа. Место чтения остаётся примерно тем же."""
        if by_phrases == self.by_phrases:
            return
        self._stop()
        word = self._word()
        self.by_phrases = by_phrases
        self._phrases = phrases(self.text) if by_phrases else []
        self._find(word)
        self._arrange()
        if not by_phrases:
            self.offset = min(self._end(), int(word / self._words) * self._line)
            self._resume = time.monotonic() + HOLD
        self.update()
        self.sync()

    def set_text(self, text: str, quiet: bool = False, restart: bool = False) -> None:
        restart = restart or quiet or self._quiet
        if not restart and text == self.text:
            return
        word, shown = self._word(), self._phrase()
        if restart:
            self._stop()
            self.offset, word = 0.0, 0
            self._goal, self.misses, self._match = 0.0, 0, None
            self._resume = time.monotonic() + HOLD
        self.text, self._quiet = text, quiet
        if self.by_phrases:
            self._phrases = phrases(text)
            self._find(word, restart or not shown)
            if not restart and self._phrase() != shown:  # последняя фраза дописалась
                self._stop()
                self._left = self._duration()
        self._arrange()

    def set_speed(self, speed: int) -> None:
        self._stop()
        self._left *= self.speed / speed
        self.speed, self._tempo = speed, speed / 60
        self.sync()

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        self.sync()

    def rewind(self, lines: int) -> None:
        """Сдвигает текст на строку или фразу назад или вперёд."""
        self._stop()
        if self.by_phrases:
            self.index = max(0, min(len(self._phrases) - 1, self.index + lines))
            self._goal, self._match = float(self._word()), None
            self._left = self._duration()
            self._arrange()
            return
        row = round(self.offset / self._line) + lines
        self.offset = max(0.0, min(self._end(), row * self._line))
        self._goal, self._match, self.misses = self._word_at(self.offset), None, 0
        self._resume = time.monotonic() + HOLD
        self.update()
        self.sync()

    # --- за голосом ----------------------------------------------------------

    def set_following(self, on: bool) -> None:
        """Включает прокрутку за голосом. Без неё текст едет с обычной скоростью."""
        if on == self.following:
            return
        self._stop()
        self.following, self.voiced, self.misses = on, False, 0
        self._goal, self._match = float(self._word()), None
        self._tempo = self.speed / 60
        self._speech.clear()
        self._count_words()
        self.sync()

    def set_voiced(self, on: bool) -> None:
        """Человек заговорил или замолчал."""
        if not self.following or on == self.voiced:
            return
        if self._timer.isActive():
            self._advance(time.monotonic())
        self._stop()
        self.voiced = on
        if on:
            self._speech.append([time.monotonic(), None])
        elif self._speech:
            self._speech[-1][1] = time.monotonic()
        self.sync()

    def heard_at(self, word: int, moment: float) -> None:
        """К этому времени договорили до слова с номером word."""
        if not self.following:
            return
        self._stop()
        if self._match:
            spoken = self._talked(self._match[1], moment)
            words = word - self._match[0]
            if spoken > 0.8 and words > 0:
                low, high = TEMPO
                self._tempo = (self._tempo + max(low, min(high, words / spoken))) / 2
        self._match, self.misses = (word, moment), 0
        # Пока речь распознавали, человек читал дальше.
        ahead = self._talked(moment, time.monotonic()) * self._tempo
        self._goal = min(float(self._total()), word + ahead)
        self._last = time.monotonic()
        if self.by_phrases:
            self._jump()
        self.sync()

    def not_heard(self) -> None:
        """Сказанное на текст не похоже: человек отвлёкся."""
        self.misses += 1
        if self.misses >= MISSES:
            self._stop()
            self.sync()

    @property
    def reading(self) -> int:
        """Номер слова, которое сейчас читают вслух."""
        return round(self._goal) if self.following else self._word()

    def _talked(self, start: float, end: float) -> float:
        """Сколько секунд из этого промежутка говорили."""
        return sum(
            max(0.0, min(end, finish or end) - max(start, begin)) for begin, finish in self._speech
        )

    def _total(self) -> int:
        return len(self.text.split())

    def _count_words(self) -> None:
        """Номер первого слова каждой строки: по нему слово превращается в место на экране."""
        starts = [found.start() for found in re.finditer(r"\S+", self._layout.text())]
        self._starts = [
            bisect_right(starts, self._layout.lineAt(n).textStart() - 1)
            for n in range(self._layout.lineCount())
        ] or [0]

    def _place(self, word: float) -> float:
        """Сдвиг, при котором это слово читается в верхней части полоски."""
        row = max(0, bisect_right(self._starts, word) - 1)
        end = self._starts[row + 1] if row + 1 < len(self._starts) else self._total()
        share = min(1.0, (word - self._starts[row]) / max(1, end - self._starts[row]))
        return max(0.0, min(self._end(), (row + share - 0.5) * self._line))

    def _word_at(self, offset: float) -> float:
        if not self.following or not offset:
            return offset / self._line * self._words
        return float(self._starts[min(len(self._starts) - 1, round(offset / self._line))])

    def _advance(self, now: float) -> float:
        """Двигает место чтения, пока говорят. Возвращает, сколько секунд прошло."""
        passed, self._last = max(0.0, min(0.25, now - self._last)), now
        if self.voiced and self.misses < MISSES:
            self._goal = min(float(self._total()), self._goal + passed * self._tempo)
        return passed

    def _gap(self) -> float:
        """Сколько точек прокрутке до голоса. Небольшое возвращение назад не считается."""
        gap = self._place(self._goal) - self.offset
        return gap if gap > 0.4 or gap < -REREAD * self._line else 0.0

    def _jump(self) -> None:
        """Показывает фразу, в которой сейчас голос."""
        index = max(0, sum(start <= self._goal for start, _ in self._phrases) - 1)
        if index > self.index or index < self.index - 1:
            self.index = index
            self._arrange()

    def _follow_tick(self, now: float) -> None:
        passed = self._advance(now)
        if self.by_phrases:
            self._jump()
        elif gap := self._gap():
            step = abs(gap) * (1 - math.exp(-passed / CATCH_UP))
            # Последние точки проходим ровно, иначе текст долго доползает.
            step = min(abs(gap), max(step, passed * self._line))
            self.offset += math.copysign(step, gap)
            if round(self.offset * self.devicePixelRatioF()) != self._drawn:
                self.update()
        self.sync()

    def sync(self) -> None:
        """Таймер работает, только когда есть что двигать."""
        if self.following:
            talking = self.voiced and self.misses < MISSES and self._goal < self._total()
            more = talking or not self.by_phrases and bool(self._gap())
        elif self.by_phrases:
            more = self.index < len(self._phrases) - 1
        else:
            more = self.offset < self._end()
        if not (self.isVisible() and not self.paused and not self._quiet and more):
            self._stop()
        elif not self._timer.isActive():
            self._last = time.monotonic()
            self._timer.start(self._delay())

    def _stop(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
            self._left = max(0.0, self._left - (time.monotonic() - self._last))

    def _delay(self) -> int:
        """Миллисекунд до следующего изменения на экране."""
        if self.following:
            return 100 if self.by_phrases else LITE_FRAME if self.lite else FRAME
        if self.by_phrases:
            return max(1, round(self._left * 1000))
        wait = self._resume - time.monotonic()
        if wait > 0:
            return round(wait * 1000) + 1
        points = self._pace() * self.devicePixelRatioF()
        return max(LITE_FRAME if self.lite else FRAME, min(100, int(1000 / points)))

    def _pace(self) -> float:
        """Скорость прокрутки, точек в секунду."""
        return self.speed / 60 / self._words * self._line

    def _phrase(self) -> str:
        return self._phrases[self.index][1] if self.index < len(self._phrases) else ""

    def _duration(self) -> float:
        """Секунд на фразу: длинные слова и конец предложения держатся дольше."""
        phrase = self._phrase()
        if not phrase:
            return 0.0
        beats = sum(0.5 + min(len(word), 18) / 12 for word in phrase.split())
        return max(0.35, (beats + (0.5 if phrase[-1] in SENTENCE_END else 0)) * 60 / self.speed)

    def _word(self) -> int:
        """Номер слова, на котором сейчас чтение."""
        if self.by_phrases:
            return self._phrases[self.index][0] if self.index < len(self._phrases) else 0
        return round(self.offset / self._line * self._words)

    def _find(self, word: int, fresh: bool = True) -> None:
        self.index = max(0, sum(start <= word for start, _ in self._phrases) - 1)
        if fresh:
            self._left = self._duration() + PHRASE_HOLD

    def _end(self) -> float:
        return max(0.0, self._layout.lineCount() * self._line - self._rows() * self._line)

    def _rows(self) -> int:
        return 2 if self.height() >= TWO_LINES_FROM - 2 else 1

    def _lay_out(self, text: str, pixels: int) -> bool:
        """Раскладывает текст по строкам. False — какое-то слово шире колонки."""
        font = QFont()
        font.setFamilies(theme.SANS)
        font.setPixelSize(pixels)
        font.setWeight(QFont.Weight.Medium)
        option = QTextOption(Qt.AlignmentFlag.AlignHCenter)
        option.setWrapMode(QTextOption.WrapMode.WordWrap)
        self._layout = QTextLayout(breakable(text).replace("\n", "\u2028"), font)
        self._layout.setTextOption(option)
        self._layout.beginLayout()
        row, fits, width = 0, True, max(50, self.width())
        while (line := self._layout.createLine()).isValid():
            line.setLineWidth(width)
            line.setPosition(QPointF(0, row * self._line + (self._line - line.height()) / 2))
            fits = fits and line.naturalTextWidth() <= width
            row += 1
        self._layout.endLayout()
        return fits

    def _arrange(self) -> None:
        self._line = max(12.0, (self.height() - 8) / self._rows())
        size = max(10, int(self._line * 0.72))
        if self.by_phrases and not self._quiet:
            for share in (1, 0.9, 0.8, 0.7, 0.6, 0.5):  # фраза видна целиком
                fits = self._lay_out(self._phrase(), max(10, int(size * share)))
                if fits and self._layout.lineCount() <= self._rows():
                    break
        else:
            self._lay_out(self.text, size)
            self._words = max(1.0, len(self.text.split()) / max(1, self._layout.lineCount()))
            self.offset = min(self.offset, self._end())
            if self.following:
                self._count_words()
        self.update()
        self.sync()

    def _tick(self) -> None:
        now = time.monotonic()
        if self.following:
            self._follow_tick(now)
            return
        if self.by_phrases:
            self.index += 1
            self._left = self._duration()
            self._arrange()
            return
        passed, self._last = min(0.25, now - max(self._last, self._resume)), now
        if passed > 0:
            start = min(1.0, max(0.1, (now - self._resume) / EASE))  # трогается плавно
            self.offset = min(self._end(), self.offset + passed * self._pace() * start)
            if round(self.offset * self.devicePixelRatioF()) != self._drawn:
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
        brush = QBrush(fade)
        ratio = self.devicePixelRatioF()
        phrase = self.by_phrases and not self._quiet
        count, offset = self._layout.lineCount(), 0.0 if phrase else self.offset
        self._drawn = round(offset * ratio)
        rows = (count if phrase else self._rows()) * self._line
        top = round(((self.height() - rows) / 2 - offset) * ratio) / ratio
        first = max(0, int(-top / self._line))
        for number in range(first, min(count, first + self._rows() + 2)):
            line = self._layout.lineAt(number)
            painter.setPen(QPen(brush, 1))
            wide = line.naturalTextWidth()
            if wide <= self.width():
                line.draw(painter, QPointF(0, top))
                continue
            # Слово шире колонки: ужимаем только эту строку.
            box, share = line.naturalTextRect(), self.width() / wide
            move = QTransform.fromTranslate(self.width() / 2, top + box.center().y())
            move.scale(share, share)
            move.translate(-box.center().x(), -box.center().y())
            fitted = QBrush(fade)
            fitted.setTransform(move.inverted()[0])
            painter.save()
            painter.setTransform(move, True)
            painter.setPen(QPen(fitted, 1))
            line.draw(painter, QPointF(0, 0))
            painter.restore()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._arrange()

    def showEvent(self, event):
        super().showEvent(event)
        self.sync()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._stop()


class AskField(QLineEdit):
    """Вопрос прямо из суфлёра. Пустое поле, из которого ушли, панель не держит."""

    left = pyqtSignal()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        if event.reason() != Qt.FocusReason.PopupFocusReason:
            self.left.emit()


class Panel(QWidget):
    """Нижняя панель суфлёра: поле вопроса и кнопки. Выезжает из-под текста."""

    def __init__(self):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 2, 10, 8)
        row.setSpacing(2)
        self.field = AskField()
        self.field.setObjectName("ask")
        self.field.setPlaceholderText(t("Спросить…"))
        self.field.setAccessibleName(t("Напечатать вопрос"))
        self.field.setMaxLength(4000)
        row.addWidget(self.field, 1)
        row.addSpacing(6)
        self.buttons: dict[str, QToolButton] = {}

    def add(self, name: str, slot, lit: bool = False) -> None:
        """lit — кнопка подсвечивается, пока режим включён."""
        button = tool(lambda: self._press(name, slot))
        button.setCheckable(lit)
        button.setFixedSize(28, 28)
        self.buttons[name] = button
        self.layout().addWidget(button)

    def _press(self, name: str, slot) -> None:
        button = self.buttons[name]
        if button.isCheckable():  # Qt уже переключил вид, а режим мог и не включиться
            button.setChecked(not button.isChecked())
        slot()


class Prompter(QWidget):
    """Полоска суфлёра: текст, значки включённого и панель с вопросом и кнопками."""

    close_requested = pyqtSignal()
    voice_requested = pyqtSignal()
    mode_requested = pyqtSignal()
    follow_requested = pyqtSignal()
    listen_requested = pyqtSignal()
    screenshot_requested = pyqtSignal()
    ask_requested = pyqtSignal()        # раскрыть панель и печатать
    asked = pyqtSignal(str)
    panel_moved = pyqtSignal()          # сменилась высота выехавшей части
    panel_closed = pyqtSignal()

    def __init__(self, speed: int):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.renderer = MarkdownRenderer()
        self._default = 0
        self.keys: dict[str, str] = {}
        self._turn = None
        self._idle = theme.COLOR["text-muted"]
        self._label = ""
        self._voice = self._listening = False
        self._lite = False
        self.narrow = False    # текст узкой колонкой, подложка только под ним
        self._hovered = False
        # Высота полоски с текстом постоянна, поэтому панель не сдвигает и не меняет строки.
        self.strip = QWidget()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self.strip)
        column.addStretch(1)
        row = QHBoxLayout(self.strip)
        # Слева отступ такой же, как место под значки справа: строка ровно под камерой.
        row.setContentsMargins(8, 0, 8, 0)
        row.setSpacing(10)
        left = QWidget()
        left.setFixedWidth(SIDE)
        self.ask = tool(self.ask_requested.emit)
        self.mode = tool(self.mode_requested.emit)
        self.follow = tool(self.follow_requested.emit)
        self._following = False  # микрофон слушает чтение
        tools = QHBoxLayout(left)
        tools.setContentsMargins(0, 0, 0, 0)
        tools.setSpacing(2)
        for button in (self.ask, self.mode, self.follow):
            tools.addWidget(button)
        tools.addStretch(1)
        row.addWidget(left)
        self.script = Script()
        row.addWidget(self.script, 1)
        side = QVBoxLayout()
        side.setSpacing(0)
        side.addStretch(1)
        buttons = QHBoxLayout()
        buttons.setSpacing(2)
        buttons.addStretch(1)
        # Значки того, что сейчас включено; нажатие выключает.
        self.sound = tool(self.listen_requested.emit)
        self.mic = tool(self.voice_requested.emit)
        self.pause = tool(self.toggle_pause)
        for button in (self.sound, self.mic, self.pause):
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
        for part in (self.ask, self.mode, self.label):
            policy = part.sizePolicy()
            policy.setRetainSizeWhenHidden(True)  # кнопки прячутся, а текст не сдвигается
            part.setSizePolicy(policy)

        self.panel = Panel()
        self.panel.setParent(self)
        self.panel.add("listen", self.listen_requested.emit, lit=True)
        self.panel.add("voice", self.voice_requested.emit, lit=True)
        self.panel.add("screenshot", self.screenshot_requested.emit)
        self.panel.add("prompter_pause", self.toggle_pause)
        self.panel.add("prompter_follow", self.follow_requested.emit, lit=True)
        self.panel.add("prompter", self.close_requested.emit)
        self.panel.field.returnPressed.connect(self._submit)
        self.panel.field.left.connect(self._on_field_left)
        self.panel.hide()
        self.opened = False
        self.extra = 0           # на сколько точек панель уже выехала
        self._slide = QVariantAnimation(self, duration=SLIDE)
        self._slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._slide.valueChanged.connect(self._on_slide)
        self.hover_open = QTimer(self, singleShot=True, interval=HOVER_OPEN)
        self.hover_open.timeout.connect(self.open_panel)
        self._hover_close = QTimer(self, singleShot=True, interval=HOVER_CLOSE)
        self._hover_close.timeout.connect(self._close_unused)
        self.set_default_speed(speed)

    # --- панель --------------------------------------------------------------

    def set_strip_height(self, height: int) -> None:
        self.strip.setFixedHeight(height)
        self._put_panel()

    def _put_panel(self) -> None:
        self.panel.setGeometry(0, self.strip.height(), self.width(), PANEL)

    def open_panel(self) -> None:
        self._hover_close.stop()
        if not self.opened:
            self.opened = True
            self._put_panel()
            self.panel.show()
            self._slide_to(PANEL)
            self.reveal()

    def close_panel(self, at_once: bool = False) -> None:
        self.hover_open.stop()
        self._hover_close.stop()
        if not self.opened:
            return
        self.opened = False
        self._slide_to(0, at_once)
        self.reveal()
        self.panel_closed.emit()

    def _slide_to(self, height: int, at_once: bool = False) -> None:
        self._slide.stop()
        if at_once or self._lite or not self.isVisible():
            self._on_slide(height)
            return
        self._slide.setStartValue(self.extra)
        self._slide.setEndValue(height)
        self._slide.start()

    def _on_slide(self, height: int) -> None:
        self.extra = height
        if not height and not self.opened:
            self.panel.hide()
        self.panel_moved.emit()

    def _close_unused(self) -> None:
        """Мышь ушла. Пока в поле печатают, панель остаётся."""
        if not self._hovered and not self.panel.field.hasFocus():
            self.close_panel()

    def _on_field_left(self) -> None:
        if self.opened and not self.panel.field.text():
            self._hover_close.start()

    def _submit(self) -> None:
        text = self.panel.field.text().strip()
        self.panel.field.clear()
        self.close_panel()
        self.asked.emit(text)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._put_panel()

    # --- подсказки и состояние -------------------------------------------------

    def set_keys(self, keys: dict[str, str]) -> None:
        self.keys = keys
        self._paint_buttons()

    def _tip(self, button, text: str, action: str) -> None:
        key = self.keys.get(action)
        button.setToolTip(f"{text} ({pretty(key)})" if key else text)
        button.setAccessibleName(text)

    def set_default_speed(self, speed: int) -> None:
        """Скорость из настроек. Колесо меняет её только до следующей правки там."""
        if speed != self._default:
            self._default = speed
            self.script.set_speed(speed)

    def configure(self, ui: dict) -> None:
        self.narrow = bool(ui["prompter_column"])
        self._lite = ui["low_end"]
        self.script.set_lite(self._lite)
        self.script.set_mode(ui["prompter_mode"] == "phrases")
        self.set_default_speed(ui["prompter_speed"])
        self.reveal()

    def set_voice(self, active: bool) -> None:
        self._voice = active
        self._paint_buttons()
        self.reveal()

    def set_listening(self, active: bool) -> None:
        self._listening = active
        self._paint_buttons()
        self.reveal()

    def set_following(self, active: bool) -> None:
        """active — микрофон действительно слушает, а не просто включена настройка."""
        self._following = active
        self.script.set_following(active)
        self._paint_buttons()
        self.reveal()

    @property
    def bare(self) -> bool:
        """Видна только колонка текста: кнопки появляются под мышью и на паузе."""
        return self.narrow and not (
            self._hovered or self.script.paused or self._voice or self._notice.isActive()
            or self.opened or self.extra
        )

    def reveal(self) -> None:
        for part in (self.ask, self.mode, self.label):
            part.setVisible(not self.bare)
        # Включённое видно всегда. Когда панель открыта, оно подсвечено там.
        for part, on in (
            (self.follow, self._following), (self.sound, self._listening), (self.mic, self._voice),
            (self.pause, self.script.paused),
        ):
            part.setVisible(on and not self.opened)
        if self.window() is not self:
            self.window().update()

    def backing(self) -> QRectF:
        """Место подложки под текстом, с запасом на мягкие края."""
        return QRectF(self.script.geometry()).adjusted(-SOFT, 0, SOFT, 0)

    def enterEvent(self, event):
        self._hovered = True
        self._hover_close.stop()
        if not self.opened:
            self.hover_open.start()
        self.reveal()
        super().enterEvent(event)

    def check_mouse(self) -> None:
        """Полоска переехала: мышь, над которой она появилась, могла остаться в стороне."""
        if not self.rect().contains(self.mapFromGlobal(QCursor.pos())):
            self._hovered = False
            self.hover_open.stop()
            self.reveal()

    def leaveEvent(self, event):
        self._hovered = False
        self.hover_open.stop()
        self._hover_close.start()
        self.reveal()
        super().leaveEvent(event)

    def hideEvent(self, event):
        self._hovered = False
        self.close_panel(at_once=True)
        super().hideEvent(event)

    def look(self, masked: bool, idle: str) -> None:
        self.script.masked = masked
        self._idle = idle
        self._paint_buttons()
        self.script.update()

    def _paint_buttons(self) -> None:
        paused, lit, idle = self.script.paused, theme.COLOR["listening"], self._idle
        phrases_on = self.script.by_phrases
        rows = (
            ("listen", self.sound, "sound", self._listening, t("Слушать звук"), t("Не слушать звук")),
            ("voice", self.mic, "mic", self._voice, t("Управлять голосом"),
             t("Выключить управление голосом")),
            ("prompter_follow", self.follow, "follow", self._following, t("Прокручивать за голосом"),
             t("Не следить за голосом")),
        )
        for action, mark, icon, on, start, stop in rows:
            button = self.panel.buttons[action]
            button.setChecked(on)
            button.setIcon(theme.icon(icon, lit if on else idle))
            mark.setIcon(theme.icon(icon, lit))
            self._tip(button, stop if on else start, action)
            self._tip(mark, stop, action)
        for button in (self.pause, self.panel.buttons["prompter_pause"]):
            button.setIcon(theme.icon("play" if paused else "pause", idle))
            self._tip(button, t("Продолжить") if paused else t("Пауза"), "prompter_pause")
        for button, icon, text, action in (
            (self.ask, "keyboard", t("Напечатать вопрос"), "focus_input"),
            (self.mode, "scroll" if phrases_on else "phrases",
             t("Показывать прокруткой") if phrases_on else t("Показывать фразами"), ""),
            (self.panel.buttons["screenshot"], "camera", t("Снять экран и отправить"), "screenshot"),
            (self.panel.buttons["prompter"], "window", t("Вернуться в обычное окно"), "prompter"),
        ):
            button.setIcon(theme.icon(icon, idle))
            self._tip(button, text, action)

    def show_turn(self, turn) -> None:
        """Показывает ответ. Пока это тот же вопрос, место чтения сохраняется."""
        fresh, self._turn = turn is not self._turn, turn
        if turn.answer or turn.error:
            answer = without_numbers(turn.answer) if turn.sources else turn.answer
            if turn.papers:
                answer = without_labels(answer, turn.papers)
            text = plain(answer, self.renderer) if answer else turn.error
            self.script.set_text(text, restart=fresh)
        else:
            self.script.set_text(turn.stage or t("Думаю…"), quiet=True)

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
        self.reveal()

    def _show_label(self) -> None:
        self._put(self._label)
        self.reveal()

    def _put(self, text: str) -> None:
        self.label.setToolTip(text)
        self.label.setText(
            self.label.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, SIDE - 4)
        )

    def toggle_pause(self) -> None:
        self.script.set_paused(not self.script.paused)
        self._paint_buttons()
        self.reveal()

    def change_speed(self, steps: int) -> None:
        self.set_speed(self.script.speed + steps * STEP)

    def set_speed(self, speed: int) -> None:
        low, high = PROMPTER_SPEED
        self.script.set_speed(max(low, min(high, speed)))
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
            if event.isAutoRepeat():
                return  # клавишу держат: закрываем только одно
            if self.opened:
                self.close_panel()
            else:
                self.close_requested.emit()
        else:
            super().keyPressEvent(event)
