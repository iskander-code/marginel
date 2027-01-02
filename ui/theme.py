"""Оформление: цвета, шрифты, стили и значки. Все цвета заданы только здесь."""
from __future__ import annotations

from pygments.styles.nord import NordStyle
from pygments.token import Comment
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap, QPolygonF

COLOR = {
    "bg": "#111318",          # матовый графит
    "sidebar": "#0e1014",
    "surface": "#181b21",     # карточки и поля
    "surface-hover": "#1e222a",
    "border": "#232730",
    "border-strong": "#343a47",
    "border-input": "#6d7382",
    "text": "#e7e9ef",
    "text-muted": "#a1a7b5",
    "accent": "#94a0ea",      # холодный индиго
    "accent-hover": "#a7b1f0",
    "accent-soft": "#1d2133",  # фон выбранной карточки
    "selection": "#3a4270",
    "listening": "#86bd9b",
    "warning": "#d6b684",
    "danger": "#e6a39d",
    "tip": "#20253a",          # плашка с подсказкой, что сделать дальше
    "masked-text": "#8c8e94",
}
SANS = ["Segoe UI Variable Text", "Segoe UI"]
MONO = "Cascadia Mono, Consolas, monospace"
FONTS = "'Segoe UI Variable Text', 'Segoe UI'"


class CodeStyle(NordStyle):
    """Спокойная подсветка; комментарии светлее исходных, чтобы их можно было прочесть."""

    styles = {**NordStyle.styles, Comment: "#98a1b3", Comment.Single: "#98a1b3"}


def overlay_qss(masked: bool, size: int) -> str:
    c = COLOR
    text = c["masked-text"] if masked else c["text"]
    muted = c["masked-text"] if masked else c["text-muted"]
    field = "transparent" if masked else "rgba(255, 255, 255, 12)"
    line = "transparent" if masked else "rgba(255, 255, 255, 26)"
    bubble = "transparent" if masked else c["accent-soft"]
    send = "transparent" if masked else c["accent"]
    send_hover = field if masked else c["accent-hover"]
    return f"""
    * {{ font-family: {FONTS}; }}
    QLabel {{ color: {muted}; font-size: 12px; background: transparent; }}
    QScrollArea, #chatBody {{ background: transparent; border: none; }}
    #bubble {{ color: {text}; background: {bubble}; border: 1px solid {line};
               border-radius: 14px; padding: 7px 12px; font-size: {size}pt;
               selection-background-color: {c["selection"]}; }}
    #tag, #info {{ color: {muted}; font-size: 11px; }}
    #info {{ padding-left: 4px; }}
    #sources {{ color: {muted}; font-size: 12px; }}
    #paper {{ color: {muted}; font-size: 12px; background: {field}; border: 1px solid {line};
              border-radius: 10px; padding: 8px 11px; }}
    #pinCard {{ background: {field}; border: 1px solid {line}; border-radius: 10px; }}
    #pinTitle {{ color: {text}; font-size: 12px; font-weight: 600; padding: 0 4px; }}
    #chatNote {{ color: {muted if masked else c["danger"]}; font-size: {size}pt; }}
    #welcome {{ color: {text}; font-size: {size + 9}pt; font-weight: 600; }}
    #composer {{ background: {field}; border: 1px solid {line}; border-radius: 14px; }}
    QToolButton {{ background: transparent; border: none; border-radius: 5px; padding: 3px; }}
    QToolButton:hover {{ background: rgba(255, 255, 255, 22); }}
    #ask {{ background: {field}; border: 1px solid {line}; border-radius: 8px; color: {text};
            padding: 4px 10px; font-size: 13px; selection-background-color: {c["selection"]}; }}
    #ask:focus {{ border-color: {line if masked else c["accent"]}; }}
    QToolButton:checked {{ background: {field if masked else "rgba(134, 189, 155, 55)"}; }}
    #chip {{ color: {muted}; border: 1px solid {line}; border-radius: 10px;
             padding: 7px 12px; font-size: 13px; }}
    #chip:hover {{ color: {text}; background: rgba(255, 255, 255, 14); }}
    #send {{ background: {send}; border-radius: 9px; }}
    #send:hover {{ background: {send_hover}; }}
    #down {{ background: {c["surface-hover"]}; border: 1px solid {c["border-strong"]};
             border-radius: 16px; }}
    #model {{ color: {muted}; font-size: 12px; padding: 2px 5px; }}
    QTextBrowser {{ background: transparent; border: none; color: {text};
                    font-size: {size}pt;
                    selection-background-color: {c["selection"]}; }}
    QPushButton {{ color: {muted}; background: transparent; border: 1px solid transparent;
                   border-radius: 6px; padding: 3px 8px; font-size: 12px; }}
    QPushButton:hover {{ color: {text}; background: rgba(255, 255, 255, 14); }}
    QPushButton:checked {{ color: {muted if masked else c["accent"]}; background: {field};
                           border-color: {line}; }}
    QPlainTextEdit {{ background: transparent; border: none; color: {text};
                 font-size: {max(size, 10)}pt;
                 selection-background-color: {c["selection"]}; }}
    QSlider {{ min-height: 20px; background: transparent; }}
    QSlider::groove:horizontal {{ height: 4px; border-radius: 2px;
                                  background: rgba(163, 168, 181, 90); }}
    QSlider::sub-page:horizontal {{ background: {muted if masked else c["accent"]};
                                    border-radius: 2px; }}
    QSlider::handle:horizontal {{ background: {text}; width: 14px; margin: -5px 0;
                                  border-radius: 7px; }}
    QScrollBar:vertical {{ background: transparent; width: 5px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: rgba(163, 168, 181, 80); border-radius: 2px;
                                   min-height: 24px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    QToolTip {{ background: {c["surface"]}; color: {c["text"]}; border: 1px solid {c["border"]};
                padding: 3px 6px; }}
    """


def answer_css(size: int, masked: bool) -> str:
    """Типографика ответа: воздух между строками и заметные ключевые слова."""
    c = COLOR
    text = c["masked-text"] if masked else c["text"]
    strong = text if masked else "#ffffff"
    code = text if masked else c["accent"]
    return f"""
    p {{ line-height: 112%; margin-top: 0; margin-bottom: 7px; }}
    li {{ line-height: 112%; margin-top: 0; margin-bottom: 3px; }}
    ul, ol {{ margin-top: 0; margin-bottom: 7px; }}
    h1, h2, h3, h4 {{ font-size: {size + 1}pt; font-weight: 600; color: {strong};
                      margin-top: 8px; margin-bottom: 4px; }}
    strong {{ font-weight: 600; color: {strong}; }}
    code {{ font-family: {MONO}; color: {code}; }}
    a {{ color: {code}; }}
    td, th {{ padding: 3px 8px; }}
    """


def launcher_qss() -> str:
    c = COLOR
    return f"""
    * {{ font-family: {FONTS}; font-size: 13px; color: {c["text"]}; }}
    QScrollArea, #page, #pageBody {{ background: transparent; border: none; }}
    QLabel {{ background: transparent; }}
    #h1 {{ font-size: 24px; font-weight: 600; }}
    #h2 {{ font-size: 15px; font-weight: 600; }}
    #muted {{ color: {c["text-muted"]}; }}
    #failed {{ color: {c["danger"]}; }}
    #hint {{ color: {c["text-muted"]}; font-size: 12px; }}
    #count {{ color: {c["accent"]}; font-size: 12px; }}
    #tip {{ background: {c["tip"]}; border: 1px solid {c["accent"]}; border-radius: 12px; }}
    QToolButton {{ border: none; border-radius: 6px; padding: 4px; background: transparent; }}
    QToolButton:hover {{ background: {c["surface-hover"]}; }}
    QToolButton:focus {{ border: 1px solid {c["accent"]}; }}
    #brand {{ color: {c["text-muted"]}; font-size: 12px; font-weight: 600; }}
    #card {{ background: {c["surface"]}; border: 1px solid {c["border"]};
             border-radius: 12px; }}
    #notice {{ background: {c["surface"]}; border: 1px solid {c["warning"]};
               border-radius: 12px; padding: 9px 12px; }}
    #key {{ background: {c["bg"]}; border: 1px solid {c["border-strong"]};
            border-radius: 6px; padding: 3px 8px; font-size: 12px; }}
    #preview {{ background: {c["bg"]}; border: 1px solid {c["border"]}; border-radius: 10px;
                color: {c["text-muted"]}; }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{ min-height: 20px; }}
    QLineEdit, QComboBox, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
        background: {c["bg"]}; border: 1px solid {c["border-strong"]}; border-radius: 8px;
        padding: 6px 10px; selection-background-color: {c["selection"]}; }}
    QLineEdit:hover, QComboBox:hover, QPlainTextEdit:hover, QSpinBox:hover,
    QDoubleSpinBox:hover {{ border-color: {c["border-input"]}; }}
    QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QSpinBox:focus,
    QDoubleSpinBox:focus {{ border-color: {c["accent"]}; }}
    QLineEdit:disabled, QComboBox:disabled {{ color: {c["border-input"]};
                                              border-color: {c["border"]}; }}
    QComboBox::drop-down {{ border: none; width: 24px; }}
    QComboBox::down-arrow {{ image: none; }}
    QComboBox QLineEdit {{ border: none; padding: 0; background: transparent; }}
    QComboBox QAbstractItemView {{ background: {c["surface"]}; outline: none;
        border: 1px solid {c["border-strong"]};
        selection-background-color: {c["selection"]}; selection-color: {c["text"]}; }}
    QListWidget {{ background: transparent; border: none; outline: none; }}
    QListWidget::item {{ background: {c["surface"]}; border: 1px solid {c["border"]};
                         border-radius: 10px; padding: 10px 12px; margin-bottom: 6px; }}
    QListWidget::item:hover {{ background: {c["surface-hover"]}; }}
    QListWidget::item:selected {{ background: {c["accent-soft"]}; color: {c["text"]};
                                  border-color: {c["accent"]}; }}
    QTextBrowser {{ background: transparent; border: none;
                    selection-background-color: {c["selection"]}; }}
    QCheckBox {{ spacing: 9px; background: transparent; }}
    QCheckBox::indicator {{ width: 15px; height: 15px; border-radius: 5px;
                            border: 1px solid {c["border-input"]}; background: {c["bg"]}; }}
    QCheckBox::indicator:hover {{ border-color: {c["accent"]}; }}
    QCheckBox::indicator:checked {{ background: {c["accent"]}; border-color: {c["accent"]}; }}
    QSlider {{ min-height: 22px; background: transparent; }}
    QSlider::groove:horizontal {{ height: 4px; border-radius: 2px;
                                  background: {c["border-strong"]}; }}
    QSlider::sub-page:horizontal {{ background: {c["accent"]}; border-radius: 2px; }}
    QSlider::handle:horizontal {{ background: {c["text"]}; width: 14px; margin: -5px 0;
                                  border-radius: 7px; }}
    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {c["border-strong"]}; border-radius: 4px;
                                   min-height: 32px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    QToolTip {{ background: {c["surface"]}; border: 1px solid {c["border-strong"]};
                padding: 3px 6px; }}
    """


def palette() -> QPalette:
    """Тёмная палитра для частей, которые рисует сам Qt: галочки, стрелки, подсказки."""
    c, result, role = COLOR, QPalette(), QPalette.ColorRole
    for name, color in (
        (role.Window, "bg"), (role.Base, "surface"), (role.AlternateBase, "bg"),
        (role.Button, "surface"), (role.WindowText, "text"), (role.Text, "text"),
        (role.ButtonText, "text"), (role.PlaceholderText, "text-muted"),
        (role.ToolTipBase, "surface"), (role.ToolTipText, "text"),
        (role.Highlight, "accent"), (role.HighlightedText, "bg"),
    ):
        result.setColor(name, QColor(c[color]))
    return result


def menu_qss() -> str:
    c = COLOR
    return f"""
    QMenu {{ background: {c["bg"]}; color: {c["text"]}; border: 1px solid {c["border"]};
             padding: 4px; }}
    QMenu::item {{ padding: 5px 22px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {c["surface"]}; }}
    QMenu::item:disabled {{ color: {c["text-muted"]}; }}
    QMenu::separator {{ height: 1px; background: {c["border"]}; margin: 4px 6px; }}
    """


def draw_icon(p: QPainter, name: str, color: str | QColor, filled: bool = False) -> None:
    """Собственные линейные значки на сетке 16×16 от точки (0, 0)."""
    tint = QColor(color)
    pen = QPen(tint, 1.35)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    def lines(*points: tuple[float, float]) -> None:
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))

    def circle(x: float, y: float, r: float) -> None:
        p.drawEllipse(QPointF(x, y), r, r)

    if name == "close":
        lines((4.5, 4.5), (11.5, 11.5))
        lines((11.5, 4.5), (4.5, 11.5))
    elif name == "settings":  # два ползунка
        lines((2.5, 5.5), (13.5, 5.5))
        lines((2.5, 10.5), (13.5, 10.5))
        p.setBrush(tint)
        circle(10.5, 5.5, 1.7)
        circle(5.5, 10.5, 1.7)
    elif name == "pointer":
        if filled:
            p.setBrush(tint)
        p.drawPolygon(QPolygonF([QPointF(4, 2.8), QPointF(12.4, 7.6), QPointF(8.6, 8.8),
                                 QPointF(6.8, 12.6)]))
    elif name == "clear":
        lines((4.3, 5), (5, 13), (11, 13), (11.7, 5))
        lines((3, 5), (13, 5))
        lines((6.5, 3), (9.5, 3))
    elif name == "new":  # лист и карандаш
        lines((8, 3), (3, 3), (3, 13), (13, 13), (13, 8))
        lines((7, 9), (13, 3))
    elif name == "expand":
        lines((9, 3), (13, 3), (13, 7))
        lines((13, 3), (9, 7))
        lines((7, 13), (3, 13), (3, 9))
        lines((3, 13), (7, 9))
    elif name == "shrink":
        lines((9, 3.5), (9, 7), (12.5, 7))
        lines((9, 7), (13, 3))
        lines((7, 12.5), (7, 9), (3.5, 9))
        lines((7, 9), (3, 13))
    elif name == "camera":
        lines((2.5, 5), (5.2, 5), (6.3, 3.3), (9.7, 3.3), (10.8, 5), (13.5, 5), (13.5, 12.5),
              (2.5, 12.5), (2.5, 5))
        circle(8, 8.6, 2.2)
    elif name == "send":
        lines((8, 13), (8, 3.5))
        lines((4, 7.5), (8, 3.5), (12, 7.5))
    elif name == "stop":
        p.setBrush(tint)
        p.drawRoundedRect(QRectF(4.5, 4.5, 7, 7), 1, 1)
    elif name == "prompter":  # полоска у верхнего края и строки под ней
        p.drawRoundedRect(QRectF(2.5, 3, 11, 4.5), 1.5, 1.5)
        lines((5, 10.3), (11, 10.3))
        lines((6.5, 13), (9.5, 13))
    elif name == "phrases":  # короткая фраза между двумя границами
        lines((3, 4), (3, 12))
        lines((13, 4), (13, 12))
        lines((6, 8), (10, 8))
    elif name == "scroll":  # строки, которые едут вверх
        lines((3, 4.5), (8.5, 4.5))
        lines((3, 8), (8.5, 8))
        lines((3, 11.5), (8.5, 11.5))
        lines((12, 12), (12, 4.5))
        lines((10.3, 6.2), (12, 4.5), (13.7, 6.2))
    elif name == "pause":
        lines((6, 4), (6, 12))
        lines((10, 4), (10, 12))
    elif name == "play":
        lines((5.5, 3.8), (12, 8), (5.5, 12.2), (5.5, 3.8))
    elif name == "star":
        lines((8, 2.5), (9.6, 6.2), (13.6, 6.6), (10.6, 9.2), (11.5, 13.1), (8, 11),
              (4.5, 13.1), (5.4, 9.2), (2.4, 6.6), (6.4, 6.2), (8, 2.5))
    elif name == "globe":
        p.drawEllipse(QRectF(2.5, 2.5, 11, 11))
        p.drawEllipse(QRectF(5.6, 2.5, 4.8, 11))
        lines((2.8, 8), (13.2, 8))
    elif name == "scholar":  # академическая шапочка
        p.drawPolygon(QPolygonF([QPointF(8, 3), QPointF(14.6, 6.2), QPointF(8, 9.4), QPointF(1.4, 6.2)]))
        lines((4.2, 7.8), (4.2, 11.2), (8, 12.9), (11.8, 11.2), (11.8, 7.8))
    elif name == "sound":  # динамик и волны
        lines((2.5, 6.3), (4.8, 6.3), (8, 3.6), (8, 12.4), (4.8, 9.7), (2.5, 9.7), (2.5, 6.3))
        p.drawArc(QRectF(7.2, 5.6, 4.6, 4.8), -60 * 16, 120 * 16)
        p.drawArc(QRectF(6.4, 3.2, 8, 9.6), -55 * 16, 110 * 16)
    elif name == "chip":  # модель
        p.drawRoundedRect(QRectF(4.5, 4.5, 7, 7), 1.5, 1.5)
        for at in (6.5, 9.5):
            lines((at, 2.3), (at, 4.5))
            lines((at, 11.5), (at, 13.7))
            lines((2.3, at), (4.5, at))
            lines((11.5, at), (13.7, at))
    elif name == "search":
        circle(7, 7, 4)
        lines((10, 10), (13.3, 13.3))
    elif name == "system":  # щит: обновления и история
        lines((8, 2.5), (12.8, 4.3), (12.8, 8.2), (8, 13.5), (3.2, 8.2), (3.2, 4.3), (8, 2.5))
        lines((6, 7.6), (7.5, 9.2), (10.2, 6))
    elif name == "pin":  # канцелярская кнопка
        if filled:
            p.setBrush(tint)
        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in (
            (5.5, 2.5), (10.5, 2.5), (9.8, 6.8), (12, 9.5), (4, 9.5), (6.2, 6.8))]))
        lines((8, 9.5), (8, 13.5))
    elif name == "watch":  # экран и глаз
        p.drawRoundedRect(QRectF(2, 3, 12, 8.6), 1.5, 1.5)
        lines((5.5, 13.6), (10.5, 13.6))
        p.drawEllipse(QRectF(4.8, 5.4, 6.4, 3.8))
        p.setBrush(tint)
        circle(8, 7.3, 0.8)
    elif name == "keyboard":
        p.drawRoundedRect(QRectF(1.8, 4, 12.4, 8.2), 1.6, 1.6)
        for x in (4.6, 8, 11.4):
            p.drawPoint(QPointF(x, 6.8))
        lines((5.2, 9.6), (10.8, 9.6))
    elif name == "window":
        p.drawRoundedRect(QRectF(2.5, 3.2, 11, 9.6), 1.5, 1.5)
        lines((2.5, 6.2), (13.5, 6.2))
    elif name == "right":
        lines((6.5, 5), (9.5, 8), (6.5, 11))
    elif name == "upload":
        lines((8, 10), (8, 3.2))
        lines((5.2, 6), (8, 3.2), (10.8, 6))
        lines((3, 10), (3, 13), (13, 13), (13, 10))
    elif name == "follow":  # строки текста и голос
        lines((2.5, 4), (8, 4))
        lines((2.5, 8), (6.5, 8))
        lines((2.5, 12), (8, 12))
        lines((10, 6.2), (10, 9.8))
        lines((12, 4.2), (12, 11.8))
        lines((14, 6.6), (14, 9.4))
    elif name == "mic":
        p.drawRoundedRect(QRectF(6, 2.2, 4, 7), 2, 2)
        p.drawArc(QRectF(3.8, 3.6, 8.4, 8), 180 * 16, 180 * 16)
        lines((8, 11.6), (8, 13.8))
    elif name == "copy":
        p.drawRoundedRect(QRectF(5.5, 5.5, 7.5, 7.5), 1.5, 1.5)
        lines((3.5, 10.3), (3, 10.3), (3, 3), (10.3, 3), (10.3, 3.5))
    elif name == "retry":
        p.drawArc(QRectF(3, 3, 10, 10), 40 * 16, 290 * 16)
        lines((12.6, 2.2), (12, 5.2), (9.1, 4.6))
    elif name == "dot":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(tint)
        circle(8, 8, 3.5)
    elif name == "opacity":  # круг, залитый наполовину
        circle(8, 8, 5.2)
        half = QPainterPath(QPointF(8, 2.8))
        half.arcTo(2.8, 2.8, 10.4, 10.4, 90, -180)
        half.closeSubpath()
        p.fillPath(half, tint)
    elif name == "more":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(tint)
        for x in (4, 8, 12):
            circle(x, 8, 1.2)
    elif name == "down":
        lines((5, 6.8), (8, 9.8), (11, 6.8))
    elif name == "home":
        lines((2.5, 7.5), (8, 2.8), (13.5, 7.5))
        lines((4, 6.6), (4, 13), (12, 13), (12, 6.6))
    elif name == "history":
        circle(8, 8, 5.5)
        lines((8, 5), (8, 8.2), (10.3, 9.6))
    elif name == "help":
        circle(8, 8, 5.7)
        path = QPainterPath(QPointF(6.2, 6.6))
        path.cubicTo(6.2, 4.3, 9.9, 4.4, 9.8, 6.6)
        path.cubicTo(9.7, 7.9, 8, 7.8, 8, 9.2)
        p.drawPath(path)
        p.drawPoint(QPointF(8, 11.2))
    elif name == "exit":
        lines((7, 3), (3.5, 3), (3.5, 13), (7, 13))
        lines((6.8, 8), (13, 8))
        lines((10.6, 5.5), (13, 8), (10.6, 10.5))
    elif name == "file":
        lines((9.5, 2.5), (4, 2.5), (4, 13.5), (12, 13.5), (12, 5), (9.5, 2.5))
        lines((6.3, 8), (9.7, 8))
        lines((6.3, 10.6), (9.7, 10.6))


def icon(name: str, color: str, filled: bool = False) -> QIcon:
    scale = 4  # рисуем крупно, чтобы было чётко на любом масштабе экрана
    pixmap = QPixmap(16 * scale, 16 * scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(scale, scale)
    draw_icon(p, name, color, filled)
    p.end()
    return QIcon(pixmap)


def mix(first: str | QColor, second: str | QColor, amount: float) -> QColor:
    """Промежуточный цвет для плавного наведения."""
    a, b = QColor(first), QColor(second)
    return QColor(*(round(x + (y - x) * amount) for x, y in zip(a.getRgb(), b.getRgb())))
