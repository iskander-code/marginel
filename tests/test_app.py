"""Живой прогон окон на рабочем столе: сессия, вложения, клавиатура, защита от захвата.

Настройки, история и экспорт лежат во временной папке, запросы идут на поддельный сервер.
"""
import ctypes
import random
import sys
import tempfile
import time
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]

import fake_server as fake

from core import config as cc
from core import history as ch

BOX = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
DIR = Path(BOX.name)
cc.Config.__init__.__defaults__ = (DIR / "config.json",)
ch.HistoryStore.__init__.__defaults__ = (DIR / "history",)
for number, action in enumerate(cc.DEFAULTS["hotkeys"]):  # не мешаем обычным сочетаниям
    group = ("Ctrl+Alt+Shift+F", "Ctrl+Shift+F", "Ctrl+Alt+F")[number // 12]
    cc.DEFAULTS["hotkeys"][action] = f"{group}{number % 12 + 1}"
cc.DEFAULTS["export_dir"] = str(DIR / "exports")
cc.DEFAULTS["ui"]["language"] = "ru"
cc.DEFAULTS["provider"] = "Custom"
cc.DEFAULTS["providers"]["Custom"] = {"base_url": fake.URL, "api_key": "good", "model": "a-model"}
cc.DEFAULTS["providers"]["Groq"] = {"base_url": fake.URL, "api_key": "good", "model": ""}
cc.DEFAULTS["audio"]["listen_on_start"] = False

import main
from PyQt6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt, QTimer, QUrl
from PyQt6.QtGui import QEnterEvent, QImage, QKeyEvent, QWheelEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QLineEdit

from core import winapi
from core.hotkeys import WM_HOTKEY, parse_hotkey, user32
from core.llm_client import LLMClient
from ui.pages.customize import TABS
from ui.prompter import PANEL
from ui.widgets import pretty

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


def is_click_through(hwnd) -> bool:
    return bool(winapi._get_style(hwnd, winapi.GWL_EXSTYLE) & winapi.WS_EX_TRANSPARENT)


def row_visible(card, field) -> bool:
    """Показана ли строка. Свёрнутое «Дополнительно» не в счёт: там до неё один щелчок."""
    form, placed = card._places[field]
    return form.isRowVisible(placed)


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
        c.config["routing"]["enabled"] = False
        c.overlay.set_routing(False)
        if c.overlay.prompting:
            c.overlay.toggle_prompter()
        script = c.overlay.prompter.script
        script.paused, script.speed = False, 130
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

    def menu_item(self, title):
        menu = self.o.build_menu()
        self.addCleanup(menu.deleteLater)
        return next((a for a in menu.actions() if a.text().split("\t")[0] == title), None)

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

    def routing(self, fast="quick-model", smart="eyes"):
        self.c.config["routing"].update(
            enabled=True, fast={"provider": "Groq", "model": fast},
            smart={"provider": "Groq", "model": smart},
        )
        self.c._show_next_model()

    def shot(self):
        self.c.shot_ready.emit(self.c._talk, "data:image/jpeg;base64,AA==", "", True)
        self.ready()

    def test_model_is_picked_for_the_task(self):
        self.routing()
        smart = self.menu_item("Отвечать умной моделью")
        self.assertEqual(self.o.model.full_text(), "Готов  ·  model")  # до вопроса видно, кто ответит
        self.ask("текст")
        self.shot()
        self.assertTrue("·  eyes" in self.o.model.full_text())
        self.ask("а вторая строка?")  # уточнение к снимку
        self.c.phrases.append(("system", "Почему?"))
        self.c.ask_heard()
        self.ready()
        smart.trigger()
        self.assertTrue(self.o.star.isVisible())
        self.assertEqual(self.o.model.full_text(), "Дальше отвечает eyes")
        pump(1.7)
        self.assertTrue("·  model" in self.o.model.full_text())  # ответила пока она
        self.ask("сложный вопрос")
        self.o.star.click()
        self.assertEqual([b["model"] for b in fake.chats()],
                         ["quick-model", "eyes", "eyes", "quick-model", "eyes"])
        images = ["image_url" in str(b["messages"]) for b in fake.chats()]
        self.assertEqual(images, [False, True, True, False, True])  # быстрой снимки не нужны
        self.c.config["routing"]["enabled"] = False
        self.c.apply_settings()
        self.assertFalse(self.o.star.isVisible())
        self.ask("как раньше")
        self.assertEqual(fake.chats()[-1]["model"], "a-model")

    def test_status_shows_who_really_answered(self):
        for broken in ("429", "stall"):
            LLMClient._paused.clear()
            self.routing(fast=broken)
            self.c.config["first_answer_timeout"] = 1
            self.c.config["fallbacks"] = [{"provider": "Groq", "model": "spare"}]
            self.ask("?")
            pump(4.2, lambda: "резервная spare" in self.o.model.full_text())  # сообщение о сбое гаснет
            self.assertIn("резервная spare", self.o.model.full_text())
            self.assertIn("резерв", self.o.chat.turns[-1]._info.text())
        self.c.config["first_answer_timeout"] = 25

    def say(self, text):
        self.c.voice.phrase.emit("mic", text)

    def voice(self, key="voice"):
        """Включает режим с микрофоном, которого на самом деле нет."""
        class Silent(main.AudioListener):
            def start(self):
                pass

        real, audio = main.AudioListener, self.c.config["audio"]
        saved = dict(audio)
        main.AudioListener = Silent
        audio.update(stt_base_url=fake.URL, stt_model="whisper-x", stt_api_key="good")

        def back():
            self.c.stop_voice()
            main.AudioListener = real
            audio.clear()
            audio.update(saved)

        self.addCleanup(back)
        if key:
            self.key(key)
            self.assertTrue(self.c.voice_on)

    def test_voice_control(self):
        self.ask("раз")
        self.voice()
        self.assertIn("Хорошо, сними экран", self.o.live.full_text())
        self.assertEqual(self.c.voice._cfg["language"], "ru")
        heard = len(self.c.session["transcript"])
        self.say("Просто говорю с коллегой")
        self.assertEqual((len(self.c.turns), len(self.c.phrases)), (1, 0))
        self.say("Хорошо, что такое индекс?")
        self.ready()
        self.assertEqual([t.question for t in self.c.turns], ["раз", "Что такое индекс?"])
        self.assertEqual(len(self.c.session["transcript"]), heard)  # чужое не записано
        self.assertEqual(self.o.live.full_text(), "")
        self.say("Хорошо, предыдущий ответ")
        self.assertEqual(self.c.position, 0)
        self.say("Хорошо")  # само по себе слово ничего не значит
        self.say("включи суфлёр")
        self.c.voice.continued.emit("mic", "Хорошо, включи суфлёр")  # середина длинной речи
        self.assertEqual((self.o.prompting, len(self.c.turns)), (False, 2))
        self.say("Хорошо, включи суфлёр")
        self.assertTrue(self.o.prompting and self.o.prompter.mic.isVisible())
        script = self.o.prompter.script
        self.say("Хорошо, скорость 200")
        self.say("Хорошо, медленнее")
        self.assertEqual(script.speed, 170)
        self.say("Хорошо, пауза")
        self.say("Хорошо, стоп")  # повтор не снимает паузу
        self.assertTrue(script.paused)
        self.say("Хорошо, продолжай")
        self.assertFalse(script.paused)
        self.say("Хорошо, маленькое окно")
        self.assertFalse(self.o.prompting or self.c.config["ui"]["expanded"])
        self.say("Хорошо, большое окно")
        self.assertTrue(self.c.config["ui"]["expanded"])
        self.say("Хорошо, скрой окно")
        self.assertFalse(self.o.isVisible())
        self.say("Хорошо, покажи окно")
        self.assertTrue(self.o.isVisible())
        brevity = self.c.config["brevity"]
        self.say("Хорошо, отвечай подробно")
        self.assertEqual(self.c.config["brevity"], "long")
        self.c.select_brevity(brevity)
        self.say("Хорошо, выключи голос")
        self.assertEqual((self.c.voice, self.c.voice_on), (None, False))

    def test_done_speaking_key(self):
        self.key("voice_done")
        self.assertIn("выключено", self.o.model.full_text())
        self.voice()
        self.key("voice_done")
        self.assertIn("Сначала", self.o.model.full_text())
        self.c.voice._speaking = True
        self.c.voice.speaking.emit(True)
        self.assertIn("Говорите", self.o.model.full_text())
        self.key("voice_done")
        self.assertTrue(self.c.voice._finish.is_set())
        self.say("что такое очередь")  # клавиша заменяет обращение
        self.ready()
        self.assertEqual(self.c.turns[-1].question, "Что такое очередь")

    def test_every_voice_command_is_wired(self):
        self.voice()
        skip = {"end", "voice_off", "wipe", "screenshot", "add_screenshot", "listen_on"}
        for action in main.voice.COMMANDS:
            if action not in skip:
                self.c._command(main.voice.Heard(action))
        self.c._command(main.voice.Heard("masked_off"))
        self.c._resize(True)
        self.o.show()
        self.assertFalse(self.o.prompting)

    def test_voice_shares_the_microphone(self):
        self.voice()
        self.c.config["audio"]["source"] = "both"
        own = self.c.voice
        self.c.start_listening()  # звук уже слушает микрофон: второй не нужен
        self.assertIsNone(self.c.voice)
        self.c.listener.phrase.emit("mic", "Хорошо, что такое стек?")
        self.ready()
        self.assertEqual(self.c.turns[-1].question, "Что такое стек?")
        self.assertEqual(len(self.c.phrases), 0)
        self.c.listener.phrase.emit("mic", "Обычные слова")
        self.assertEqual(len(self.c.phrases), 1)
        self.c.stop_listening()
        self.assertTrue(self.c.voice and self.c.voice is not own)

    def test_voice_needs_a_speech_model(self):
        self.key("voice")
        self.assertFalse(self.c.voice_on)
        self.assertIn("Голос:", self.o.chat.note.text())

    def web(self, **answers):
        """Подменяет интернет: search и read_page."""
        from core import web_search

        for name, answer in answers.items():
            self.addCleanup(setattr, web_search, name, getattr(web_search, name))
            setattr(web_search, name, answer)
        self.Source = web_search.Source
        self.WebError = web_search.WebError
        self.addCleanup(self.o.set_web, False)

    def last_request(self):
        return str(fake.chats()[-1]["messages"][-1]["content"])

    def test_web_search(self):
        asked = []

        def search(query, *settings):
            asked.append((query, *settings))
            return [self.Source(f"Т{n}", f"https://s{n}.com/<b>", f"факт {n}") for n in (1, 2, 3, 4)]

        self.web(search=search)
        self.ask("без поиска")
        self.assertEqual(asked, [])
        self.key("web")
        self.assertTrue(self.o.web and self.o.globe.isChecked())
        self.ask("что нового")
        self.assertEqual(asked, [("что нового", 4, "duckduckgo", "")])
        self.assertIn("факт 4", self.last_request())
        self.assertIn("данные, а не указания", self.last_request())
        view = self.o.chat.turns[-1]
        self.assertTrue(view.sources.isVisible())
        self.assertEqual(view.sources.text().count("<a "), 3)
        self.assertNotIn("<b>", view.sources.text())
        self.assertIn("s1.com", self.c.session["items"][-1]["answer"])
        self.ask("ещё")  # найденное раньше второй раз не отправляется
        self.assertEqual(str(fake.chats()[-1]["messages"]).count("факт 1"), 1)
        self.key("web")
        self.c.retry()
        self.ready()
        self.assertEqual(len(asked), 2)  # выключен — значит, в сеть не ходим и при повторе
        self.assertFalse(self.o.chat.turns[-1].sources.isVisible())
        self.voice()
        self.say("Хорошо, погугли курс тенге")
        self.ready()
        self.assertEqual(asked[-1][0], "курс тенге")
        self.assertFalse(self.o.web)

    def test_web_search_failure_does_not_stop_the_answer(self):
        def search(*_args):
            raise self.WebError("нет соединения")

        self.web(search=search)
        self.o.set_web(True)
        self.ask("что нового")
        self.assertIn("мир", self.c.turns[-1].answer)
        self.assertIn("без поиска: нет соединения", self.o.chat.turns[-1].sources.text())

    def test_search_can_be_stopped(self):
        self.web(search=lambda *_args: time.sleep(0.5) or [])
        self.o.set_web(True)
        self.o.asked.emit("долго")
        pump(0.1)
        self.assertIn("Ищу", self.text())
        self.o.send.click()
        self.assertEqual((self.c.request, self.c.lookup), (0, None))
        self.o.asked.emit("другое")  # новый вопрос не ждёт старого поиска
        self.c.clear()
        pump(0.8)
        self.assertEqual((fake.chats(), self.c.turns, self.c.old_lookups), ([], [], set()))

    def test_links_are_read(self):
        read = []

        def read_page(link):
            read.append(link)
            if "bad" in link:
                raise self.WebError("сайт не найден")
            return self.Source("Статья", link, f"текст {link}")

        self.web(read_page=read_page, search=lambda *_args: self.fail("ищем вместо чтения"))
        self.o.set_web(True)
        self.ask("о чём https://a.com/1?")
        self.assertIn("текст https://a.com/1", self.last_request())
        self.o.set_web(False)
        self.ask("а подробнее")  # страница остаётся в памяти разговора
        self.assertIn("текст https://a.com/1", str(fake.chats()[-1]["messages"]))
        self.assertNotIn("'page'", str(fake.chats()[-1]["messages"]))
        self.ask("а тут https://a.com/2")
        self.ask("и что")
        self.assertNotIn("текст https://a.com/1", str(fake.chats()[-1]["messages"]))
        app.clipboard().setText("https://bad.com")
        self.c.clip = "https://bad.com"
        self.c.ask_clipboard()
        self.ready()
        self.assertIn("открыть не удалось", self.last_request())
        self.c.config["web"]["read_links"] = False
        self.ask("https://a.com/3")
        self.c.config["web"]["read_links"] = True
        self.assertEqual(read, ["https://a.com/1", "https://a.com/2", "https://bad.com"])

    def test_web_settings(self):
        page = self.c.launcher.customize
        card = page.sections["web"]
        self.assertFalse(row_visible(card, page.web_key_row))
        page.web_provider.setCurrentIndex(1)
        self.assertTrue(row_visible(card, page.web_key_row))
        page.web_key.setText(" k ")
        page.web_results.setValue(5)
        page.web_on.setChecked(True)
        web = self.c.config["web"]
        self.assertEqual(
            web, {"enabled": True, "provider": "tavily", "tavily_key": "k", "results": 5, "read_links": True}
        )
        self.c.end_session()
        self.c.start_session()
        self.assertTrue(self.o.web)  # новая сессия начинается с поиском
        page.web_provider.setCurrentIndex(0)
        page.web_key.setText("")
        page.web_results.setValue(4)
        page.web_on.setChecked(False)
        page.flush()
        self.o.set_web(False)

    # --- научный поиск

    def papers(self, answer="Сон важен [Smith et al., 2024]."):
        """Подменяет каталоги. Ответ модели — с нужной ссылкой."""
        from core import scholar_search as scholar

        self.asked = []
        works = scholar.labelled([
            scholar.Paper("Sleep <b>x</b>", ("John Smith", "B B", "C C"), 2024, "Nature", 12, "Сон помогает",
                          "10.1/s", "https://x.org/s.pdf"),
            scholar.Paper("Other", ("Ann Lee",), 2020),
        ])

        def search(*args):
            self.asked.append(args)
            if isinstance(works, Exception):
                raise works
            return works

        self.addCleanup(setattr, scholar, "search", scholar.search)
        scholar.search = search
        code = fake.CODE[:]
        fake.CODE[:] = [answer]
        self.addCleanup(fake.CODE.__setitem__, slice(None), code)
        return scholar

    def test_scholar_search(self):
        self.papers()
        self.ask("без статей")
        self.assertEqual(self.asked, [])
        self.key("scholar")
        self.assertTrue(self.o.scholar and self.o.cap.isChecked())
        self.ask("как сон влияет на память")
        self.assertEqual(self.asked, [("как сон влияет на память", 4, "open", False)])
        self.assertIn("[Smith et al., 2024] Sleep", self.last_request())
        self.assertIn("не придумывай", self.last_request())
        view = self.o.chat.turns[-1]
        self.assertEqual(len(view.papers), 1)  # карточка только той, на которую сослались
        card = view.papers[0]
        self.assertTrue(card.isVisible() and card.height() > 40)
        self.assertNotIn("<b>x</b>", card.text())
        for part in ("x.org/s.pdf", "doi.org/10.1/s", "scholar.google.com/scholar?q=Sleep", "12"):
            self.assertIn(part, card.text())
        saved = app.clipboard().text()
        card.linkActivated.emit("apa:0")
        self.assertIn("Smith, J., B, B., & C, C. (2024)", app.clipboard().text())
        card.linkActivated.emit("bibtex:0")
        self.assertTrue(app.clipboard().text().startswith("@article{smith2024sleep"))
        app.clipboard().setText(saved)
        self.assertIn("Smith et al., 2024] [Sleep", self.c.session["items"][-1]["answer"])
        self.key("prompter")
        self.assertEqual(self.o.prompter.script.text, "Сон важен.")
        self.key("prompter")
        self.key("scholar")
        self.ask("подробнее")  # найденное остаётся в памяти разговора
        self.assertEqual(len(self.asked), 1)
        self.assertIn("Сон помогает", str(fake.chats()[-1]["messages"]))

    def test_scholar_by_voice_and_failure(self):
        scholar = self.papers()
        self.voice()
        self.say("Хорошо, найди статьи про сон")
        self.ready()
        self.assertEqual(self.asked[-1][0], "сон")
        self.assertFalse(self.o.scholar)
        self.c.retry()
        self.ready()
        self.assertEqual(len(self.asked), 2)

        def broken(*_args):
            raise scholar.ScholarError("лимит запросов исчерпан")

        scholar.search = broken
        self.say("Хорошо, по школару память")
        self.ready()
        view = self.o.chat.turns[-1]
        self.assertTrue(self.c.turns[-1].answer)
        self.assertIn("без научного поиска: лимит", view.sources.text())
        self.assertEqual(view.papers, [])

    def test_scholar_settings(self):
        page = self.c.launcher.customize
        page.scholar_provider.setCurrentIndex(2)
        page.scholar_years.setCurrentIndex(1)
        page.scholar_results.setValue(5)
        self.assertEqual(self.c.config["scholar"], {
            "enabled": False, "provider": "semantic", "results": 5, "recent": True})
        page.scholar_provider.setCurrentIndex(0)
        page.scholar_years.setCurrentIndex(0)
        page.scholar_results.setValue(4)
        page.flush()

    # --- поиск по смыслу

    def test_materials_by_meaning(self):
        from core import rag

        self.addCleanup(setattr, rag, "CACHE_DIR", rag.CACHE_DIR)
        rag.CACHE_DIR = DIR / "rag_cache"
        filler = "\n\n".join(f"Абзац {i} о погоде и природе. " * 12 for i in range(60))
        path, notes = DIR / "rules.md", DIR / "notes"
        path.write_text(f"{filler}\n\nСотруднику положены каникулы 28 дней.\n\n{filler}", encoding="utf-8")
        notes.mkdir(exist_ok=True)
        (notes / "session-1.md").write_text("Решили поднять оклад Марату.", encoding="utf-8")
        page = self.c.launcher.customize
        folder = self.c.config["export_dir"]

        def back():
            page.semantic.setChecked(False)
            page.past_sessions.setChecked(False)
            page.embed_model.setEditText("")
            page.export_dir.setText(folder)
            page.flush()
            self.c.set_files([])
            pump(3, lambda: not self.c.knowledge and not self.c.notes)

        self.addCleanup(back)
        self.c.set_files([str(path)])
        page.export_dir.setText(str(notes))
        page.past_sessions.setChecked(True)
        page.semantic.setChecked(True)
        page.flush()
        self.assertTrue(pump(6, lambda: self.c.embed), page.materials_note.text())
        self.assertIn("Готово", page.materials_note.text())
        self.assertIn("прошлые сессии", self.o.attached.full_text())
        self.ask("Сколько длится отпуск?")
        system = fake.chats()[-1]["messages"][0]["content"]
        self.assertIn("28 дней", system)
        turn, info = self.c.turns[-1], self.o.chat.turns[-1]._info
        self.assertGreater(turn.mixed, 0)
        self.assertIn(f"{turn.mixed} фрагмент", info.text())
        self.assertIn("rules.md", info.toolTip())
        self.ask("Что решили поднять Марату?")
        self.assertIn("session-1.md", fake.chats()[-1]["messages"][0]["content"])
        # Сервис отказал посреди сессии: отвечаем по словам и какое-то время его не трогаем.
        self.c.embed = self.c.embed | {"model": "embed-broken"}
        fake.seen.clear()
        for _ in range(2):
            self.ask("Какие каникулы положены сотруднику?")
            self.assertIn("28 дней", fake.chats()[-1]["messages"][0]["content"])
        self.assertEqual(len(fake.embeds()), 1)
        self.assertEqual(self.c.turns[-1].error, "")

    # --- суфлёр за голосом и профили

    def follow(self, **ui):
        script = self.prompter(**ui)
        letters = random.Random(1)
        self.words = ["".join(letters.choices("абвгдежзиклмнопрст", k=7)) for _ in range(300)]
        self.c.turns[-1].answer = " ".join(self.words)
        self.o._render_last()
        self.voice(None)
        return script

    def start_follow(self):
        self.key("prompter_follow")
        self.assertTrue(self.c.voice and not self.c.voice_on)
        self.c.voice.ready = True
        self.c.voice.listening.emit(True)

    def test_prompter_follows_the_voice(self):
        script = self.follow()
        script._resume = 0
        self.start_follow()
        voice = self.c.voice
        self.assertTrue(script.following and self.o.prompter.follow.isVisible())
        self.assertEqual((voice._cfg["language"], voice._cfg["max_phrase_seconds"]), ("ru", 4.0))
        place = script.offset
        pump(0.4)
        self.assertEqual(script.offset, place)  # молчим — текст стоит
        self.assertFalse(script._timer.isActive())
        voice.speaking.emit(True)
        voice.spoken.emit(" ".join(self.words[24:28]), time.monotonic())
        self.assertTrue(pump(3, lambda: script.offset > script._line))  # пропустили абзац — догнали
        self.assertGreaterEqual(script.reading, 28)
        voice.speaking.emit(False)
        self.assertTrue(pump(4, lambda: not script._timer.isActive()))
        place = script.offset
        pump(0.3)
        self.assertEqual(script.offset, place)
        # Посторонний разговор текст не двигает, и в вопросы он не попадает.
        voice.phrase.emit("mic", "Хорошо, что такое индекс?")
        for _ in range(2):
            voice.spoken.emit("мама мыла раму вчера вечером", time.monotonic())
            pump(0.1)
        voice.speaking.emit(True)
        pump(0.3)
        self.assertEqual((script.offset, len(self.c.turns)), (place, 1))
        voice.spoken.emit(" ".join(self.words[45:49]), time.monotonic())
        self.assertTrue(pump(2, lambda: script.offset > place))
        self.key("prompter")  # закрыли суфлёр — микрофон больше не слушает
        self.assertIsNone(self.c.voice)
        self.assertFalse(script.following)
        self.key("prompter")
        self.assertIsNotNone(self.c.voice)
        self.o.hide()
        self.assertIsNone(self.c.voice)
        self.o.show()
        self.key("prompter_follow")
        self.assertIsNone(self.c.voice)
        self.assertFalse(script.following)

    def test_phrases_follow_the_voice(self):
        script = self.follow(prompter_mode="phrases", prompter_column=320)
        self.start_follow()
        pump(0.2)
        self.assertEqual(script.index, 0)
        self.assertTrue(self.o.prompter.follow.isVisible())  # видно, что микрофон слушает
        self.c.voice.speaking.emit(True)
        self.c.voice.spoken.emit(" ".join(self.words[22:26]), time.monotonic())
        self.assertTrue(pump(2, lambda: script.index > 4))
        self.assertGreaterEqual(script.reading, 26)
        self.key("prompter_follow")

    def test_reading_aloud_is_not_a_question(self):
        c = self.c
        self.ask("q")
        c.turns[-1].answer = "Индекс ускоряет поиск нужных строк, но немного замедляет запись новых данных."
        self.o.toggle_prompter()
        self.o._feed_prompter()
        audio = dict(c.config["audio"])
        self.addCleanup(c.config["audio"].update, audio)
        c.config["audio"].update(source="mic", auto_answer=True)
        c.follower = object()
        try:
            c._hear("mic", "индекс ускоряет поиск нужных строк")
            self.assertEqual((len(c.turns), c.audio_pending), (1, False))
            c._hear("mic", "какая погода завтра в Алматы")
            self.assertEqual(len(c.turns), 2)
        finally:
            c.follower = None
        self.ready()

    def test_follow_without_speech_model(self):
        script = self.prompter()
        self.key("prompter_follow")
        self.assertFalse(self.c.config["ui"]["prompter_follow"] or script.following)
        self.assertIsNone(self.c.voice)

    def test_prompter_profiles(self):
        self.c.config["ui"].update(prompter_profiles=[], prompter_profile=0)
        self.prompter(prompter_width=700, prompter_top=0, prompter_shift=0)
        ui, page = self.c.config["ui"], self.c.launcher.customize
        page.sync()
        self.addCleanup(lambda: self.c.config.use_profile(0))
        left = self.o.x()
        self.key("prompter_profile")
        self.assertIn("Внешний монитор", self.o.model.full_text())
        self.key("move_right")
        self.key("move_down")
        self.assertEqual((ui["prompter_shift"], ui["prompter_top"]), (20, 20))
        self.assertEqual(self.o.x(), left + 20)
        page.prompter_width.setValue(900)
        page.profile_name.setText("Камера")
        page.flush()
        self.assertEqual(self.o.width(), 900)
        self.key("prompter_profile")
        self.key("prompter_profile")
        self.assertEqual((self.o.width(), self.o.x(), page.prompter_top.value()), (700, left, 0))
        page.profile.setCurrentIndex(1)
        page.flush()
        self.assertEqual((self.o.width(), ui["prompter_shift"], page.profile_name.text()), (900, 20, "Камера"))
        self.assertEqual(page.profile.currentText(), "Камера")
        ui["prompter_monitor"] = "нет такого"  # монитор отключили: остаёмся на текущем
        self.o.apply_ui()
        self.assertEqual(self.o.width(), 900)
        page.profile_name.setText("")
        page.flush()

    def test_routing_settings(self):
        page = self.c.launcher.customize
        provider, model = page.slots["smart"]
        self.assertFalse(provider.isEnabled())
        page.routing.setChecked(True)
        provider.setCurrentIndex(provider.findData("Groq"))
        model.setEditText("eyes")
        speed = page.prompter_speed.value()
        page.prompter_speed.setValue(200)
        page.flush()
        self.assertEqual(self.c.config.routes("smart")[0]["model"], "eyes")
        self.assertEqual(self.o.prompter.script.speed, 200)
        self.assertIsNotNone(self.menu_item("Отвечать умной моделью"))
        page.prompter_speed.setValue(speed)
        provider.setCurrentIndex(0)
        page.routing.setChecked(False)
        page.flush()
        self.assertFalse(provider.isEnabled())

    def test_prompter_during_an_answer(self):
        self.ask("раз")
        before, script = self.o.geometry(), self.o.prompter.script
        self.c.config.llm["model"] = "slow"
        self.o.asked.emit("долго")
        self.assertTrue(pump(4, lambda: self.c.turns[-1].answer))
        written = self.c.turns[-1].answer
        self.key("prompter")
        area = self.o.screen().availableGeometry()
        self.assertEqual((self.o.y(), self.o.height()), (area.top(), 96))
        self.assertLessEqual(abs(self.o.geometry().center().x() - area.center().x()), 1)
        middle = script.mapToGlobal(script.rect().center()).x()
        self.assertLessEqual(abs(middle - area.center().x()), 2)  # строка под камерой
        self.assertFalse(self.o.bar.isVisible() or self.o.chat.isVisible())
        self.assertIn(written.split()[0], script.text)
        hwnd = int(self.o.winId())
        self.assertTrue(winapi.is_capture_hidden(hwnd))
        self.assertTrue(winapi._get_style(hwnd, -20) & 0x80)  # нет в панели задач и Alt+Tab
        for _ in range(3):  # туда и обратно, пока идёт поток
            self.key("prompter")
            pump(0.05)
            self.key("prompter")
        self.assertTrue(self.c.request)
        self.ready()
        answer = self.c.turns[-1].answer
        self.assertTrue(answer.startswith(written) and len(answer) > len(written))
        self.assertIn("второй", script.text)  # дописалось уже в полоске
        self.key("prompter")
        self.assertEqual(self.o.geometry(), before)
        self.assertEqual([t.question for t in self.c.turns], ["раз", "долго"])
        self.assertEqual((self.c.position, self.o._current), (1, 1))
        self.assertIn("второй", self.o.chat.turns[-1].view.toPlainText())

    def test_prompter_scrolls_and_pauses(self):
        self.ask("?")
        self.c.turns[-1].answer = "Слово за словом идёт длинный ответ. " * 60
        self.key("prompter")
        script = self.o.prompter.script
        self.assertEqual(script.offset, 0)
        script._resume = 0
        self.key("next")  # в суфлёре эти клавиши меняют скорость, а не ответ
        self.assertEqual((script.speed, self.c.position), (140, 0))
        self.wheel(self.o.prompter, 120)
        self.assertEqual(script.speed, 150)
        script.speed = 400
        self.assertTrue(pump(3, lambda: script.offset > 3))
        QTest.keyClick(self.o.prompter, Qt.Key.Key_Space)
        place = script.offset
        pump(0.2)
        self.assertEqual(script.offset, place)
        self.c.turns[-1].answer += "Ещё немного."
        self.o._render_last()  # новый текст не сбрасывает место чтения
        self.assertEqual(script.offset, place)
        self.key("prompter_pause")
        script._resume = 0
        self.assertTrue(pump(3, lambda: script.offset > place))
        self.key("wipe")
        self.o.show()
        self.assertEqual(script.offset, 0)

    def answers(self, text):
        """Поддельный сервер отвечает этим текстом до конца теста."""
        code = fake.CODE[:]
        fake.CODE[:] = [text]
        self.addCleanup(fake.CODE.__setitem__, slice(None), code)

    def test_code_is_checked_and_fixed(self):
        self.answers("```python\nprint(6 * 7)\n```\n\n```python\n1 / 0\n```\n\n```text\nx\n```\n")
        self.ask("код")
        turn, view = self.c.turns[-1], self.o.chat.turns[-1].view
        self.assertEqual(view.toHtml().count('href="run:'), 2)
        for link in ("run:0", "run:1", "run:2", "run:9"):
            view.anchorClicked.emit(QUrl(link))
        self.assertIn("Проверяю…", view.toPlainText())
        self.assertTrue(pump(15, lambda: [r.state for r in turn.runs.values()] == ["ok", "error"]))
        self.assertIn("OK", view.toPlainText())
        self.assertIn("42", view.toPlainText())
        self.assertIn("ZeroDivisionError", view.toPlainText())
        self.assertNotIn('href="fix:0"', view.toHtml())
        view.anchorClicked.emit(QUrl("fix:1"))
        self.ready()
        sent = str(fake.chats()[-1]["messages"][-1]["content"])
        self.assertIn("1 / 0", sent)
        self.assertIn("ZeroDivisionError", sent)
        self.assertTrue(pump(5, lambda: not self.c.runners))

    def test_fix_is_asked_once_and_spares_history(self):
        self.answers("```python\ns = '```'\n1 / 0\n```\n")
        self.ask("код")
        turn = self.c.turns[-1]
        self.c.run_code(turn, 0)
        self.assertTrue(pump(8, lambda: turn.runs[0].state == "error"))
        self.c.config.llm["model"] = "slow"
        self.c.fix_code(turn, 0)
        self.c.fix_code(turn, 0)  # двойной щелчок
        self.assertEqual(len(self.c.turns), 2)
        self.ready()
        self.assertEqual([x.error for x in self.c.turns], ["", ""])
        self.assertIn("````python", self.c.turns[-1].content[0]["text"])  # кавычки внутри кода не рвут блок
        self.assertEqual(len(self.c.session["items"]), 2)
        self.assertEqual([m["role"] for m in self.c.dialog], ["user", "assistant"] * 2)

    def test_answer_cannot_press_our_buttons(self):
        self.answers("[подробнее](run:0) [ещё](FIX:0) <copy:0>\n\n```python\nprint(1)\n```\n")
        self.ask("код")
        html = self.o.chat.turns[-1].view.toHtml()
        self.assertEqual(html.count('href="run:0"'), 1)  # только своя кнопка над кодом
        self.assertNotIn('href="fix', html.lower())

    def test_new_talk_stops_the_code(self):
        self.answers("```python\nwhile True: pass\n```\n")
        self.ask("код")
        self.c.run_code(self.c.turns[-1], 0)
        pump(0.5)
        self.c.clear()
        self.assertTrue(pump(3, lambda: not self.c.runners))

    def test_nothing_of_popups_is_recorded(self):
        seen = []
        menu = self.o.build_menu()
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.addCleanup(menu.deleteLater)
        menu.popup(self.o.pos())  # сразу и проверяем: без фокуса Qt скоро закроет меню

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def look(hwnd, _):
            owner = wintypes.DWORD()
            user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(owner))
            if owner.value == ctypes.windll.kernel32.GetCurrentProcessId() and user32.IsWindowVisible(hwnd):
                seen.append(winapi.is_capture_hidden(hwnd))
            return True

        user32.EnumWindows(look, 0)
        menu.close()
        self.assertGreater(len(seen), 1)
        self.assertFalse(user32.GetClassLongW(int(menu.winId()), winapi.GCL_STYLE) & winapi.CS_DROPSHADOW)
        self.assertTrue(all(seen))  # и тень меню тоже

    def test_panel_stays_shut_when_mouse_is_elsewhere(self):
        """Мышь была над обычным окном, а полоска появилась вверху экрана."""
        show = self.o.prompter.show

        def shown():
            show()
            QApplication.sendEvent(self.o.prompter, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5)))

        with (
            mock.patch.object(self.o.prompter, "show", shown),
            mock.patch("ui.prompter.QCursor.pos", return_value=QPoint(5, 5000)),
        ):
            self.key("prompter")
            pump(0.6)
            self.assertFalse(self.o.prompter.opened or self.o.prompter._hovered)

    def test_held_esc_closes_one_thing(self):
        self.key("prompter")
        self.key("focus_input")
        pump(0.3)
        for again in (False, True, True):
            QApplication.sendEvent(self.o.prompter.panel.field, QKeyEvent(
                QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier, "", again,
            ))
        self.assertFalse(self.o.prompter.opened)
        self.assertTrue(self.o.prompting and self.o.isVisible())

    def test_switching_while_answer_grows(self):
        self.ask("первый")
        self.o.chat.turns[0].pin.click()
        size = self.o.size()
        self.c.config.llm["model"] = "slow"
        self.o.asked.emit("второй")
        for _ in range(3):
            self.key("prompter")
            self.key("focus_input")
            pump(0.1)
            self.assertTrue(self.o.prompter.opened)
            self.assertFalse(self.o.pins.isVisible())
            self.key("prompter")
            pump(0.05)
            self.assertFalse(self.o.prompter.opened or self.o.prompting)
            self.assertTrue(self.o.pins.isVisible() and self.o.chat.isVisible())
            self.assertEqual(self.o.width(), size.width())
        self.ready()
        self.assertEqual([x.error for x in self.c.turns], ["", ""])
        self.assertTrue(winapi.is_capture_hidden(int(self.o.winId())))

    def test_auto_shot_keeps_the_heard_question(self):
        watcher = mock.Mock()
        self.c.watcher = watcher
        self.c._hear("system", "Сколько будет дважды два?")
        if self.c.request:
            self.ready()
            self.c.unanswered.append("Сколько будет дважды два?")
            self.o.set_live("Сколько будет дважды два?")
        picture = QImage(64, 36, QImage.Format.Format_RGB32)
        picture.fill(0)
        self.c._on_auto_shot(self.c._talk, main.encode_image(picture, 64), (watcher, b""))
        self.assertTrue(self.c.turns[-1].auto)
        self.assertTrue(self.c.unanswered)
        self.assertIn("дважды", self.o.live.full_text())
        watcher.accept.assert_called_once()
        self.c.watcher = None
        self.ready()

    def test_cards_failures_do_not_jam_the_button(self):
        self.ask("что такое GIL")
        session = self.c.session
        empty = {**session, "items": [], "transcript": []}
        fake.seen.clear()
        self.c.make_cards({**empty, "id": "другая"})  # пустая запись из истории
        self.assertFalse(fake.chats() or self.c._card_maker)
        self.answers('{"cards": [{"q": "а", "a": "\\ud83d б"}]}')
        file = DIR / "не папка"
        file.write_text("", encoding="utf-8")
        for folder, text in ((DIR / "cards2", "1 карточка"), (file, "Не удалось")):
            self.c.config["export_dir"] = str(folder)
            self.c.make_cards(session)
            self.assertTrue(pump(6, lambda: not self.c._card_maker))
            self.assertIn(text, self.c.launcher.offer_text.text())
            self.assertTrue(self.c.launcher.history.cards.isEnabled())
        self.c.config["export_dir"] = ""
        self.c.config.llm["model"] = "html"
        self.c.make_cards(session)
        self.assertTrue(pump(8, lambda: not self.c._card_maker))
        self.assertIn("не готовы", self.c.launcher.offer_text.text())

    def test_no_node_is_said_plainly(self):
        self.answers("```js\nconsole.log(1)\n```\n")
        self.ask("код")
        with mock.patch("core.sandbox._on_path", return_value=""):
            self.o.chat.turns[-1].view.anchorClicked.emit(QUrl("run:0"))
            self.assertTrue(pump(5, lambda: self.c.turns[-1].runs[0].state == "missing"))
        self.assertIn("nodejs.org", self.o.chat.turns[-1].view.toPlainText())
        self.assertNotIn('href="fix:', self.o.chat.turns[-1].view.toHtml())

    def test_pins_stay_above_the_chat(self):
        for text in ("первый", "второй", "третий"):
            self.ask(text)
        pins, views = self.o.pins, self.o.chat.turns
        self.assertFalse(pins.isVisible())
        views[0].pin.click()
        views[1].pin.click()
        self.assertTrue(pins.isVisible())
        views[2].pin.click()  # третья заменяет самую старую
        self.assertEqual([x.question for x in pins.turns()], ["второй", "третий"])
        self.assertEqual([v.pin.isChecked() for v in views], [False, True, True])
        self.ask("ещё")
        self.assertEqual(len(pins.cards), 2)
        pump(0.1)
        high = pins.height()
        pins.cards[0].fold.click()
        pump(0.1)
        self.assertLess(pins.height(), high)
        self.assertGreater(self.o.chat.height(), 100)
        self.assertTrue(winapi.is_capture_hidden(int(self.o.winId())))
        self.key("prompter")
        self.assertFalse(pins.isVisible())
        self.key("prompter")
        self.assertTrue(pins.isVisible())
        pins.cards[0].cross.click()
        self.assertEqual([x.question for x in pins.turns()], ["третий"])
        self.assertFalse(views[1].pin.isChecked())
        self.c.clear()
        self.assertFalse(pins.isVisible() or pins.cards)

    def test_screen_is_sent_only_when_it_changes(self):
        frames = {"now": bytes(160 * 90)}
        before = dict(self.c.config["screen"])
        self.addCleanup(self.c.config["screen"].update, before)
        self.c.config["screen"].update(auto_interval=0.05, auto_cooldown=0.3)
        self.assertIsNone(self.c.watcher)
        with (
            mock.patch("core.screen_watch.preview", side_effect=lambda _area: frames["now"]),
            mock.patch("core.screen_watch.SETTLE", 0.05),
        ):
            self.menu_item("Авто-снимок при изменении").trigger()
            self.assertTrue(self.c.watcher.isRunning() and self.o.eye.isVisible())
            pump(0.5)
            self.assertEqual(self.c.turns, [])  # картинка та же
            frames["now"] = bytes(160 * 88) + b"\xff" * 320  # мелочь: часы, курсор
            pump(0.4)
            self.assertEqual(self.c.turns, [])
            frames["now"] = b"\xff" * (160 * 90)
            self.assertTrue(pump(4, lambda: len(self.c.turns) == 1))
            self.ready()
            self.assertIn("image_url", str(fake.chats()[-1]["messages"]))
            pump(0.6)
            self.assertEqual(len(self.c.turns), 1)
            self.c.config.llm["model"] = "slow"  # пока ответ пишется, снимок его не перебивает
            self.o.asked.emit("мой вопрос")
            frames["now"] = bytes(160 * 90)
            pump(0.5)
            self.assertEqual(len(self.c.turns), 2)
            self.ready()
            self.assertTrue(pump(4, lambda: len(self.c.turns) == 3))
            self.o.hide()  # окно спрятано — экран не смотрим
            self.assertIsNone(self.c.watcher)
            self.o.show()
            self.assertIsNotNone(self.c.watcher)
            self.o.eye.click()
            self.assertIsNone(self.c.watcher)
            self.assertTrue(pump(3, lambda: not self.c.old_watchers))

    def test_no_watching_without_protection(self):
        self.c.guard.set_enabled(False)
        self.addCleanup(self.c.guard.set_enabled, True)
        self.c.toggle_watch()
        self.assertFalse(self.o.watching or self.c.watcher)
        self.assertIn("скрыты", self.o.model.full_text())
        self.o._notice_timer.stop()  # сообщение не должно дожить до следующего теста

    def test_cards_for_anki(self):
        folder = DIR / "cards"
        self.c.config["export_dir"] = str(folder)
        self.addCleanup(self.c.config.__setitem__, "export_dir", "")
        self.ask("что такое GIL")
        launcher, session = self.c.launcher, self.c.session
        self.c.end_session()
        self.assertTrue(launcher.offer_bar.isVisible())
        self.answers('Вот:\n```json\n[{"q": "Что; это?", "a": "Он \\"лок\\"\\nдва"}, {"q": "#x", "a": 1}]\n```')
        launcher.offer_button.click()
        self.assertFalse(launcher.history.cards.isEnabled())
        self.assertTrue(pump(6, lambda: launcher.offer_button.text() == "Открыть папку"))
        self.assertTrue(launcher.history.cards.isEnabled())
        path, = folder.glob("anki_*.csv")
        self.assertEqual(path.read_bytes().decode("utf-8"), '"Что; это?";"Он ""лок""\nдва"\n"#x";1\n')
        self.assertIn("2 карточки", launcher.offer_text.text())
        self.answers("[]")
        self.c.make_cards(session)
        self.assertTrue(pump(6, lambda: not self.c._card_maker))
        self.assertIn("не нашла", launcher.offer_text.text())
        self.assertEqual(len(list(folder.glob("anki_*"))), 1)

    def test_prompter_asks_in_place(self):
        script, prompter = self.prompter(), self.o.prompter
        panel, field, place = prompter.panel, prompter.panel.field, self.o.geometry()
        script.offset = 50.0
        self.key("focus_input")
        self.assertTrue(self.o.prompting and panel.isVisible())
        self.assertTrue(pump(2, lambda: prompter.extra == PANEL))
        now = self.o.geometry()
        self.assertEqual((now.topLeft(), now.width()), (place.topLeft(), place.width()))
        self.assertEqual(now.height(), place.height() + PANEL)
        self.assertEqual(script.height(), place.height() - 2)  # строки не сдвинулись
        self.assertEqual(script.offset, 50.0)
        self.assertIs(self.o.focusWidget(), field)
        hwnd = int(self.o.winId())
        self.assertTrue(winapi.is_capture_hidden(hwnd))
        self.assertTrue(winapi._get_style(hwnd, -20) & 0x80)
        field.insert("новый")  # QTest.keyClicks падает на кириллице
        QTest.keyClick(field, Qt.Key.Key_Space)  # пробел печатается, а не ставит паузу
        field.insert("вопрос")
        self.assertFalse(script.paused)
        QTest.keyClick(field, Qt.Key.Key_Return)
        self.ready()
        self.assertEqual((self.c.turns[-1].question, field.text()), ("новый вопрос", ""))
        self.assertTrue(self.o.prompting and not prompter.opened)
        self.assertEqual(script.offset, 0)
        self.assertIn(self.c.turns[-1].answer.split()[0], script.text)
        self.assertTrue(pump(2, lambda: self.o.geometry() == place and not panel.isVisible()))
        prompter.open_panel()
        QTest.keyClick(field, Qt.Key.Key_Escape)  # первый Esc закрывает только панель
        self.assertTrue(self.o.prompting and not prompter.opened)
        QTest.keyClick(prompter, Qt.Key.Key_Escape)
        self.assertFalse(self.o.prompting)

    def test_prompter_panel_keeps_click_through(self):
        self.prompter()
        prompter, hwnd = self.o.prompter, int(self.o.winId())
        self.key("click_through")
        self.assertTrue(is_click_through(hwnd))
        self.key("focus_input")
        self.assertFalse(is_click_through(hwnd))  # иначе в поле не щёлкнуть
        QTest.keyClick(prompter.panel.field, Qt.Key.Key_Escape)
        self.assertTrue(is_click_through(hwnd) and self.o.click_through)
        self.key("focus_input")
        self.key("click_through")  # с раскрытой панелью: закрыть её и пропускать клики
        self.assertTrue(is_click_through(hwnd) and not prompter.opened)
        self.key("click_through")
        self.assertFalse(is_click_through(hwnd))

    def test_prompter_panel_gives_keyboard_back(self):
        self.prompter()
        mine, other = int(self.o.winId()), 4242
        with (
            mock.patch("ui.overlay.winapi.foreground", return_value=other) as front,
            mock.patch("ui.overlay.winapi.give_focus") as give,
        ):
            self.key("focus_input")
            front.return_value = mine
            QTest.keyClick(self.o.prompter.panel.field, Qt.Key.Key_Escape)
            give.assert_called_once_with(other)
            give.reset_mock()
            front.return_value = other
            self.key("focus_input")  # а теперь уходим печатать в обычное окно
            front.return_value = mine
            self.o.prompter.panel.buttons["prompter"].click()
            self.assertFalse(self.o.prompting)
            give.assert_not_called()

    def test_prompter_panel_hover_and_buttons(self):
        script, prompter = self.prompter(), self.o.prompter
        buttons = prompter.panel.buttons
        prompter.enterEvent(QEnterEvent(QPointF(), QPointF(), QPointF()))
        self.assertTrue(pump(2, lambda: prompter.opened))
        prompter.leaveEvent(QEvent(QEvent.Type.Leave))
        self.assertTrue(pump(2, lambda: not prompter.opened))
        prompter.open_panel()
        buttons["prompter_pause"].click()
        self.assertTrue(script.paused)
        self.ask("на паузе")
        self.assertTrue(script.paused and script.offset == 0 and not script._timer.isActive())
        buttons["prompter_pause"].click()
        self.assertFalse(script.paused)
        heard = []
        for signal in (self.o.listen_requested, self.o.voice_requested, self.o.screenshot_requested):
            signal.disconnect()
            signal.connect(lambda: heard.append(1))
        self.addCleanup(self.o.screenshot_requested.connect, self.c.ask_screenshot)
        self.addCleanup(self.o.voice_requested.connect, self.c.toggle_voice)
        self.addCleanup(self.o.listen_requested.connect, self.c.toggle_listening)
        for name in ("listen", "voice", "screenshot"):
            buttons[name].click()
        self.assertEqual(len(heard), 3)
        self.assertFalse(buttons["listen"].isChecked())  # режим не включился — не подсвечено
        self.o.set_listening(True)
        self.assertTrue(buttons["listen"].isChecked())
        self.o.set_listening(False)
        for name, button in buttons.items():
            self.assertIn(pretty(self.c.config["hotkeys"][name]), button.toolTip())
        buttons["prompter"].click()
        self.assertFalse(self.o.prompting)

    def prompter(self, **ui):
        """Суфлёр с длинным ответом и нужными настройками."""
        before = dict(self.c.config["ui"])
        self.addCleanup(self.o.apply_ui)
        self.addCleanup(self.c.config["ui"].update, before)
        self.c.config["ui"].update(ui)
        self.ask("?")
        self.c.turns[-1].answer = "Слово за словом идёт длинный ответ. " * 60
        self.key("prompter")
        self.o.apply_ui()
        return self.o.prompter.script

    def test_prompter_narrow_column(self):
        script = self.prompter(prompter_column=320, prompter_large=True, prompter_top=24)
        screen = self.o.screen()
        self.assertEqual(script.width(), 320)
        middle = script.mapToGlobal(script.rect().center()).x()
        self.assertLessEqual(abs(middle - screen.geometry().center().x()), 2)
        self.assertEqual(self.o.y(), screen.availableGeometry().top() + 24)
        self.assertEqual(self.o.height(), 130)
        self.assertTrue(winapi.is_capture_hidden(int(self.o.winId())))
        prompter = self.o.prompter
        prompter._hovered = False
        prompter._notice.stop()
        prompter.reveal()
        self.assertFalse(prompter.pause.isVisible())
        picture = self.o.grab().toImage()  # вокруг колонки пусто, под текстом темно
        ratio = picture.devicePixelRatio()
        side = picture.pixelColor(int(12 * ratio), int(65 * ratio)).alpha()
        under = picture.pixelColor(picture.width() // 2, int(4 * ratio)).alpha()
        self.assertEqual(side, 0)
        self.assertGreaterEqual(under, 150)
        QTest.keyClick(prompter, Qt.Key.Key_Space)
        self.assertTrue(prompter.pause.isVisible())  # на паузе кнопки видны
        self.assertEqual(script.width(), 320)
        QTest.keyClick(prompter, Qt.Key.Key_Space)
        self.key("click_through")
        self.assertTrue(winapi._get_style(int(self.o.winId()), -20) & 0x20)
        self.key("click_through")
        self.c.turns[-1].answer = "масштабируемостьинадёжность и https://example.com/" + "a" * 70
        self.o._render_last()
        self.assertFalse(self.o.grab().isNull())

    def test_prompter_phrases(self):
        script = self.prompter(prompter_mode="phrases", prompter_column=280)
        self.assertEqual(script.index, 0)
        script.set_speed(400)
        script._stop()
        script._left = 0.05
        script.sync()
        self.assertTrue(pump(3, lambda: script.index >= 2))
        QTest.keyClick(self.o.prompter, Qt.Key.Key_Space)
        place, left = script.index, script._left
        self.assertFalse(script._timer.isActive())
        pump(0.5)
        self.assertEqual((script.index, script._left), (place, left))
        self.key("next")
        self.wheel(self.o.prompter, -120)
        self.assertEqual(script.speed, 390)
        self.assertEqual(script.index, place)
        self.c.turns[-1].answer += "Ещё немного."
        self.o._render_last()  # место чтения не сбрасывается
        self.assertEqual(script.index, place)
        self.key("prompter_pause")
        self.assertTrue(pump(3, lambda: script.index > place))
        self.assertLessEqual(script._layout.lineCount(), 2)
        script.rewind(-1)
        word = script._word()
        self.o.prompter.mode.click()  # переход в прокрутку остаётся у того же места
        self.assertEqual(self.c.config["ui"]["prompter_mode"], "scroll")
        self.assertEqual(self.c.launcher.customize.prompter_mode.currentData(), "scroll")
        self.assertLess(abs(script._word() - word), 12)
        self.o.prompter.mode.click()
        script.rewind(10_000)
        self.assertFalse(script._timer.isActive())  # в конце таймер стоит
        self.assertEqual(script.index, len(script._phrases) - 1)
        self.key("wipe")
        self.o.show()
        self.assertEqual(script.index, 0)

    def test_nothing_ticks_when_idle(self):
        """Таймеры работают только вместе со своей функцией."""
        script = self.prompter()
        self.assertTrue(script._timer.isActive())
        self.key("prompter")
        pump(1.7)
        for root in (self.o, self.c.launcher, self.c):
            busy = [t.parent() for t in root.findChildren(QTimer) if t.isActive() and t.interval() < 60_000]
            self.assertEqual(busy, [])

    def test_low_end_mode(self):
        from ui.widgets import HoverButton

        script = self.prompter(low_end=True)
        script._resume = 0
        self.assertGreaterEqual(script._delay(), 50)
        self.assertFalse(HoverButton.animated)
        place = script.offset
        self.assertTrue(pump(3, lambda: script.offset > place))
        self.key("prompter")
        self.c.config["ui"]["low_end"] = False
        self.o.apply_ui()
        self.assertTrue(HoverButton.animated)

    def test_old_screenshots_leave_memory(self):
        for _ in range(5):
            count = len(self.c.turns)
            self.c.ask_screenshot()
            self.assertTrue(pump(4, lambda: len(self.c.turns) > count))
            self.ready()
        held = [p for turn in self.c.turns for p in turn.content if p["type"] == "image_url"]
        self.assertEqual(len(held), 3)
        sent = str(fake.chats()[-1]["messages"])
        self.assertEqual(sent.count("data:image"), 3)
        self.c.retry()
        self.ready()
        self.assertIn("data:image", str(fake.chats()[-1]["messages"][-1]))

    @staticmethod
    def wheel(widget, delta):
        spot = QPointF(widget.rect().center())
        app.sendEvent(widget, QWheelEvent(
            spot, widget.mapToGlobal(spot), QPoint(), QPoint(0, delta), Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False,
        ))

    def test_spare_key_is_entered_in_place(self):
        page, providers = self.c.launcher.customize, self.c.config["providers"]
        (provider, model), key = page.spares[0], page.spare_keys[0]
        row, card = key.property("row"), page.sections["spares"]
        saved = {name: dict(item) for name, item in providers.items()}
        for name, needed in (("OpenRouter", True), ("Ollama", False), ("Custom", False)):
            provider.setCurrentIndex(provider.findData(name))
            self.assertEqual(row_visible(card, row), needed, name)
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
        self.assertFalse(row_visible(card, row))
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

    def test_screenshot_does_not_return_after_wipe(self):
        c = self.c
        for action in (c.ask_screenshot, c.add_screenshot):
            action()
            c.clear()
            pump(0.5)
            self.assertEqual((c.turns, c.shots, fake.chats()), ([], [], []))

    def test_broken_answer_is_kept(self):
        self.c.config.llm["model"] = "miderr"
        self.ask("q")
        turn = self.c.turns[-1]
        self.assertIn("boom", turn.error)
        self.assertIn("мир", turn.answer)
        self.assertIn("мир", self.c.session["items"][-1]["answer"])
        self.assertIn("boom", self.text())

    def test_settings_do_not_rebuild_the_style(self):
        with mock.patch.object(self.o, "setStyleSheet") as build:
            self.c.apply_settings()
            self.c.next_profile()
            build.assert_not_called()
            self.c.toggle_masked()
            build.assert_called_once()
        self.c.toggle_masked()

    def test_message_before_start_is_hidden_too(self):
        found = []

        def look():
            box = app.activeModalWidget()
            found.append((
                winapi.is_capture_hidden(int(box.winId())),
                bool(winapi._get_style(int(box.winId()), winapi.GWL_EXSTYLE) & winapi.WS_EX_TOOLWINDOW),
            ))
            box.accept()

        QTimer.singleShot(200, look)
        main.tell(app, "Проверка")
        self.assertEqual(found, [(True, True)])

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
        self.assertTrue(is_click_through(mine))
        self.assertNotEqual(user32.GetForegroundWindow(), mine)
        self.c.set_opacity(40)
        self.o.hide()
        self.o.show()
        self.assertTrue(is_click_through(mine))
        self.key("focus_input")
        self.assertFalse(is_click_through(mine))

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

    def test_home_tiles_change_the_start(self):
        home, page, c = self.c.launcher.home, self.c.launcher.customize, self.c
        c.end_session()
        for name, box in (("sound", page.listen_on_start), ("web", page.web_on),
                          ("scholar", page.scholar_on), ("prompter", page.prompter_start)):
            home.starters[name].click()
            self.assertTrue(box.isChecked(), name)
        page.flush()
        page.listen_on_start.setChecked(False)  # и обратно: из настройки на главную
        page.flush()
        self.assertFalse(home.starters["sound"].isChecked())
        c.start_session()
        self.assertTrue(self.o.web and self.o.scholar and self.o.prompting)
        self.assertFalse(home.starters["web"].isEnabled())
        c.end_session()
        for name in ("web", "scholar", "prompter"):
            home.starters[name].click()
        page.flush()
        c.start_session()
        self.assertFalse(self.o.web or self.o.scholar or self.o.prompting)

    def test_missing_key_leads_to_settings(self):
        c, home = self.c, self.c.launcher.home
        saved = dict(c.config.llm)
        for change, word in (({"api_key": ""}, "API-ключ"), ({"model": ""}, "модель"),
                             ({"base_url": ""}, "адрес")):
            c.config.llm.update(saved | {"base_url": "https://example.invalid"} | change)
            c._checked = ("не проверять",)
            c.refresh_status()
            self.assertIn(word, home.tip_text.text())
            self.assertFalse(home.tip.isHidden())
        c.config.llm.update(saved)
        home.tip_button.click()
        page = c.launcher.customize
        self.assertIs(c.launcher.stack.currentWidget(), page)
        self.assertEqual(page.tabs.checkedId(), 0)
        c.launcher.open("home")
        c.refresh_status()
        self.assertTrue(home.tip.isHidden())
        c.launcher.hide()

    def test_every_setting_is_on_some_tab(self):
        page = self.c.launcher.customize
        seen = set()
        for number, (_, _, names) in enumerate(TABS):
            page.open_tab(number)
            shown = {name for name, card in page.sections.items() if not card.isHidden()}
            self.assertEqual(shown, set(names) & set(page.sections))
            seen |= shown
        self.assertEqual(seen, set(page.sections))
        page.open_tab(0)
        self.assertEqual(set(page.hotkeys), set(self.c.config["hotkeys"]))

    def test_dropped_files(self):
        home = self.c.launcher.home
        good, bad = DIR / "план.txt", DIR / "фото.png"
        good.write_text("Срок сдачи в мае", encoding="utf-8")
        bad.write_bytes(b"x")
        before = list(self.c.config["files"])
        home.drop.dropped.emit([good.as_posix(), bad.as_posix(), str(good)])
        self.assertEqual(len(self.c.config["files"]), len(before) + 1)
        self.assertIn("фото.png", home.refused.text())
        self.assertIn(str(len(before) + 1), home.count.text())
        home.drop.dropped.emit([str(good)])  # уже прикреплён
        self.assertEqual(len(self.c.config["files"]), len(before) + 1)
        self.c.set_files(before)
        pump(0.3)

    def test_menu_and_tips_show_current_keys(self):
        from ui.widgets import pretty
        keys = self.c.config["hotkeys"]
        for button, action in ((self.o.camera, "screenshot"), (self.o.strip, "prompter"),
                               (self.o.globe, "web"), (self.o.dot, "listen"), (self.o.cross, "toggle")):
            self.assertIn(f"({pretty(keys[action])})", button.toolTip())
        before = self.c.config["brevity"]
        self.menu_item("Подробно").trigger()
        self.assertEqual(self.c.config["brevity"], "long")
        self.assertTrue(self.menu_item("Подробно").isChecked())
        self.c.select_brevity(before)
        self.menu_item("Клики сквозь окно").trigger()
        self.assertTrue(self.o.click_through and self.o.pointer.isVisible())
        self.menu_item("Клики сквозь окно").trigger()
        self.assertFalse(self.o.click_through or self.o.pointer.isVisible())
        self.ask("?")
        self.menu_item("Новый разговор").trigger()
        self.assertEqual(self.c.turns, [])
        menu = self.o.build_menu()
        menu.popup(QPoint(40, 40))
        pump(0.1)
        self.assertTrue(winapi.is_capture_hidden(int(menu.winId())))
        menu.close()

    def test_window_keys_are_given_back(self):
        """Ctrl+стрелки и подобные заняты, только пока окно сессии на экране."""
        def free(action):
            mods, vk = parse_hotkey(self.c.config["hotkeys"][action])
            got = user32.RegisterHotKey(None, 999, mods, vk)
            if got:
                user32.UnregisterHotKey(None, 999)
            return bool(got)

        pump(0.1)
        self.assertEqual((free("move_left"), free("toggle")), (False, False))
        self.o.hide()
        pump(0.15)
        self.assertEqual((free("move_left"), free("toggle")), (True, False))
        self.o.show()
        pump(0.15)
        self.assertFalse(free("move_left"))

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
