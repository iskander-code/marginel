"""Главное окно: боковая панель и экраны."""
from __future__ import annotations

from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QButtonGroup, QHBoxLayout, QSizeGrip, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

from core.config import APP_NAME, Config
from core.history import HistoryStore
from core.i18n import t
from ui import theme
from ui.overlay import MAX_OPACITY, MIN_OPACITY
from ui.pages.customize import CustomizePage
from ui.pages.help import HelpPage
from ui.pages.history import HistoryPage
from ui.pages.home import HomePage
from ui.widgets import Button, NavButton, label

SIDEBAR = 96
RADIUS = 14


class TitleBar(QWidget):
    """Пустая полоса сверху: за неё перетаскивается окно."""

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()


class Launcher(QWidget):
    quit_requested = pyqtSignal()
    home_shown = pyqtSignal()
    update_requested = pyqtSignal()

    def __init__(self, config: Config, store: HistoryStore):
        # Tool: окна нет на панели задач и в Alt+Tab. Вернуть его можно значком в трее.
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setWindowTitle(APP_NAME)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(theme.launcher_qss())
        self.home = HomePage(config)
        self.customize = CustomizePage(config)
        self.history = HistoryPage(store)
        self.help = HelpPage(config)
        self._pages = (
            ("home", t("Главная"), self.home),
            ("settings", t("Настройка"), self.customize),
            ("history", t("История"), self.history),
            ("help", t("Помощь"), self.help),
        )

        root = QHBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)
        root.setSpacing(0)
        side = QVBoxLayout()
        side.setContentsMargins(10, 12, 10, 12)
        side.setSpacing(6)
        brand = label(APP_NAME, "brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side.addWidget(brand)
        side.addSpacing(10)
        self._nav = QButtonGroup(self)
        self.stack = QStackedWidget()
        for index, (icon, title, page) in enumerate(self._pages):
            button = NavButton(icon, title)
            self._nav.addButton(button, index)
            side.addWidget(button)
            self.stack.addWidget(page)
        self._nav.idClicked.connect(self._open_index)
        side.addStretch(1)
        leave = NavButton("exit", t("Выход"))
        leave.setCheckable(False)
        leave.clicked.connect(self.quit_requested)
        side.addWidget(leave)
        root.addLayout(side)

        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        bar = TitleBar()
        row = QHBoxLayout(bar)
        row.setContentsMargins(32, 10, 10, 2)
        row.addStretch(1)
        close = QToolButton(toolTip=t("Скрыть. Программа останется в трее"))
        close.setIcon(theme.icon("close", theme.COLOR["text-muted"]))
        close.setIconSize(QSize(18, 18))
        close.setStyleSheet(
            "QToolButton { border: none; border-radius: 8px; padding: 5px; }"
            f"QToolButton:hover {{ background: {theme.COLOR['surface-hover']}; }}"
        )
        close.clicked.connect(self.hide)
        row.addWidget(close)
        main.addWidget(bar)
        self.notice = label("", "notice", True)
        self.notice.hide()
        holder = QHBoxLayout()
        holder.setContentsMargins(32, 0, 32, 6)
        holder.addWidget(self.notice)
        main.addLayout(holder)
        self.update_bar = QWidget()
        line = QHBoxLayout(self.update_bar)
        line.setContentsMargins(32, 0, 32, 8)
        self.update_text = label("", "muted")
        self.update_button = Button(t("Обновить"))
        self.update_button.clicked.connect(self.update_requested)
        line.addWidget(self.update_text, 1)
        line.addWidget(self.update_button)
        self.update_bar.hide()
        main.addWidget(self.update_bar)
        # Сообщение с действием: сделать карточки, открыть папку.
        self.offer_bar = QWidget()
        line = QHBoxLayout(self.offer_bar)
        line.setContentsMargins(32, 0, 32, 8)
        self.offer_text = label("", "muted", True)
        self.offer_button = Button("")
        self.offer_button.clicked.connect(self._take_offer)
        self._offer, self._offer_stays = None, False
        line.addWidget(self.offer_text, 1)
        line.addWidget(self.offer_button)
        self.offer_bar.hide()
        main.addWidget(self.offer_bar)
        main.addWidget(self.stack, 1)
        grip = QSizeGrip(self)
        grip.setFixedSize(14, 14)
        main.addWidget(grip, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        root.addLayout(main, 1)

        self.history.message.connect(self.show_notice)
        self.home.setup_requested.connect(lambda section: self.open("settings", section))
        self.setMinimumSize(760, 560)
        self.resize(880, 780)
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(self.size().boundedTo(area.size()))
        self.move(area.center() - self.rect().center())
        self._nav.button(0).setChecked(True)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        shape = QPainterPath()
        shape.addRoundedRect(area, RADIUS, RADIUS)
        painter.fillPath(shape, QColor(theme.COLOR["bg"]))
        painter.save()
        painter.setClipPath(shape)
        painter.fillRect(QRectF(0, 0, SIDEBAR + 1, self.height()), QColor(theme.COLOR["sidebar"]))
        painter.setPen(QPen(QColor(theme.COLOR["border"]), 1))
        painter.drawLine(SIDEBAR + 1, 0, SIDEBAR + 1, self.height())
        painter.restore()
        painter.setPen(QPen(QColor(theme.COLOR["border-strong"]), 1))
        painter.drawPath(shape)

    def set_opacity(self, percent: int) -> None:
        """Прозрачность та же, что у оверлея, но настройки остаются читаемыми."""
        self.setWindowOpacity(0.4 + 0.6 * (percent - MIN_OPACITY) / (MAX_OPACITY - MIN_OPACITY))

    # --- навигация ---------------------------------------------------------

    def open(self, name: str, section: str = "") -> None:
        index = [page[0] for page in self._pages].index(name)
        self._nav.button(index).setChecked(True)
        self._open_index(index)
        if name == "settings":
            self.customize.reveal(section)

    def _open_index(self, index: int) -> None:
        self.customize.flush()
        self.notice.hide()
        if not self._offer_stays:
            self.offer("")
        self.stack.setCurrentIndex(index)
        if index == 0:
            self.home_shown.emit()

    def show_notice(self, text: str) -> None:
        self.notice.setText(text)
        self.notice.setVisible(bool(text))

    def offer(self, text: str, button: str = "", action=None, stays: bool = False) -> None:
        """Строка с кнопкой. Без текста прячется. stays — не пропадает при переходе на другую страницу."""
        self._offer_stays = stays
        self.offer_text.setText(text)
        self.offer_button.setText(button)
        self.offer_button.setVisible(bool(button))
        self._offer = action
        self.offer_bar.setVisible(bool(text))

    def _take_offer(self) -> None:
        if self._offer:
            self._offer()

    def offer_update(self, version: str) -> None:
        self.update_text.setText(
            t("Готова версия {0}. Программа закроется и через несколько секунд откроется снова.", version)
        )
        self.update_bar.show()

    def present(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def showEvent(self, event):
        super().showEvent(event)
        if self.stack.currentIndex() == 0:
            self.home_shown.emit()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.customize.flush()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)
