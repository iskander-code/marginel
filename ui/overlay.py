"""Окно сессии: разговор с моделью в большом или малом размере либо полоска суфлёра."""
from __future__ import annotations

import time

from PyQt6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QActionGroup, QColor, QCursor, QFont, QGuiApplication, QLinearGradient, QPainter, QPen,
)
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMenu, QSizePolicy, QSlider,
    QVBoxLayout, QWidget,
)

from core import winapi
from core.config import APP_NAME, BREVITY, PROMPTER_SHIFT, PROMPTER_TOP
from core.i18n import t
from core.llm_client import short_name
from ui import theme
from ui.chat import COLUMN, PADDING, Chat, QuestionField, Welcome, tool
from ui.markdown import code_blocks
from ui.pins import Pins
from ui.widgets import HoverButton, pretty
from ui.prompter import LARGE, MARGINS, SOFT, Prompter

MIN_OPACITY, MAX_OPACITY = 15, 100
MIN_WIDTH, MIN_LIMIT = 300, 160
BIG_MIN = QSize(460, 360)


class StatusBar(QFrame):
    """Верхняя полоска, за которую перетаскивается окно. Двойной щелчок меняет размер."""

    double_clicked = pyqtSignal()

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

    def mouseDoubleClickEvent(self, _event):
        self._offset = None
        self.double_clicked.emit()


class ResizeGrip(QWidget):
    """Уголок: размер большого окна, а у малого — ширина и предел роста."""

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

RENDER, LITE_RENDER = 65, 150  # мс между перерисовками растущего ответа


class Overlay(QWidget):
    asked = pyqtSignal(str)
    answer_heard_requested = pyqtSignal()
    clear_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    listen_requested = pyqtSignal()
    click_through_requested = pyqtSignal()
    brevity_selected = pyqtSignal(str)
    opacity_requested = pyqtSignal(int)
    prompter_mode_requested = pyqtSignal()
    screenshot_requested = pyqtSignal()
    clipboard_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    retry_requested = pyqtSignal()
    copy_requested = pyqtSignal(str, str)
    turn_reached = pyqtSignal(int)
    smart_toggled = pyqtSignal()
    voice_requested = pyqtSignal()
    web_toggled = pyqtSignal()
    scholar_toggled = pyqtSignal()
    follow_requested = pyqtSignal()
    prompter_switched = pyqtSignal()
    prompter_moved = pyqtSignal()
    add_screenshot_requested = pyqtSignal()
    watch_requested = pyqtSignal()
    cards_requested = pyqtSignal()
    run_requested = pyqtSignal(object, int)
    fix_requested = pyqtSignal(object, int)
    shown = pyqtSignal(bool)

    def __init__(self, ui: dict):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.ui = ui
        self.click_through = False
        self.prompting = False  # окно свёрнуто в полоску суфлёра
        self.smart = False      # следующий вопрос уйдёт умной модели
        self.web = False        # перед ответом искать в сети
        self.scholar = False    # перед ответом искать статьи
        self.watching = False   # экран снимается сам, когда меняется
        self._through_back = False  # вернуть клики сквозь окно, когда закроют панель суфлёра
        self._before = 0        # окно, где печатали до панели суфлёра
        self._home = None       # монитор, на котором было обычное окно
        self._glass = MAX_OPACITY
        self._look: tuple = ()  # для какого вида собран стиль
        self._limit = 440
        self._position = ""
        self._model = ""
        self.keys: dict[str, str] = {}  # действие → сочетание, для подсказок
        self._tips: dict = {}           # кнопка → подсказка и действие
        self._brevity = ""
        self._routing = False
        self._busy = False
        self._notice_timer = QTimer(self, singleShot=True)
        self._notice_timer.timeout.connect(self._show_model)
        self._fitting = False
        self._current = 0
        self.setWindowTitle(APP_NAME)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMinimumWidth(MIN_WIDTH)
        self._build()
        # Markdown перерисовывается не чаще ~15 раз в секунду, даже если текст идёт быстрее.
        self._render_timer = QTimer(self, singleShot=True, interval=RENDER)
        self._render_timer.timeout.connect(self._render_last)
        self._restore_geometry()
        self.apply_ui()

    # --- раскладка ---------------------------------------------------------

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)
        root.setSpacing(0)

        # Статус-бар. Микрофон и клики сквозь окно появляются, только пока включены.
        self.bar = bar = StatusBar()
        bar.double_clicked.connect(self.toggle_size)
        row = QHBoxLayout(bar)
        row.setContentsMargins(6, 3, 5, 3)
        row.setSpacing(1)
        self.dot = tool(self.listen_requested.emit)
        self.mic = tool(self.voice_requested.emit)
        self.eye = tool(self.watch_requested.emit)
        self._tip(self.eye, t("Экран снимается сам при изменении. Нажмите, чтобы выключить"))
        self.pointer = tool(self.click_through_requested.emit)
        self._tip(self.pointer, t("Клики проходят сквозь окно"), "click_through")
        self.model = ElidedLabel()
        self.model.setObjectName("model")
        # Подпись не перехватывает мышь, чтобы за неё тоже можно было тащить окно.
        self.model.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.size_button = tool(self.toggle_size)
        self.glass = tool(self._toggle_glass, t("Прозрачность (Ctrl + колесо мыши)"))
        self.more = tool(self._open_menu, t("Ещё"))
        self.cross = tool(self.hide)
        self._tip(self.cross, t("Скрыть"), "toggle")
        for widget in (self.dot, self.mic, self.eye, self.pointer):
            row.addWidget(widget)
        row.addWidget(self.model, 1)
        row.addWidget(self.glass)
        row.addWidget(self.size_button)
        row.addWidget(self.more)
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

        self.pins = Pins()
        self.pins.changed.connect(self._on_pins)
        root.addWidget(self.pins)

        # Лента разговора, под ней строка о том, что происходит прямо сейчас.
        self.chat = Chat(Welcome([
            ("camera", t("Вопрос по экрану"), self.screenshot_requested.emit),
            ("sound", t("Слушать звук"), self.listen_requested.emit),
            ("file", t("Разобрать буфер"), self.clipboard_requested.emit),
        ]))
        self.chat.copy_requested.connect(self.copy_requested)
        self.chat.retry_requested.connect(self.retry_requested)
        self.chat.turn_reached.connect(self._on_reached)
        self.chat.run_requested.connect(self.run_requested)
        self.chat.fix_requested.connect(self.fix_requested)
        self.chat.pin_requested.connect(self.pins.toggle)
        root.addWidget(self.chat, 1)
        self.live = ElidedLabel()
        self.live.setContentsMargins(14, 0, 8, 4)
        self.live.hide()
        root.addWidget(self.live)

        # Низ исчезает целиком, когда клики проходят сквозь окно.
        self.bottom = QWidget()
        around = QHBoxLayout(self.bottom)
        around.setContentsMargins(8, 0, 2, 6)
        around.setSpacing(0)
        around.addStretch(1)
        self.composer = QFrame(objectName="composer")
        self.composer.setMaximumWidth(COLUMN + 2 * PADDING)
        around.addWidget(self.composer, 100)
        around.addStretch(1)
        grip = ResizeGrip()
        grip.dragged.connect(self._resize_by_grip)
        around.addWidget(grip, 0, Qt.AlignmentFlag.AlignBottom)
        column = QVBoxLayout(self.composer)
        column.setContentsMargins(8, 6, 6, 6)
        column.setSpacing(4)
        self.input = QuestionField(t("Спросить…"))
        self.input.submitted.connect(self._submit)
        self.input.height_changed.connect(self._fit)
        column.addWidget(self.input)
        tools = QHBoxLayout()
        tools.setSpacing(2)
        self.camera = tool(self.screenshot_requested.emit)
        self._tip(self.camera, t("Вопрос по экрану"), "screenshot")
        tools.addWidget(self.camera)
        self.globe = tool(self.toggle_web)
        self.globe.setCheckable(True)
        tools.addWidget(self.globe)
        self.cap = tool(self.toggle_scholar)
        self.cap.setCheckable(True)
        tools.addWidget(self.cap)
        self.strip = tool(self.toggle_prompter)
        self._tip(self.strip, t("Суфлёр"), "prompter")
        tools.addWidget(self.strip)
        # Звезда видна, только пока умная модель включена; включают её в меню.
        self.star = tool(self._toggle_smart, t("Отвечает умная модель. Нажмите, чтобы выключить"))
        self.star.hide()
        tools.addWidget(self.star)
        # Что уйдёт вместе со следующим вопросом.
        self.attached = ElidedLabel()
        self.attached.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        tools.addWidget(self.attached, 1)
        self.send = tool(self._send_or_stop)
        self.send.setObjectName("send")
        self.send.setFixedSize(30, 28)
        tools.addWidget(self.send)
        column.addLayout(tools)
        root.addWidget(self.bottom)
        self.prompter = Prompter(self.ui["prompter_speed"])
        self.prompter.close_requested.connect(self.toggle_prompter)
        self.prompter.voice_requested.connect(self.voice_requested)
        self.prompter.mode_requested.connect(self.prompter_mode_requested)
        self.prompter.follow_requested.connect(self.follow_requested)
        self.prompter.listen_requested.connect(self.listen_requested)
        self.prompter.screenshot_requested.connect(self.screenshot_requested)
        self.prompter.ask_requested.connect(self.focus_input)
        self.prompter.asked.connect(self._ask)
        self.prompter.panel_moved.connect(self._on_panel_moved)
        self.prompter.panel_closed.connect(self._on_panel_closed)
        self.prompter.hide()
        root.addWidget(self.prompter, 1)
        self._listening = self._voice = False
        self.pointer.hide()
        self.eye.hide()
        self.set_listening(False)
        self.set_voice(False)
        self.set_web(False)
        self.set_scholar(False)

    def _tip(self, button, text: str, action: str = "") -> None:
        """Подсказка: название и сочетание, которое назначено сейчас."""
        self._tips[button] = text, action
        key = self.keys.get(action)
        button.setToolTip(f"{text} ({pretty(key)})" if key else text)
        button.setAccessibleName(text)

    def set_keys(self, keys: dict[str, str]) -> None:
        self.keys = keys
        for button, (text, action) in self._tips.items():
            self._tip(button, text, action)
        self.prompter.set_keys(keys)

    def build_menu(self) -> QMenu:
        """Действия, которые нужны реже."""
        menu = QMenu(self)
        menu.setStyleSheet(theme.menu_qss())
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        def add(text: str, slot, action: str = "", on: bool | None = None):
            key = self.keys.get(action)
            item = menu.addAction(f"{text}\t{pretty(key)}" if key else text, slot)
            if on is not None:
                item.setCheckable(True)
                item.setChecked(on)
            return item

        add(t("Новый разговор"), self.clear_requested.emit)
        menu.addSeparator()
        menu.addAction(t("Длина ответа")).setEnabled(False)
        lengths = QActionGroup(menu)
        for value, (title, _) in BREVITY.items():
            item = add(t(title), lambda v=value: self.brevity_selected.emit(v), "", value == self._brevity)
            lengths.addAction(item)
        menu.addSeparator()
        if self._routing:
            add(t("Отвечать умной моделью"), self._toggle_smart, "", self.smart)
        add(t("Управлять голосом"), self.voice_requested.emit, "voice", self._voice)
        add(t("Авто-снимок при изменении"), self.watch_requested.emit, "", self.watching)
        add(t("Клики сквозь окно"), self.click_through_requested.emit, "click_through", self.click_through)
        menu.addSeparator()
        add(t("Добавить снимок"), self.add_screenshot_requested.emit, "add_screenshot")
        add(t("Разобрать буфер"), self.clipboard_requested.emit, "ask_clipboard")
        add(t("Экспорт в Anki (.csv)"), self.cards_requested.emit).setEnabled(bool(self.chat.turns))
        menu.addSeparator()
        add(t("Открыть {0}", APP_NAME), self.settings_requested.emit)
        return menu

    def _open_menu(self) -> None:
        menu = self.build_menu()
        corner = self.more.mapToGlobal(QPoint(self.more.width(), self.more.height() + 4))
        menu.popup(corner - QPoint(menu.sizeHint().width(), 0))

    def _toggle_smart(self) -> None:
        self.set_smart(not self.smart)
        self.smart_toggled.emit()

    def set_smart(self, on: bool) -> None:
        self.smart = on
        self.star.setVisible(on)
        self._paint_icons()

    def toggle_web(self) -> None:
        self.set_web(not self.web)
        self.web_toggled.emit()

    def set_web(self, on: bool) -> None:
        self.web = on
        self.globe.setChecked(on)
        self._tip(self.globe, t("Поиск в сети включён") if on else t("Поиск в сети"), "web")
        self._paint_icons()

    def toggle_scholar(self) -> None:
        self.set_scholar(not self.scholar)
        self.scholar_toggled.emit()

    def set_scholar(self, on: bool) -> None:
        self.scholar = on
        self.cap.setChecked(on)
        self._tip(self.cap, t("Научный поиск включён") if on else t("Научный поиск"), "scholar")
        self._paint_icons()

    def set_watching(self, on: bool) -> None:
        self.watching = on
        self.eye.setVisible(on)
        self._paint_icons()
        self._refresh_status()

    def _on_pins(self) -> None:
        pinned = self.pins.turns()
        for view in self.chat.turns:
            view.set_pinned(any(view.turn is turn for turn in pinned))
        self.pins.setVisible(bool(pinned) and not self.prompting)
        self.layout().activate()
        self._fit()

    def set_routing(self, enabled: bool) -> None:
        """Без автовыбора модель одна, и переключать нечего."""
        self._routing = enabled
        if not enabled and self.smart:
            self.set_smart(False)

    def set_brevity(self, value: str) -> None:
        self._brevity = value

    def set_attached(self, text: str) -> None:
        self.attached.set_full_text(text)

    # --- вид ---------------------------------------------------------------

    def apply_ui(self) -> None:
        masked = self.ui["masked"]
        size = int(self.ui["font_size"])
        if masked:
            size = max(7, size - 3)
        if (masked, size) != self._look:  # пересборка стиля подвешивает окно на сотни миллисекунд
            self._look = masked, size
            self.setStyleSheet(theme.overlay_qss(masked, size))
            font = QFont()
            font.setFamilies(theme.SANS)
            font.setPointSize(size)
            self.chat.renderer.masked = masked
            self.chat.renderer.code_size = max(7, size - 2)
            self.chat.set_look(font, theme.answer_css(size, masked), masked)
            self.pins.set_look(font, theme.answer_css(size, masked), masked, max(7, size - 2))
        self._paint_icons()
        self.set_opacity(self.ui["opacity"])
        self.prompter.renderer.masked = masked
        HoverButton.animated = not self.ui["low_end"]
        self.prompter.configure(self.ui)
        self.input.fit()
        self._fit()
        self._keep_place()
        if self.prompting:
            self._place_prompter()

    def _paint_icons(self) -> None:
        c = theme.COLOR
        idle = c["masked-text"] if self.ui["masked"] else c["text-muted"]
        self.glass.setIcon(theme.icon("opacity", idle))
        self.more.setIcon(theme.icon("more", idle))
        self.cross.setIcon(theme.icon("close", idle))
        big = self.ui["expanded"]
        self.pins.set_big(big)
        self.size_button.setIcon(theme.icon("shrink" if big else "expand", idle))
        self._tip(self.size_button, t("Маленькое окно") if big else t("Большое окно"), "expand")
        self.camera.setIcon(theme.icon("camera", idle))
        self.strip.setIcon(theme.icon("prompter", idle))
        self.star.setIcon(theme.icon("star", c["accent"], True))
        self.globe.setIcon(theme.icon("globe", c["accent"] if self.web else idle))
        self.cap.setIcon(theme.icon("scholar", c["accent"] if self.scholar else idle))
        self.prompter.look(self.ui["masked"], idle)
        self.chat.welcome.paint_icons(idle)
        self.send.setIcon(theme.icon(
            "stop" if self._busy else "send", idle if self.ui["masked"] else c["bg"], True
        ))
        self.send.setToolTip(t("Остановить ответ") if self._busy else t("Отправить"))
        self.dot.setIcon(
            theme.icon("sound", c["listening"] if self._listening else idle)
        )
        self.mic.setIcon(theme.icon("mic", c["listening"]))
        self.eye.setIcon(theme.icon("watch", c["listening"]))
        self.pointer.setIcon(theme.icon("pointer", c["warning"], True))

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
        # Полоска суфлёра прозрачнее обычного окна: под ней видно собеседника.
        share = self._glass / 100 * (0.8 if self.prompting else 1)
        base.setAlpha(round(255 * share))
        if self.prompting and self.prompter.bare:
            self._paint_backing(painter, base)
            return
        painter.setBrush(base)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(area, 12, 12)
        if self.ui["masked"] or self.ui["low_end"]:
            return
        # Лёгкий блик сверху и тонкая рамка создают ощущение стекла без размытия.
        sheen = QLinearGradient(area.topLeft(), area.bottomLeft())
        sheen.setColorAt(0, QColor(255, 255, 255, 16))
        sheen.setColorAt(min(1.0, 70 / area.height()), QColor(255, 255, 255, 0))
        painter.setBrush(sheen)
        painter.setPen(QPen(QColor(255, 255, 255, 34), 1))
        painter.drawRoundedRect(area, 12, 12)

    def _paint_backing(self, painter: QPainter, base: QColor) -> None:
        """Мягкая тень только под колонкой суфлёра. Вокруг неё видно экран, клики проходят."""
        base.setAlpha(max(base.alpha(), 150))  # светлые буквы должны читаться и на белом
        clear = QColor(base)
        clear.setAlpha(0)
        area = self.prompter.backing().translated(QPointF(self.prompter.pos()))
        edge = SOFT / area.width()
        soft = QLinearGradient(area.topLeft(), area.topRight())
        for place, tone in ((0, clear), (edge, base), (1 - edge, base), (1, clear)):
            soft.setColorAt(place, tone)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(soft)
        painter.drawRoundedRect(area, 12, 12)

    def set_click_through(self, enabled: bool) -> None:
        self.click_through = enabled
        self._through_back = False
        if enabled:
            self.prompter.close_panel()
        winapi.set_click_through(int(self.winId()), enabled)
        if enabled:
            # Иначе нажатия продолжали бы уходить в спрятанное поле ввода.
            winapi.release_focus(int(self.winId()))
        self.bottom.setVisible(not enabled and not self.prompting)
        self.pointer.setVisible(enabled)
        if enabled:
            self.glass_row.hide()
        self._paint_icons()
        self._fit()

    def set_listening(self, active: bool) -> None:
        self._listening = active
        self._tip(self.dot, t("Не слушать звук") if active else t("Слушать звук"), "listen")
        self.prompter.set_listening(active)
        self._paint_icons()
        self._refresh_status()

    def set_voice(self, active: bool) -> None:
        """Пока микрофон включён, его значок виден в любом размере окна."""
        self._voice = active
        self._tip(self.mic, t("Выключить управление голосом"), "voice")
        self.mic.setVisible(active)
        self.prompter.set_voice(active)
        self._paint_icons()
        self._refresh_status()

    def set_model(self, name: str, role: str = "") -> None:
        """Коротко, кто отвечает. Полное имя стоит под самим ответом."""
        self._model = short_name(name)
        if role == "fallback":
            self._model = t("резервная {0}", self._model)
        self.prompter.set_label(self._model)
        self._show_model()

    def set_position(self, text: str) -> None:
        self._position = text
        self._refresh_status()

    def _refresh_status(self) -> None:
        if not self._notice_timer.isActive():
            self._show_model()

    def _mode(self) -> str:
        """Чем программа занята, обычными словами."""
        if self._busy:
            return t("Отвечаю")
        if self._voice:
            return t("Жду команду голосом")
        if self._listening:
            return t("Слушаю разговор")
        return t("Слежу за экраном") if self.watching else t("Готов")

    def _show_model(self) -> None:
        parts = [self._mode(), self._model or t("модель не выбрана"), self._position]
        text = "  ·  ".join(part for part in parts if part)
        self.model.set_full_text(text)
        self.bar.setToolTip(text)  # в малом окне строка не помещается целиком

    def notice(self, text: str, msec: int = 1500) -> None:
        """Короткое сообщение на месте имени модели."""
        self.model.set_full_text(text)
        self._notice_timer.start(msec)
        if self.prompting:
            self.prompter.notice(text)

    # --- содержимое --------------------------------------------------------

    def reset(self) -> None:
        """Новый разговор."""
        self._current = 0
        self._set_busy(False)
        self._position = ""
        self.pins.clear()
        self.chat.reset()
        self._show_model()
        self._fit()
        self._feed_prompter()

    def add_turn(self, turn, follow: bool) -> None:
        """Новый вопрос. follow — перейти к нему, иначе пользователь дочитывает старый ответ."""
        self._set_busy(True)
        self.chat.add(turn)
        if follow:
            self.go_to(len(self.chat.turns) - 1)

    def remove_last(self) -> None:
        self.chat.remove_last()
        self._current = min(self._current, max(0, len(self.chat.turns) - 1))

    def go_to(self, index: int) -> None:
        self._current = index
        self._fit()
        self._keep_place()
        self._feed_prompter()

    def _on_reached(self, index: int) -> None:
        if self.prompting:
            return  # лента спрятана: её прокрутку вызвал не пользователь
        self._current = index
        self.turn_reached.emit(index)

    def refresh_answer(self) -> None:
        """Ответ дополнился. Рисуем не на каждое слово."""
        if not self._render_timer.isActive():
            self._render_timer.start()

    def end_answer(self) -> None:
        self._set_busy(False)
        self._render_last()

    def show_error(self, text: str) -> None:
        """Ошибка, которая не относится к ответу модели."""
        self.chat.show_note(text)
        self._fit()
        self.chat.to_end()
        self._feed_prompter()

    def show_run(self, turn) -> None:
        """Проверка кода началась или закончилась."""
        if self.chat.refresh(turn):
            self._fit()

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self._paint_icons()
        self._refresh_status()

    def current_answer(self) -> str:
        return self.chat.turns[self._current].turn.answer if self.chat.turns else ""

    def code_blocks(self) -> list[str]:
        return code_blocks(self.current_answer())

    def set_live(self, text: str) -> None:
        """Строка о том, что происходит сейчас и ещё не попало в ответ."""
        if text == self.live.full_text():
            return
        self.live.set_full_text(text)
        self.live.setVisible(bool(text) and not self.prompting)
        self._fit()

    def scroll(self, direction: int) -> None:
        if self.prompting:
            self.prompter.script.rewind(direction)
            return
        self.chat.page(direction)

    def nudge(self, dx: int, dy: int) -> None:
        """Сдвигает окно с клавиатуры, не выпуская его за край монитора."""
        if self.prompting:  # полоску ставят под камеру точнее, и место запоминается
            low, high = PROMPTER_SHIFT
            self.ui["prompter_shift"] = max(low, min(high, self.ui["prompter_shift"] + dx // 3))
            low, high = PROMPTER_TOP
            self.ui["prompter_top"] = max(low, min(high, self.ui["prompter_top"] + dy // 3))
            self._place_prompter()
            self.prompter_moved.emit()
            return
        screen = QGuiApplication.screenAt(self.geometry().center()) or self.screen()
        area = screen.availableGeometry()
        x = max(area.left(), min(area.right() - self.width() + 1, self.x() + dx))
        y = max(area.top(), min(area.bottom() - 60, self.y() + dy))
        self.move(x, y)
        self._fit()

    def focus_input(self) -> None:
        if self.prompting:
            self._type_in_prompter()
            return
        if self.click_through:
            self.set_click_through(False)
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()

    def _type_in_prompter(self) -> None:
        """Вопрос печатают прямо в суфлёре, обычное окно не нужно."""
        if winapi.foreground() != int(self.winId()):
            self._before = winapi.foreground()
        through = self.click_through or self._through_back
        if self.click_through:
            self.set_click_through(False)
        self._through_back = through
        self.show()
        self.prompter.open_panel()
        self.raise_()
        self.activateWindow()
        self.prompter.panel.field.setFocus()

    def _on_panel_moved(self) -> None:
        if self.prompting:
            self._place_prompter()
            self.update()

    def _on_panel_closed(self) -> None:
        """Возвращает чтение: клики сквозь окно и клавиатуру той программе, где печатали."""
        before, self._before = self._before, 0
        mine = winapi.foreground() == int(self.winId())
        if self._through_back:
            self.set_click_through(True)
        elif mine and self.prompting:
            self.prompter.setFocus()  # работает пробел
        if before and mine:
            winapi.give_focus(before)

    def _render_last(self) -> None:
        self._render_timer.stop()
        if not self.chat.turns:
            return
        started = time.perf_counter()
        view = self.chat.turns[-1]
        view.busy = self._busy
        view.render()
        self._feed_prompter()
        self.chat.relayout()  # читают с начала, поэтому лента не прыгает вслед за текстом
        self._fit()
        # Длинный ответ рисуется дольше: обновляем реже, чтобы окно не подвисало.
        spent = int((time.perf_counter() - started) * 1000)
        least = LITE_RENDER if self.ui["low_end"] else RENDER
        self._render_timer.setInterval(max(least, min(1500, spent * 5)))

    def _send_or_stop(self) -> None:
        if self._busy:
            self.stop_requested.emit()
        else:
            self._submit()

    def _submit(self) -> None:
        text = self.input.toPlainText().strip()
        if text:
            self.input.clear()
        self._ask(text)

    def _ask(self, text: str) -> None:
        """Пустой вопрос отвечает на услышанное или отправляет накопленные снимки."""
        if text:
            self.asked.emit(text)
        else:
            self.answer_heard_requested.emit()

    # --- размер и положение ------------------------------------------------

    def _fit(self) -> None:
        """Малое окно подгоняет высоту под текущий ответ. Пока ответ идёт, оно только растёт."""
        if self._fitting or self.prompting or self.ui["expanded"]:
            return
        self._fitting = True
        try:
            wanted = 2 + self.bar.sizeHint().height() + self.chat.natural_height(self._current)
            for part in (self.glass_row, self.pins, self.live, self.bottom):
                if not part.isHidden():
                    wanted += part.sizeHint().height()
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
        if self.ui["expanded"]:
            self.resize(size.expandedTo(BIG_MIN))
            return
        self._limit = max(MIN_LIMIT, size.height())
        self.resize(max(MIN_WIDTH, size.width()), self.height())
        self._fit()

    def toggle_size(self) -> None:
        """Большое окно ↔ малое. У каждого своё место и размер."""
        if self.prompting:
            self.toggle_prompter()
            return
        self.save_geometry()
        self.ui["expanded"] = not self.ui["expanded"]
        self._restore_geometry()
        self._paint_icons()
        self._fit()
        self._keep_place()

    # --- суфлёр ------------------------------------------------------------

    def toggle_prompter(self) -> None:
        """Обычное окно ↔ полоска. Ответ и его поток не трогаем: меняется только показ."""
        current = self._current
        if not self.prompting:
            self.save_geometry()
            self._home = QGuiApplication.screenAt(self.geometry().center()) or self.screen()
            self.prompting = True
            for part in (self.bar, self.glass_row, self.pins, self.chat, self.live, self.bottom):
                part.hide()
            self.prompter.show()
            self._feed_prompter()
            self._place_prompter()
            self.prompter.check_mouse()
            self.prompter.setFocus()
            self.prompter_switched.emit()
            return
        self._before = 0  # печатать будут уже здесь
        self.prompter.hide()
        self.bar.show()
        self.chat.show()
        self.pins.setVisible(bool(self.pins.cards))
        self.live.setVisible(bool(self.live.full_text()))
        self.bottom.setVisible(not self.click_through)
        self.layout().activate()
        self._restore_geometry()
        self.layout().activate()
        self.prompting = False
        self._current = current
        self._fit()
        self._keep_place()
        self.input.setFocus()
        self.update()
        self.prompter_switched.emit()

    def _place_prompter(self) -> None:
        """Вверху монитора из профиля или того, на котором было окно: там камера."""
        screens = {s.name(): s for s in QGuiApplication.screens()}
        home = self._home if self._home in screens.values() else self.screen()
        screen = screens.get(self.ui["prompter_monitor"]) or home
        area = screen.availableGeometry()
        column = self.ui["prompter_column"]
        width = min(column + MARGINS if column else int(self.ui["prompter_width"]), area.width())
        height = round(self.ui["prompter_height"] * (LARGE if self.ui["prompter_large"] else 1))
        self.prompter.set_strip_height(height - 2)  # рамка окна: по точке сверху и снизу
        full = height + self.prompter.extra
        self.layout().activate()  # иначе спрятанные части не дадут окну сжаться
        middle = screen.geometry().left() + (screen.geometry().width() - width) // 2
        self.setGeometry(
            max(area.left(), min(area.right() + 1 - width, middle + self.ui["prompter_shift"])),
            area.top() + min(self.ui["prompter_top"], area.height() - full), width, full,
        )

    def _feed_prompter(self) -> None:
        if not self.prompting:
            return
        if self.chat.note.text():
            self.prompter.show_note(self.chat.note.text())
        elif self.chat.turns:
            self.prompter.show_turn(self.chat.turns[self._current].turn)
        else:
            self.prompter.show_note(t("Здесь появится ответ"))

    def _keep_place(self) -> None:
        """После смены размера или вида на экране остаётся тот же ответ."""
        if self.chat.turns and not self.prompting:
            self.layout().activate()  # иначе лента ещё старой высоты
            self.chat.relayout()
            self.chat.go_to(self._current)

    def _restore_geometry(self) -> None:
        """Ставит окно на сохранённое место, если этот монитор ещё подключён."""
        big = self.ui["expanded"]
        saved = self.ui["big_geometry" if big else "geometry"]
        if len(saved) == 4:
            x, y, width, height = saved
            # Статус-бар должен остаться доступным.
            bar = QRect(x, y, width, 28)
            if any(s.availableGeometry().intersects(bar) for s in QGuiApplication.screens()):
                if big:
                    self.setGeometry(QRect(QPoint(x, y), QSize(width, height).expandedTo(BIG_MIN)))
                else:
                    self._limit = max(MIN_LIMIT, height)
                    self.setGeometry(x, y, max(MIN_WIDTH, width), MIN_LIMIT)
                return
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        if big:
            size = QSize(min(1040, area.width() * 7 // 10), min(860, area.height() * 8 // 10))
            place = QRect(QPoint(), size.expandedTo(BIG_MIN).boundedTo(area.size()))
            place.moveCenter(area.center())
            self.setGeometry(place)
        else:
            self.setGeometry(area.right() - 450, area.top() + 48, 420, MIN_LIMIT)

    def save_geometry(self) -> None:
        if self.prompting:
            return  # место обычного окна запомнено при входе в суфлёр
        if self.ui["expanded"]:
            self.ui["big_geometry"] = [self.x(), self.y(), self.width(), self.height()]
        else:
            self.ui["geometry"] = [self.x(), self.y(), self.width(), self._limit]

    def showEvent(self, event):
        super().showEvent(event)
        self.shown.emit(True)
        self._fit()
        if self.prompting:
            self.prompter_switched.emit()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.shown.emit(False)
        if self.prompting:
            self.prompter_switched.emit()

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
            if not event.isAutoRepeat():
                self.hide()
        else:
            super().keyPressEvent(event)
