"""Живой прогон окон на рабочем столе: сессия, вложения, клавиатура, защита от захвата.

Настройки, история и экспорт лежат во временной папке, запросы идут на поддельный сервер.
"""
import ctypes
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]

import fake_server as fake

from core import config as cc
from core import history as ch

BOX = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
DIR = Path(BOX.name)
cc.Config.__init__.__defaults__ = (DIR / "config.json",)
ch.HistoryStore.__init__.__defaults__ = (DIR / "history",)
for number, action in enumerate(cc.DEFAULTS["hotkeys"]):  # не мешаем обычным сочетаниям
    group = "Ctrl+Alt+Shift+F" if number < 12 else "Ctrl+Shift+F"
    cc.DEFAULTS["hotkeys"][action] = f"{group}{number % 12 + 1}"
cc.DEFAULTS["ui"]["language"] = "ru"
cc.DEFAULTS["provider"] = "Custom"
cc.DEFAULTS["providers"]["Custom"] = {"base_url": fake.URL, "api_key": "good", "model": "a-model"}
cc.DEFAULTS["providers"]["Groq"] = {"base_url": fake.URL, "api_key": "good", "model": ""}
cc.DEFAULTS["audio"]["listen_on_start"] = False

import main
from PyQt6.QtCore import QMimeData, Qt, QUrl
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QLineEdit

from core import winapi
from core.hotkeys import WM_HOTKEY, user32
from core.llm_client import LLMClient

app = QApplication([])
app.setStyle("Fusion")
app.setPalette(main.theme.palette())
app.setQuitOnLastWindowClosed(False)


def pump(seconds, done=lambda: False):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not done():
        app.processEvents()
        time.sleep(0.004)
    return done()


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = main.Controller(app)
        cls.errors = []
        sys.excepthook = lambda kind, value, _trace: cls.errors.append(f"{kind.__name__}: {value}")
        cls.c.start()
        pump(0.3)

    @classmethod
    def tearDownClass(cls):
        cls.c.shutdown()

    def setUp(self):
        LLMClient._paused.clear()
        fake.seen.clear()
        c = self.c
        c.config["fallbacks"] = []
        c.config.llm["model"] = "a-model"
        c.config["save_history"] = True
        c.config["auto_summary"] = False
        c.start_session()
        self.o = c.overlay

    def tearDown(self):
        self.c.end_session()
        pump(0.05)
        self.assertEqual(self.errors, [])

    def key(self, action):
        index = list(self.c.config["hotkeys"]).index(action) + 1
        user32.PostThreadMessageW(self.c.hotkeys._thread_id, WM_HOTKEY, index, 0)
        pump(0.15)

    def ready(self):
        self.assertTrue(pump(6, lambda: self.c.turns and not self.c.request))

    def ask(self, text):
        self.o.asked.emit(text)
        self.ready()

    def question(self):
        return self.o.chat.turns[self.o._current].question.text()

    def text(self):
        return "".join(view.view.toPlainText() for view in self.o.chat.turns)

    def test_whole_conversation_is_on_screen(self):
        chat, bar = self.o.chat, self.o.chat.verticalScrollBar()
        self.assertTrue(chat.welcome.isVisible())
        for text in ("первый", "второй", "третий"):
            self.ask(text)
        pump(0.1)
        self.assertFalse(chat.welcome.isVisible())
        self.assertEqual([v.question.text() for v in chat.turns], ["первый", "второй", "третий"])
        self.assertLessEqual(abs(bar.value() - chat.turns[2].y()), 8)  # новый вопрос наверху
        bar.setValue(0)  # пользователь долистал сам
        self.assertEqual(self.c.position, 0)
        chat.down.click()
        self.assertEqual((self.c.position, bar.value()), (2, bar.maximum()))

    def test_stop_keeps_what_was_written(self):
        self.c.config.llm["model"] = "slow"
        self.o.asked.emit("долго")
        self.assertTrue(pump(4, lambda: self.c.turns[-1].answer))
        self.o.send.click()
        turn = self.c.turns[-1]
        self.assertEqual((self.c.request, turn.error), (0, ""))
        written = turn.answer
        pump(0.6)
        self.assertEqual(turn.answer, written)
        self.assertEqual(self.c.dialog[-1]["content"], written)

    def test_answer_again_replaces_the_last_one(self):
        self.ask("раз")
        self.ask("два")
        before = len(self.c.dialog)
        self.o.chat.turns[-1]._retry.click()
        self.ready()
        self.assertEqual([t.question for t in self.c.turns], ["раз", "два"])
        self.assertEqual((len(self.o.chat.turns), len(self.c.dialog)), (2, before))
        body = [m["content"] for m in fake.chats()[-1]["messages"][1:]]
        self.assertEqual((body[0], body[-1], len(body)), ("раз", "два", 3))

    def test_copy_link_above_code(self):
        self.ask("?")
        saved = app.clipboard().text()
        self.o.chat.turns[-1].view.anchorClicked.emit(QUrl("copy:1"))
        self.assertEqual(app.clipboard().text(), "второй")
        app.clipboard().setText(saved)

    def test_two_sizes(self):
        self.ask("?")
        big = self.o.geometry()
        self.key("expand")
        self.assertLess(self.o.width(), big.width())
        self.assertFalse(self.c.config["ui"]["expanded"])
        self.assertTrue(self.o.chat.turns[-1].isVisible())
        small = self.o.geometry()
        bar = self.o.chat.verticalScrollBar()
        self.assertLessEqual(abs(bar.value() - self.o.chat.turns[-1].y()), 8)
        self.key("expand")
        self.assertEqual(self.o.geometry(), big)
        self.key("expand")
        self.assertEqual(self.o.geometry().topLeft(), small.topLeft())
        self.key("expand")

    def test_enter_and_line_break(self):
        asked, field = [], self.o.input
        self.o.asked.connect(asked.append)
        self.addCleanup(self.o.asked.disconnect, asked.append)
        height = field.height()
        QTest.keyClicks(field, "a")
        QTest.keyClick(field, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
        QTest.keyClicks(field, "b")
        self.assertGreater(field.height(), height)
        QTest.keyClick(field, Qt.Key.Key_Return)
        self.assertEqual((asked, field.toPlainText(), field.height()), (["a\nb"], "", height))
        self.ready()

    def test_windows_are_hidden_from_capture(self):
        for window in (self.o, self.c.launcher):
            window.show()
            self.assertTrue(winapi.is_capture_hidden(int(window.winId())))
            self.assertTrue(winapi._get_style(int(window.winId()), -20) & 0x80)

    def test_fallback_is_visible(self):
        self.c.config.llm["model"] = "429"
        self.c.config["fallbacks"] = [{"provider": "Groq", "model": "spare"}]
        self.ask("?")
        turn = self.c.turns[-1]
        self.assertEqual((turn.model, turn.error), ("spare", ""))
        self.assertTrue(turn.answer.startswith("Привет"))
        self.assertEqual(self.c.session["items"][-1]["model"], "spare")

    def test_spare_key_is_entered_in_place(self):
        page, providers = self.c.launcher.customize, self.c.config["providers"]
        (provider, model), key = page.spares[0], page.spare_keys[0]
        row, form = key.property("row"), page.sections["spares"].form
        saved = {name: dict(item) for name, item in providers.items()}
        for name, needed in (("OpenRouter", True), ("Ollama", False), ("Custom", False)):
            provider.setCurrentIndex(provider.findData(name))
            self.assertEqual(form.isRowVisible(row), needed, name)
        provider.setCurrentIndex(provider.findData("OpenRouter"))
        key.setText("test-key")
        key.textEdited.emit("test-key")
        model.setEditText("spare")
        page.flush()
        self.assertEqual(providers["OpenRouter"]["api_key"], "test-key")
        self.assertEqual(providers["Custom"], saved["Custom"])
        self.assertEqual([r["model"] for r in self.c.config.routes()], ["a-model", "spare"])
        provider.setCurrentIndex(0)
        page.flush()
        self.assertFalse(form.isRowVisible(row))
        providers.update(saved)

    def test_missing_key_is_explained(self):
        saved = dict(self.c.config.llm)
        self.c.config.llm.update(base_url="https://example.invalid", api_key="")
        self.o.asked.emit("?")
        self.assertIn("ключ не добавлен", self.o.chat.note.text())
        self.c.config.llm.update(saved)

    def test_half_typed_address(self):
        saved = dict(self.c.config.llm)
        self.c.config.llm["base_url"] = "http://[bad"
        self.c.refresh_status()
        pump(3, lambda: "Base URL" in self.c.launcher.home.model.detail())
        self.assertIn("Base URL", self.c.launcher.home.model.detail())
        self.c.config.llm.update(saved)

    def test_several_screenshots_and_memory(self):
        self.key("add_screenshot")
        pump(3, lambda: len(self.c.shots) == 1)
        self.assertIn("1 снимок", self.o.attached.full_text())
        self.key("screenshot")
        self.ready()
        images = [p for p in fake.chats()[-1]["messages"][-1]["content"] if p["type"] == "image_url"]
        self.assertEqual(len(images), 2)
        self.assertEqual(self.c.shots, [])
        self.ask("А подробнее?")  # снимки остаются в памяти разговора
        body = str(fake.chats()[-1]["messages"])
        self.assertEqual(body.count("data:image/jpeg"), 2)
        for _ in range(2):
            self.key("screenshot")
            pump(0.2)
            self.ready()
        body = str(fake.chats()[-1]["messages"])
        self.assertEqual(body.count("data:image/jpeg"), 3)
        self.assertIn("более ранний снимок", body)

    def test_browse_and_copy_without_mouse(self):
        for text in ("первый", "второй", "третий"):
            self.ask(text)
        self.key("previous")
        self.key("previous")
        self.assertIn("первый", self.question())
        self.assertIn("1/3", self.o.model.full_text())
        self.c.phrases.append(("system", "Новый вопрос"))
        self.c.ask_heard()
        self.ready()
        self.assertIn("первый", self.question())  # автоответ не отобрал экран
        self.key("next")
        self.assertIn("второй", self.question())
        saved = app.clipboard().text()
        self.key("copy_code")
        self.assertEqual(app.clipboard().text(), "def f():\n    return 1")
        self.key("copy_code")
        self.assertEqual(app.clipboard().text(), "второй")
        app.clipboard().setText(saved)

    def test_clipboard(self):
        self.c.clip = "x = 1/0"
        self.c._show_attached()
        self.assertIn("буфер", self.o.attached.full_text())
        self.assertEqual(fake.chats(), [])  # до нажатия ничего не отправлено
        self.key("ask_clipboard")
        self.ready()
        self.assertIn("x = 1/0", fake.chats()[-1]["messages"][-1]["content"])
        secret = QMimeData()
        secret.setText("пароль")
        self.assertFalse(main.is_secret(secret))
        secret.setData("CanIncludeInClipboardHistory", b"\0\0\0\0")
        self.assertTrue(main.is_secret(secret))

    def test_materials(self):
        path = DIR / "faq.md"
        path.write_text("Возврат возможен 14 дней.", encoding="utf-8")
        self.c.set_files([str(path), str(DIR / "нет.pdf")])
        self.assertTrue(pump(3, lambda: len(self.c.knowledge.documents) == 2))
        self.ask("Какой срок возврата?")
        self.assertIn("Возврат возможен 14 дней", fake.chats()[-1]["messages"][0]["content"])
        self.c.set_files([])
        self.assertTrue(pump(3, lambda: not self.c.knowledge))

    def test_prompt_brevity_language(self):
        self.c.launcher.home.prompt.setPlainText("Отвечай стихами")
        self.c.launcher.home.flush()
        self.c.select_brevity("long")
        self.c.config["audio"]["language"] = "ru"
        self.ask("?")
        system = fake.chats()[-1]["messages"][0]["content"]
        for words in ("стихами", "подробно", "Русский"):
            self.assertIn(words, system)
        self.c.launcher.home.prompt.setPlainText("")

    def test_speakers(self):
        self.c.config["audio"]["source"] = "both"
        self.c.listener = listener = main.AudioListener(self.c.config["audio"], "")
        listener.phrase.connect(self.c._on_phrase)
        listener.phrase.emit("mic", "Мой ответ")
        self.assertEqual(self.c.request, 0)
        listener.phrase.emit("system", "Почему?")
        self.ready()
        text = fake.chats()[-1]["messages"][-1]["content"]
        self.assertIn("- Я: Мой ответ", text)
        self.assertIn("- Собеседник: Почему?", text)
        self.c.listener = None
        self.c.config["audio"]["source"] = "system"

    def test_export_and_summary(self):
        self.c.config["auto_summary"] = True
        self.ask("один")
        self.ask("два")
        session = self.c.session
        self.c.end_session()
        path = DIR / "exports" / f"session-{session['id']}.md"
        self.assertTrue(path.exists())  # запись есть сразу, итог дописывается позже
        self.assertTrue(pump(5, lambda: "## Итог" in path.read_text(encoding="utf-8")))
        self.assertIn("Итог добавлен", self.c.launcher.notice.text())
        saved = {s["id"]: s for s in self.c.store.load_all()}  # начатые в одну секунду не упорядочены
        self.assertTrue(saved[session["id"]]["summary"])
        self.assertEqual(len(self.c.summaries), 0)

    def test_nothing_on_disk_when_history_is_off(self):
        self.c.config["save_history"] = False
        before = sorted(DIR.rglob("*.*"))
        self.ask("тайна")
        self.c.end_session()
        pump(0.2)
        self.assertEqual(sorted(DIR.rglob("*.*")), before)

    def test_click_through_gives_keyboard_back(self):
        other = QLineEdit()
        other.show()
        other.activateWindow()
        pump(0.2)
        self.key("focus_input")
        mine = int(self.o.winId())
        if user32.GetForegroundWindow() != mine:
            self.skipTest("Windows не дала окну фокус")
        self.key("click_through")
        self.assertTrue(winapi.is_click_through(mine))
        self.assertNotEqual(user32.GetForegroundWindow(), mine)
        self.c.set_opacity(40)
        self.o.hide()
        self.o.show()
        self.assertTrue(winapi.is_click_through(mine))
        self.key("focus_input")
        self.assertFalse(winapi.is_click_through(mine))

    def test_language_switch_restarts_the_app(self):
        box, quits = self.c.launcher.customize.ui_language, []
        self.c._relaunch = lambda: quits.append(1)
        self.addCleanup(self.c.__dict__.pop, "_relaunch")
        box.setCurrentIndex(box.findData("kk"))
        self.c.launcher.customize.flush()
        self.assertEqual((self.c.config["ui"]["language"], quits), ("kk", []))  # сессия не рвётся
        self.assertIn("перезапуска", self.c.launcher.notice.text())
        self.c.end_session()
        box.setCurrentIndex(box.findData("ru"))
        self.c.launcher.customize.flush()
        self.assertEqual((self.c.config["ui"]["language"], quits), ("ru", [1]))

    def test_opacity_works_when_masked(self):
        def alpha():
            pump(0.05)
            image = self.o.grab().toImage()
            return image.pixelColor(image.width() // 2, image.height() - 4).alpha()

        self.c.toggle_masked()
        self.c.set_opacity(100)
        solid = alpha()
        self.c.set_opacity(15)
        clear = alpha()
        self.c.toggle_masked()
        self.c.set_opacity(90)
        self.assertGreater(solid, 240)
        self.assertLess(clear, 60)

    def test_opacity_is_shared(self):
        self.ask("?")
        customize, launcher = self.c.launcher.customize, self.c.launcher
        self.c.set_opacity(90)
        self.o.glass.click()
        self.assertTrue(self.o.glass_row.isVisible())
        self.o.slider.setValue(60)
        self.assertEqual((self.c.config["ui"]["opacity"], customize.opacity.value()), (40, 60))
        dim = launcher.windowOpacity()
        customize.opacity.setValue(0)
        self.assertEqual((self.c.config["ui"]["opacity"], self.o.slider.value()), (100, 0))
        self.assertAlmostEqual(launcher.windowOpacity(), 1.0, 2)
        self.assertLess(dim, 0.7)
        size = self.o.chat.turns[-1].view.document().defaultFont().pointSize()
        for target in (self.o.chat.turns[-1].view.viewport(), self.o.chat.turns[-1].question, self.o.input):
            self.c.set_opacity(90)
            spot = target.mapToGlobal(target.rect().center()) * self.o.devicePixelRatioF()
            where = (spot.y() & 0xFFFF) << 16 | (spot.x() & 0xFFFF)
            # Ctrl берётся из состояния клавиатуры; меняем его только для своего потока.
            keys = (ctypes.c_ubyte * 256)()
            keys[0x11] = 0x80
            user32.SetKeyboardState(keys)
            for _ in range(30):  # колесо не уводит за предел и не меняет шрифт
                # Настоящее сообщение Windows: WM_MOUSEWHEEL, шаг -120, зажат Ctrl.
                user32.PostMessageW(int(self.o.winId()), 0x020A, (-120 & 0xFFFF) << 16 | 8, where)
            pump(0.1)
            user32.SetKeyboardState((ctypes.c_ubyte * 256)())
            self.assertEqual(self.c.config["ui"]["opacity"], 15, target)
        self.assertEqual(self.c.config["ui"]["opacity"], 15)
        self.assertEqual(self.o.chat.turns[-1].view.document().defaultFont().pointSize(), size)
        self.key("opacity_up")
        self.assertEqual(self.c.config["ui"]["opacity"], 20)
        customize.font_size.setValue(12)  # другая правка не возвращает старую прозрачность
        customize.flush()
        self.assertEqual(self.c.config["ui"]["opacity"], 20)
        self.o.glass.click()
        self.c.set_opacity(90)

    def test_links_do_not_erase_answer(self):
        self.ask("?")
        text = self.text()
        self.o.chat.turns[-1].view.anchorClicked.emit(QUrl("docs/readme.md"))
        self.o.chat.turns[-1].view.anchorClicked.emit(QUrl("ms-settings:display"))
        self.assertEqual(self.text(), text)

    def test_wipe_and_move(self):
        self.o.move(self.o.screen().availableGeometry().left() + 100, self.o.y())
        x = self.o.x()
        self.key("move_left")
        self.assertEqual(self.o.x(), x - 60)
        self.key("move_left")  # у края экрана окно останавливается
        self.assertEqual(self.o.x(), x - 100)
        self.ask("секрет")
        self.key("wipe")
        self.assertFalse(self.o.isVisible())
        self.assertEqual((self.c.turns, self.c.dialog, self.text()), ([], [], ""))


if __name__ == "__main__":
    unittest.main()
