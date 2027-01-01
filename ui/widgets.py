"""Общие элементы лаунчера: кнопки с плавным наведением, карточки, поле сочетания клавиш."""
from __future__ import annotations

from PyQt6.QtCore import QEvent, QPointF, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QAbstractButton, QCheckBox, QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QScrollArea, QSizePolicy, QStyle, QStyleOptionButton, QToolButton, QVBoxLayout, QWidget,
)

from core.hotkeys import KEYS
from core.i18n import t
from ui import theme

C = theme.COLOR


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    result = QLabel(text, objectName=name, wordWrap=wrap)
    result.setTextFormat(Qt.TextFormat.PlainText)
    return result


class HoverButton(QAbstractButton):
    """Основа: `self.hover` плавно меняется от 0 до 1 за 130 мс."""

    def __init__(self, text: str = ""):
        super().__init__()
        self.setText(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hover = 0.0
        self._fade = QVariantAnimation(self, duration=130)
        self._fade.valueChanged.connect(self._on_fade)

    def _on_fade(self, value: float) -> None:
        self.hover = value
        self.update()

    animated = True  # режим экономии выключает плавность у всех кнопок сразу

    def _fade_to(self, value: float) -> None:
        self._fade.stop()
        if not self.animated:
            self._on_fade(value)
            return
        self._fade.setStartValue(self.hover)
        self._fade.setEndValue(value)
        self._fade.start()

    def enterEvent(self, event):
        self._fade_to(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._fade_to(0.0)
        super().leaveEvent(event)

    def box(self) -> QRectF:
        return QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

    def painter(self) -> QPainter:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        return painter

    def keyboard_focus(self) -> bool:
        return self.hasFocus() and self._by_keyboard

    _by_keyboard = False

    def focusInEvent(self, event):
        self._by_keyboard = event.reason() in (
            Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
        )
        super().focusInEvent(event)

    def ui_font(self, pixels: int, bold: bool = False) -> QFont:
        font = QFont()
        font.setFamilies(theme.SANS)
        font.setPixelSize(pixels)
        font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
        return font


class Button(HoverButton):
    """kind: primary — главное действие, plain — обычное, danger — удаление."""

    def __init__(self, text: str, kind: str = "plain", height: int = 34):
        super().__init__(text)
        self.kind = kind
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def _font(self) -> QFont:
        return self.ui_font((16 if self.height() > 50 else 14) if self.kind == "primary" else 13, self.kind == "primary")

    def sizeHint(self) -> QSize:
        width = QFontMetrics(self._font()).horizontalAdvance(self.text())
        return QSize(width + (48 if self.kind == "primary" else 30), self.height())

    def setText(self, text: str) -> None:
        super().setText(text)
        self.updateGeometry()

    def paintEvent(self, _event):
        p = self.painter()
        if self.kind == "primary":
            fill, line = theme.mix(C["accent"], C["accent-hover"], self.hover), None
            text = C["bg"]
        else:
            fill = theme.mix(C["surface"], C["surface-hover"], self.hover)
            line = theme.mix(C["border-strong"], C["border-input"], self.hover)
            text = C["danger"] if self.kind == "danger" else C["text"]
        if not self.isEnabled():
            fill, line, text = C["surface"], C["border"], C["border-input"]
        if self.keyboard_focus():
            line = C["text"]
        p.setBrush(QColor(fill))
        p.setPen(QPen(QColor(line), 1) if line else Qt.PenStyle.NoPen)
        radius = 12 if self.kind == "primary" else 8
        p.drawRoundedRect(self.box(), radius, radius)
        p.setPen(QColor(text))
        p.setFont(self._font())
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())


class NavButton(HoverButton):
    """Пункт боковой панели: значок и подпись под ним."""

    def __init__(self, name: str, text: str):
        super().__init__(text)
        self._icon = name
        self.setCheckable(True)
        self.setFixedSize(76, 58)

    def paintEvent(self, _event):
        p = self.painter()
        if self.isChecked():
            back = QColor(C["accent-soft"])
        else:
            back = theme.mix(C["sidebar"], C["surface"], self.hover)
        p.setBrush(back)
        p.setPen(QPen(QColor(C["accent"]), 1)
                 if self.keyboard_focus() else Qt.PenStyle.NoPen)
        p.drawRoundedRect(self.box(), 10, 10)
        tint = (
            QColor(C["accent"])
            if self.isChecked()
            else theme.mix(C["text-muted"], C["text"], self.hover)
        )
        p.save()
        p.translate(self.width() / 2 - 10, 9)
        p.scale(1.25, 1.25)
        theme.draw_icon(p, self._icon, tint)
        p.restore()
        p.setPen(tint)
        p.setFont(self.ui_font(11))
        p.drawText(QRect(0, 34, self.width(), 18), Qt.AlignmentFlag.AlignCenter, self.text())


class Segments(QWidget):
    """Выбор одного из нескольких коротких вариантов."""

    selected = pyqtSignal(str)

    def __init__(self, options: dict[str, str]):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self._buttons: dict[str, Segment] = {}
        for value, text in options.items():
            button = Segment(text)
            button.clicked.connect(lambda _checked, v=value: self._pick(v))
            self._buttons[value] = button
            row.addWidget(button, 1)

    def _pick(self, value: str) -> None:
        self.select(value)
        self.selected.emit(value)

    def select(self, value: str) -> None:
        for key, button in self._buttons.items():
            button.setChecked(key == value)


class Segment(HoverButton):
    def __init__(self, text: str):
        super().__init__(text)
        self.setCheckable(True)
        self.setFixedHeight(34)
        self.setMinimumWidth(84)

    def paintEvent(self, _event):
        p = self.painter()
        on = self.isChecked()
        p.setBrush(
            QColor(C["accent-soft"]) if on else theme.mix(C["bg"], C["surface-hover"], self.hover)
        )
        line = C["accent"] if on or self.keyboard_focus() else C["border-strong"]
        p.setPen(QPen(QColor(line), 2 if self.keyboard_focus() else 1))
        p.drawRoundedRect(self.box(), 8, 8)
        p.setPen(QColor(C["accent"] if on else C["text"]))
        p.setFont(self.ui_font(13))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())


class Tile(HoverButton):
    """Переключатель со значком: название и под ним, что сейчас. Вся плитка нажимается."""

    def __init__(self, icon: str, text: str):
        super().__init__(text)
        self._icon, self._note = icon, ""
        self.setCheckable(True)
        self.setFixedHeight(58)
        self.setMinimumWidth(120)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_note(self, text: str) -> None:
        self._note = text
        self.setAccessibleDescription(text)
        self.update()

    def note(self) -> str:
        return self._note

    def sizeHint(self) -> QSize:
        return QSize(150, 58)

    def paintEvent(self, _event):
        p = self.painter()
        on = self.isChecked()
        p.setBrush(QColor(C["accent-soft"]) if on else theme.mix(C["surface"], C["surface-hover"], self.hover))
        strong = self.keyboard_focus()
        p.setPen(QPen(QColor(C["accent"] if on or strong else C["border-strong"]), 2 if strong else 1))
        p.drawRoundedRect(self.box(), 12, 12)
        tint = C["accent"] if on else C["text-muted"]
        p.save()
        p.translate(12, self.height() / 2 - 10)
        p.scale(1.25, 1.25)
        theme.draw_icon(p, self._icon, tint)
        p.restore()
        width = self.width() - 46
        for text, size, color, y in (
            (self.text(), 13, C["text"], 11), (self._note, 12, tint, 29),
        ):
            p.setPen(QColor(color if self.isEnabled() else C["text-muted"]))
            p.setFont(self.ui_font(size, size == 13))
            text = p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, width)
            p.drawText(QRect(40, y, width, 18), Qt.AlignmentFlag.AlignVCenter, text)


class TabButton(HoverButton):
    """Вкладка настройки: значок и название в строку."""

    def __init__(self, icon: str, text: str):
        super().__init__(text)
        self._icon = icon
        self.setCheckable(True)
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        return QSize(QFontMetrics(self.ui_font(13, True)).horizontalAdvance(self.text()) + 48, 36)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, _event):
        p = self.painter()
        on = self.isChecked()
        p.setBrush(QColor(C["accent-soft"]) if on else theme.mix(C["surface"], C["surface-hover"], self.hover))
        p.setPen(QPen(QColor(C["accent"] if on or self.keyboard_focus() else C["border"]), 1))
        p.drawRoundedRect(self.box(), 8, 8)
        tint = QColor(C["accent"]) if on else theme.mix(C["text-muted"], C["text"], self.hover)
        p.save()
        p.translate(12, 10)
        theme.draw_icon(p, self._icon, tint)
        p.restore()
        p.setPen(tint if on else QColor(C["text"]))
        p.setFont(self.ui_font(13, on))
        p.drawText(self.rect().adjusted(36, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter, self.text())


class DropZone(HoverButton):
    """Сюда перетаскивают файлы; щелчок открывает выбор."""

    dropped = pyqtSignal(list)

    def __init__(self, text: str, note: str):
        super().__init__(text)
        self._note, self._over = note, False
        self.setAcceptDrops(True)
        self.setAccessibleDescription(note)
        self.setFixedHeight(72)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            self._over = True
            self.update()
            event.acceptProposedAction()

    def dragLeaveEvent(self, _event):
        self._over = False
        self.update()

    def dropEvent(self, event):
        self._over = False
        self.update()
        event.acceptProposedAction()
        self.dropped.emit([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()])

    def paintEvent(self, _event):
        p = self.painter()
        p.setBrush(QColor(C["accent-soft"]) if self._over else theme.mix(C["bg"], C["surface-hover"], self.hover))
        pen = QPen(QColor(C["accent"] if self._over or self.keyboard_focus() else C["border-input"]), 1)
        pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.drawRoundedRect(self.box(), 8, 8)
        p.save()
        p.translate(18, self.height() / 2 - 12)
        p.scale(1.5, 1.5)
        theme.draw_icon(p, "upload", C["accent"])
        p.restore()
        width = self.width() - 74
        for text, size, color, y in ((self.text(), 13, C["text"], 17), (self._note, 12, C["text-muted"], 37)):
            p.setPen(QColor(color))
            p.setFont(self.ui_font(size))
            text = p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, width)
            p.drawText(QRect(60, y, width, 18), Qt.AlignmentFlag.AlignVCenter, text)


class Fold(QWidget):
    """Сворачиваемые строки карточки под кнопкой «Дополнительно»."""

    def __init__(self):
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        self.head = FoldButton(t("Дополнительно"))
        self.head.toggled.connect(self._open)
        column.addWidget(self.head)
        self.content = QWidget()
        self.form = new_form()
        self.form.setContentsMargins(0, 0, 0, 0)
        self.content.setLayout(self.form)
        self.content.hide()
        column.addWidget(self.content)

    def _open(self, on: bool) -> None:
        self.content.setVisible(on)

    def open(self) -> None:
        self.head.setChecked(True)


class FoldButton(HoverButton):
    def __init__(self, text: str):
        super().__init__(text)
        self.setCheckable(True)
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        return QSize(QFontMetrics(self.ui_font(13)).horizontalAdvance(self.text()) + 32, 28)

    def paintEvent(self, _event):
        p = self.painter()
        tint = theme.mix(C["text-muted"], C["text"], self.hover)
        if self.keyboard_focus():
            p.setPen(QPen(QColor(C["accent"]), 1))
            p.drawRoundedRect(self.box(), 8, 8)
        p.save()
        p.translate(0, 6)
        theme.draw_icon(p, "down" if self.isChecked() else "right", tint)
        p.restore()
        p.setPen(tint)
        p.setFont(self.ui_font(13))
        p.drawText(self.rect().adjusted(22, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, self.text())


class FileRow(QWidget):
    """Прикреплённый файл: имя, состояние и кнопка «убрать»."""

    removed = pyqtSignal(str)

    def __init__(self, path: str, name: str, detail: str, failed: bool):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        mark = QLabel()
        mark.setPixmap(theme.icon("file", C["danger" if failed else "text-muted"]).pixmap(18, 18))
        text = label(name)
        text.setToolTip(path)
        note = label(detail, "failed" if failed else "muted")
        drop = QToolButton(toolTip=t("Убрать"))
        drop.setAccessibleName(t("Убрать {0}", name))
        drop.setIcon(theme.icon("close", C["text-muted"]))
        drop.clicked.connect(lambda _checked=False: self.removed.emit(path))
        for widget in (mark, text, note):
            row.addWidget(widget)
        row.addStretch(1)
        row.addWidget(drop)


class StatusRow(HoverButton):
    """Состояние подключения: точка, название и подробность. Клик ведёт в настройку."""

    def __init__(self, title: str):
        super().__init__(title)
        self._detail, self._color = "", C["border-input"]
        self.setFixedHeight(56)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_state(self, detail: str, tone: str) -> None:
        self._detail, self._color = detail, C[tone]
        self.setToolTip(detail)
        self.setAccessibleDescription(detail)
        self.update()

    def detail(self) -> str:
        return self._detail

    def paintEvent(self, _event):
        p = self.painter()
        p.setBrush(theme.mix(C["surface"], C["surface-hover"], self.hover))
        line = C["accent"] if self.keyboard_focus() else C["border"]
        p.setPen(QPen(QColor(line), 1))
        p.drawRoundedRect(self.box(), 12, 12)
        p.save()
        p.translate(12, 20)
        theme.draw_icon(p, "dot", self._color)
        p.restore()
        width = self.width() - 52
        p.setPen(QColor(C["text-muted"]))
        p.setFont(self.ui_font(11))
        p.drawText(QRect(38, 9, width, 16), Qt.AlignmentFlag.AlignVCenter, self.text())
        p.setPen(QColor(C["text"]))
        p.setFont(self.ui_font(13))
        text = p.fontMetrics().elidedText(self._detail, Qt.TextElideMode.ElideRight, width)
        p.drawText(QRect(38, 26, width, 20), Qt.AlignmentFlag.AlignVCenter, text)


class ConfirmButton(Button):
    """Удаление в два нажатия: второе нужно сделать в течение трёх секунд."""

    confirmed = pyqtSignal()

    def __init__(self, text: str, question: str):
        super().__init__(text, "danger")
        self._usual, self._question = text, question
        self._timer = QTimer(self, singleShot=True, interval=3000)
        self._timer.timeout.connect(self.reset)
        self.clicked.connect(self._on_click)

    def reset(self) -> None:
        self._timer.stop()
        self.setText(self._usual)

    def _on_click(self) -> None:
        if self._timer.isActive():
            self.reset()
            self.confirmed.emit()
        else:
            self.setText(self._question)
            self._timer.start()


class Combo(QComboBox):
    """Список, который не меняет значение от колеса мыши, когда страницу листают."""

    def __init__(self, editable: bool = False):
        super().__init__()
        self.setEditable(editable)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(12)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMaxVisibleItems(14)

    def wheelEvent(self, event):
        event.ignore()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width() - 24, self.height() / 2 - 8)
        theme.draw_icon(p, "down", C["text-muted"] if self.isEnabled() else C["border-input"])


class CheckBox(QCheckBox):
    """Галочку рисуем сами: стили Qt заливают включённое поле, но без отметки."""

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.isChecked():
            return
        option = QStyleOptionButton()
        self.initStyleOption(option)
        box = self.style().subElementRect(
            QStyle.SubElement.SE_CheckBoxIndicator, option, self
        )
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(C["bg"]), 1.8))
        x, y = box.center().x() + 0.5, box.center().y() + 0.5
        p.drawPolyline(QPolygonF([QPointF(x - 3.6, y), QPointF(x - 1, y + 2.7),
                                  QPointF(x + 3.8, y - 2.9)]))


def new_form() -> QFormLayout:
    form = QFormLayout()
    form.setHorizontalSpacing(20)
    form.setVerticalSpacing(10)
    form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
    return form


class Card(QFrame):
    """Скруглённая карточка с заголовком и строками «подпись — поле»."""

    def __init__(self, title: str = "", note: str = ""):
        super().__init__(objectName="card")
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(20, 16, 20, 18)
        self.column.setSpacing(12)
        if title:
            self.column.addWidget(label(title, "h2"))
        if note:
            self.column.addWidget(label(note, "muted", True))
        self.form: QFormLayout | None = None
        self.fold: Fold | None = None
        self._places: dict = {}  # поле → форма и то, что в ней лежит вместо него

    def advanced(self) -> None:
        """Следующие строки попадут под «Дополнительно»."""
        self.fold = Fold()
        self.column.addWidget(self.fold)

    def row(self, text: str, field, hint: str = "") -> None:
        """hint — пояснение серым прямо под полем."""
        if self.fold:
            form = self.fold.form
        elif self.form is None:
            form = self.form = new_form()
            self.column.addLayout(form)
        else:
            form = self.form
        caption = label(text, "muted", True)
        caption.setFixedWidth(140)
        caption.setMinimumHeight(34 if text else 22)
        caption.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        placed = field
        if hint:
            placed = QWidget()
            placed.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            box = QVBoxLayout(placed)
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(3)
            if isinstance(field, QWidget):
                box.addWidget(field)
            else:
                box.addLayout(field)
            under = label(hint, "hint", True)
            under.setContentsMargins(24 if isinstance(field, QCheckBox) else 0, 0, 0, 0)
            box.addWidget(under)
            if text:
                caption.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
                caption.setContentsMargins(0, 8, 0, 0)
        self._places[field] = form, placed
        form.addRow(caption, placed)

    def show_row(self, field, visible: bool) -> None:
        form, placed = self._places[field]
        form.setRowVisible(placed, visible)

    def row_visible(self, field) -> bool:
        """Показана ли строка. Свёрнутое «Дополнительно» не в счёт: там до неё один щелчок."""
        form, placed = self._places[field]
        return form.isRowVisible(placed)


class Page(QScrollArea):
    """Страница с заголовком и прокруткой."""

    def __init__(self, title: str, note: str = ""):
        super().__init__(objectName="page")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.viewport().setAutoFillBackground(False)
        body = QWidget(objectName="pageBody")
        self.body = QVBoxLayout(body)
        self.body.setContentsMargins(32, 6, 32, 28)
        self.body.setSpacing(14)
        self.title = label(title, "h1")
        self.body.addWidget(self.title)
        if note:
            self.body.addWidget(label(note, "muted", True))
        self.setWidget(body)


def pretty(combo: str) -> str:
    return " + ".join(part.strip() for part in combo.split("+"))


_NAMES = {code: name for name, code in KEYS.items()}
_SPECIAL = {"pageup": "PageUp", "pagedown": "PageDown"}


def key_name(vk: int) -> str:
    """Имя клавиши по её коду Windows, поэтому русская раскладка не мешает."""
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk)
    name = _NAMES.get(vk, "")
    return _SPECIAL.get(name, name.capitalize())


class HotkeyField(HoverButton):
    """Клик начинает запись, следующее сочетание сохраняется, Esc отменяет."""

    recording = pyqtSignal(bool)
    picked = pyqtSignal(str)
    _active = False  # на уровне класса: Qt вызывает event() ещё внутри конструктора

    def __init__(self, combo: str):
        super().__init__()
        self.combo = combo
        self.setFixedHeight(34)
        self.setMinimumWidth(190)
        self.clicked.connect(self._begin)

    def set_combo(self, combo: str) -> None:
        self.combo = combo
        self.update()

    def _begin(self) -> None:
        if not self._active:
            self._active = True
            self.setFocus()
            self.recording.emit(True)
            self.update()

    def _end(self) -> None:
        if self._active:
            self._active = False
            self.recording.emit(False)
            self.update()

    def event(self, event) -> bool:
        if self._active and event.type() == QEvent.Type.ShortcutOverride:
            event.accept()
            return True
        if self._active and event.type() == QEvent.Type.KeyPress:
            self._on_key(event)
            return True
        return super().event(event)

    def _on_key(self, event) -> None:
        mods = event.modifiers()
        held = [
            name
            for flag, name in (
                (Qt.KeyboardModifier.ControlModifier, "Ctrl"),
                (Qt.KeyboardModifier.AltModifier, "Alt"),
                (Qt.KeyboardModifier.ShiftModifier, "Shift"),
            )
            if mods & flag
        ]
        if event.key() == Qt.Key.Key_Escape and not held:
            self._end()
            return
        name = key_name(event.nativeVirtualKey())
        # Одного Shift мало: такое сочетание мешало бы печатать.
        if name and ("Ctrl" in held or "Alt" in held):
            self.picked.emit("+".join([*held, name]))
            self._end()

    def focusOutEvent(self, event):
        self._end()
        super().focusOutEvent(event)

    def paintEvent(self, _event):
        p = self.painter()
        p.setBrush(theme.mix(C["bg"], C["surface-hover"], self.hover))
        line = C["accent"] if self._active or self.keyboard_focus() else C["border-strong"]
        p.setPen(QPen(QColor(line), 1))
        p.drawRoundedRect(self.box(), 8, 8)
        color = C["accent"] if self._active else C["text"]
        p.setPen(QColor(color))
        p.setFont(self.ui_font(12))
        text = t("Нажмите сочетание… Esc — отмена") if self._active else pretty(self.combo)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, text)
