"""Помощь: горячие клавиши, клики сквозь окно и проверка невидимости."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QGridLayout, QLabel

from core import voice, winapi
from core.config import APP_NAME, Config
from core.i18n import t
from ui.pages.customize import HOTKEY_TITLES
from ui.widgets import Button, Card, Page, label, pretty


class HelpPage(Page):
    def __init__(self, config: Config):
        super().__init__(t("Помощь"))
        self.config = config

        keys = Card(t("Горячие клавиши"), t("Работают в любой программе. Меняются в настройке."))
        self._keys = QGridLayout()
        self._keys.setHorizontalSpacing(14)
        self._keys.setVerticalSpacing(9)
        self._keys.setColumnStretch(1, 1)
        self._keys.setColumnStretch(3, 1)
        keys.column.addLayout(self._keys)
        self.body.addWidget(keys)

        flow = Card(t("Приёмы"))
        self._flow = label("", "muted", True)
        flow.column.addWidget(self._flow)
        self.body.addWidget(flow)

        spoken = Card(t("Голосовые команды"))
        self._spoken = label("", "muted", True)
        spoken.column.addWidget(self._spoken)
        self.body.addWidget(spoken)

        through = Card(t("Клики сквозь окно"))
        self._through = label("", "muted", True)
        through.column.addWidget(self._through)
        self.body.addWidget(through)

        hidden = Card(
            t("Проверка невидимости"),
            t("Снимок ниже делается так же, как запись экрана. Этого окна на нём быть не должно. "
            "Снимок остаётся в памяти и никуда не отправляется."),
        )
        self.check = Button(t("Проверить"))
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
                t("Значок в трее и процесс в диспетчере задач остаются видимыми. Перед важным "
                "звонком проверьте показ экрана в самой программе: защиту учитывают не все."),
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
            title = t(title)
            row, column = index % half, index // half * 2
            key = label(pretty(self.config["hotkeys"][action]), "key")
            key.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._keys.addWidget(key, row, column)
            self._keys.addWidget(label(title), row, column + 1)
        self._spoken.setText(
            t("Включите режим клавишами {0} и говорите одной фразой: «{1}, {4}». Любые другие слова "
              "станут вопросом. Обращение работает только в начале фразы, одно оно ничего не "
              "делает. В суфлёре можно назвать скорость числом. Чтобы не ждать паузы, нажмите "
              "{2}: сказанное выполнится сразу, даже без обращения.\n\n{3}.",
              pretty(self.config["hotkeys"]["voice"]), voice.call_title(self.config["voice"]["name"]),
              pretty(self.config["hotkeys"]["voice_done"]), " · ".join(voice.examples()),
              voice.examples()[0])
        )
        key = pretty(self.config["hotkeys"]["click_through"])
        self._through.setText(
            t("{0} включает и выключает режим. Мышь работает с программой под окном, "
              "поле ввода прячется, а указатель вверху окна загорается. Выключить "
              "режим можно и в меню значка в трее.", key)
        )
        keys = {name: pretty(combo) for name, combo in self.config["hotkeys"].items()}
        self._flow.setText(
            t("Условие не помещается на экран: {0} добавляет снимок (до трёх), затем "
              "{1} снимает последний и отправляет все вместе.\n\nСкопированный текст: "
              "{2} отправит его на разбор. До нажатия он никуда не уходит.\n\nБез "
              "мыши: {3} — напечатать вопрос, {4} и {5} — прошлые ответы, {6} — "
              "скопировать код; повторное нажатие берёт следующий блок.", keys['add_screenshot'], keys['screenshot'], keys['ask_clipboard'], keys['focus_input'], keys['previous'], keys['next'], keys['copy_code'])
        )

    def _check(self) -> None:
        window = self.window()
        protected = winapi.is_capture_hidden(int(window.winId()))
        shot = window.screen().grabWindow(0)
        if shot.isNull():
            self.result.setText(t("Снимок сделать не удалось."))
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
            t("Windows скрывает окна {0}. На снимке видно то, что под ними.", APP_NAME)
            if protected
            else t("Защита выключена или не сработала: окно видно в записи. "
            "Проверьте переключатель в настройке, раздел «Окно и клавиши».")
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
