"""Помощь: горячие клавиши, клики сквозь окно и проверка невидимости."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QGridLayout, QLabel

from core import winapi
from core.config import APP_NAME, Config
from ui.pages.customize import HOTKEY_TITLES
from ui.widgets import Button, Card, Page, label, pretty


class HelpPage(Page):
    def __init__(self, config: Config):
        super().__init__("Помощь")
        self.config = config

        keys = Card("Горячие клавиши", "Работают в любой программе. Меняются в настройке.")
        self._keys = QGridLayout()
        self._keys.setHorizontalSpacing(14)
        self._keys.setVerticalSpacing(9)
        self._keys.setColumnStretch(1, 1)
        self._keys.setColumnStretch(3, 1)
        keys.column.addLayout(self._keys)
        self.body.addWidget(keys)

        flow = Card("Приёмы")
        self._flow = label("", "muted", True)
        flow.column.addWidget(self._flow)
        self.body.addWidget(flow)

        through = Card("Клики сквозь окно")
        self._through = label("", "muted", True)
        through.column.addWidget(self._through)
        self.body.addWidget(through)

        hidden = Card(
            "Проверка невидимости",
            "Снимок ниже делается так же, как запись экрана. Этого окна на нём быть не должно. "
            "Снимок остаётся в памяти и никуда не отправляется.",
        )
        self.check = Button("Проверить")
        self.check.clicked.connect(self._check)
        self.result = label("", "", True)
        self.preview = QLabel(objectName="preview")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFixedHeight(250)
        self.preview.hide()
        hidden.column.addWidget(self.check)
        hidden.column.addWidget(self.result)
        hidden.column.addWidget(self.preview)
        hidden.column.addWidget(
            label(
                "Значок в трее и процесс в диспетчере задач остаются видимыми. Перед важным "
                "звонком проверьте показ экрана в самой программе: защиту учитывают не все.",
                "muted", True,
            )
        )
        self.body.addWidget(hidden)
        self.body.addStretch(1)

    def refresh(self) -> None:
        while self._keys.count():
            self._keys.takeAt(0).widget().setParent(None)
        half = (len(HOTKEY_TITLES) + 1) // 2
        for index, (action, title) in enumerate(HOTKEY_TITLES.items()):
            row, column = index % half, index // half * 2
            key = label(pretty(self.config["hotkeys"][action]), "key")
            key.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._keys.addWidget(key, row, column)
            self._keys.addWidget(label(title), row, column + 1)
        key = pretty(self.config["hotkeys"]["click_through"])
        self._through.setText(
            f"{key} включает и выключает режим. Мышь работает с программой под окном, "
            "поле ввода прячется, а указатель вверху окна загорается. "
            "Выключить режим можно и в меню значка в трее."
        )
        keys = {name: pretty(combo) for name, combo in self.config["hotkeys"].items()}
        self._flow.setText(
            f"Условие не помещается на экран: {keys['add_screenshot']} добавляет снимок (до трёх), "
            f"затем {keys['screenshot']} снимает последний и отправляет все вместе.\n\n"
            f"Скопированный текст: {keys['ask_clipboard']} отправит его на разбор. До нажатия он "
            "никуда не уходит.\n\n"
            f"Без мыши: {keys['focus_input']} — напечатать вопрос, {keys['previous']} и "
            f"{keys['next']} — прошлые ответы, {keys['copy_code']} — скопировать код; "
            "повторное нажатие берёт следующий блок."
        )

    def _check(self) -> None:
        window = self.window()
        protected = winapi.is_capture_hidden(int(window.winId()))
        shot = window.screen().grabWindow(0)
        if shot.isNull():
            self.result.setText("Снимок сделать не удалось.")
            return
        size = self.preview.contentsRect().size()
        self.preview.setPixmap(
            shot.scaled(
                size, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        self.preview.show()
        self.result.setText(
            f"Windows скрывает окна {APP_NAME}. На снимке видно то, что под ними."
            if protected
            else "Защита выключена или не сработала: окно видно в записи. "
            "Проверьте переключатель в настройке, раздел «Окно»."
        )
        QTimer.singleShot(0, lambda: self.ensureWidgetVisible(self.preview, 0, 40))

    def hideEvent(self, event):
        super().hideEvent(event)
        self.preview.clear()  # не держим снимок экрана в памяти
        self.preview.hide()
        self.result.setText("")

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()
