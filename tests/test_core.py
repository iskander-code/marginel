"""Ядро без окон: настройки, резервные модели, материалы, история, клавиши."""
import base64
import ctypes
import hashlib
import json
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]

import fake_server as fake
import numpy as np
from PyQt6.QtCore import QCoreApplication

from core import history, i18n, knowledge, llm_client, updates, voice
from core import web_search as web
from core.audio_listener import PhraseDetector
from core.config import BASE_PROMPT, DEFAULTS, THINKING, Config
from core.hotkeys import HotkeyManager
from core.llm_client import ApiError, LLMClient, fetch_models, short_name

app = QCoreApplication([])
DEFAULTS["ui"]["language"] = "ru"
i18n.use("ru")


def pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode()
    parts = [
        b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]/Contents 4 0 R"
        b"/Resources<</Font<</F1 5 0 R>>>>>>",
        b"<</Length %d>>stream\n%s\nendstream" % (len(stream), stream),
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, part in enumerate(parts, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj%s\nendobj\n" % (number, part)
    start = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % start


class Files(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.dir = Path(self.box.name)
        self.addCleanup(self.box.cleanup)


class ConfigTest(Files):
    def load(self, data) -> Config:
        path = self.dir / "config.json"
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return Config(path)

    def test_strange_values_do_not_crash(self):
        for raw in ({"version": "x"}, {"version": None}, '{"request_timeout": NaN}',
                    '{"ui": {"opacity": 1e999, "geometry": [1e30, 0, 1, 1]}}',
                    {"provider": "My", "providers": {"My": {}}}, {"fallbacks": [1, {"a": 2}]},
                    {"brevity": "?", "audio": {"mode": "?", "context_phrases": 99}}):
            with self.subTest(raw=raw):
                config = self.load(raw)
                self.assertEqual(config.load_error, "")
                config.full_prompt()
                config.routes()
                self.assertEqual(config.save(), "")

    def test_broken_file_is_kept(self):
        for _ in range(2):
            self.assertIn("broken", self.load("{oops").load_error)
        self.assertEqual(len(list(self.dir.glob("config.broken*"))), 2)

    def test_locked_file_is_not_overwritten(self):
        path = self.dir / "config.json"
        path.write_text('{"providers": {"Groq": {"api_key": "SECRET"}}}')
        kernel = ctypes.WinDLL("kernel32")
        kernel.CreateFileW.restype = ctypes.c_void_p
        handle = kernel.CreateFileW(str(path), 0x80000000, 0, None, 3, 0, None)
        config = Config(path)
        kernel.CloseHandle(ctypes.c_void_p(handle))
        self.assertIn("занят", config.load_error)
        self.assertNotEqual(config.save(), "")
        self.assertIn("SECRET", path.read_text())

    def test_old_version_keeps_user_data(self):
        config = self.load({
            "providers": {"Google Gemini": {"base_url": "u", "api_key": "k", "model": "m"}},
            "system_prompt": BASE_PROMPT, "hotkeys": {"toggle": "Ctrl+Shift+Space"},
        })
        self.assertEqual(config.llm["api_key"], "k")
        self.assertEqual(config["system_prompt"], "")
        self.assertEqual(config["hotkeys"]["toggle"], "Ctrl+\\")
        config = self.load({"version": 3, "system_prompt": "Моё", "mode": 0,
                            "modes": [{"name": "Свой промпт", "prompt": "Стихами"}]})
        self.assertEqual(config["system_prompt"], "Моё\n\nСтихами")
        self.assertTrue(config["old_modes"])

    def test_routes_and_problem(self):
        config = self.load({"providers": {"Groq": {"base_url": "https://g", "api_key": "k"}},
                            "fallbacks": [{"provider": "Groq", "model": "s"},
                                          {"provider": "OpenRouter", "model": "нет ключа"}]})
        self.assertEqual([r["model"] for r in config.routes()], ["", "s"])
        config["fallbacks"] = []
        self.assertIn("ключ не добавлен", config.llm_problem())

    def test_smart_routing(self):
        config = self.load({
            "provider": "Groq", "thinking": "medium",
            "providers": {"Groq": {"base_url": "https://g", "api_key": "k", "model": "main"},
                          "My": {"base_url": "https://m", "api_key": "k2", "model": ""}},
            "routing": {"fast": {"provider": "Groq", "model": "quick"},
                        "smart": {"provider": "My", "model": "eyes"}},
            "fallbacks": [{"provider": "Groq", "model": "quick"}]})
        names = lambda task: [(r["model"], r["role"]) for r in config.routes(task)]
        self.assertEqual(names("fast"), [("main", ""), ("quick", "fallback")])  # выключен
        self.assertEqual(names("smart"), names("fast"))
        config["routing"]["enabled"] = True
        self.assertEqual(names("fast"), [("quick", "fast")])  # сама себе не резерв
        self.assertEqual(names("smart"), [("eyes", "smart"), ("quick", "fallback")])
        self.assertEqual(config.routes("smart")[0]["api_key"], "k2")
        self.assertNotEqual(config.routes("fast")[0]["efforts"], config.routes("smart")[0]["efforts"])
        config["providers"]["My"]["api_key"] = ""  # слот не готов — отвечает основная
        self.assertEqual(names("smart")[0], ("main", ""))
        broken = self.load({"routing": {"enabled": True, "fast": {"provider": "нет", "model": "x"},
                                        "smart": 5}})
        self.assertEqual(broken["routing"]["fast"], {"provider": "", "model": ""})
        broken.routes("smart")

    def test_short_model_name(self):
        for full, short in (
            ("gemini-2.5-flash-lite", "flash-lite"), ("models/gemini-3.1-pro-preview", "pro"),
            ("meta/llama-3.3-70b-versatile:free", "versatile"), ("claude-opus-4-5", "opus"),
            ("gpt-5", "gpt-5"), ("spare", "spare"), ("", ""),
        ):
            self.assertEqual(short_name(full), short)


class VoiceTest(unittest.TestCase):
    def setUp(self):
        i18n.use("ru")

    def test_commands_and_questions(self):
        for text, action in (
            ("Хорошо, сними экран.", "screenshot"), ("хорошо — выключи суфлёр", "prompter_off"),
            ("Хорошо. Next answer", "next"), ("Хорошо, экранды қара", "screenshot"),
            ("Хорошо быстрей", "faster"), ("Хорошо, скорость 180", "speed"),
            ("Хорошо, следующий вопрос: что такое BFS?", "ask"), ("Хорошо, включи поиск", "web_on"),
            ("Хорошо, сотри всё", "wipe"), ("Хорошо, сотри все это", "ask"),
        ):
            self.assertEqual(voice.parse(text, "").action, action, text)
        self.assertEqual(voice.parse("Хорошо — что такое BFS?", "").text, "Что такое BFS?")
        self.assertEqual(voice.parse("дальше", "", called=True).action, "scroll_down")

    def test_ordinary_talk_is_ignored(self):
        for text in (
            "Хорошо", "Хорошо.", "хорошо…", "Это хорошо, сними экран", "Ну хорошо, сними экран",
            "Сними экран, хорошо", "Хороший вопрос", "Хорошо, спасибо", "Хорошо, я понял",
            "Хорошо, погугли", "Сними экран", "", "...",
        ):
            self.assertIsNone(voice.parse(text, ""), text)

    def test_search_request(self):
        for text, query in (
            ("Хорошо, погугли курс тенге.", "курс тенге"), ("Хорошо, найди в сети C++ 26", "C++ 26"),
            ("Хорошо, search for Python", "Python"), ("Хорошо, ауа райын ізде", "ауа райын"),
            ("Хорошо, ізде: Абай Құнанбаев", "Абай Құнанбаев"),
        ):
            heard = voice.parse(text, "")
            self.assertEqual((heard.action, heard.text), ("search", query))

    def test_call_word(self):
        self.addCleanup(i18n.use, "ru")
        for language, text in (("en", "Alright, faster"), ("en", "All right, faster"), ("kk", "Жарайды, faster")):
            i18n.use(language)
            self.assertEqual(voice.parse(text, "").action, "faster", text)
            self.assertIsNone(voice.parse("Хорошо, faster", ""))
        i18n.use("ru")
        self.assertEqual(voice.parse("Компьютера, пауза", "Компьютер").action, "stop")
        self.assertEqual(voice.parse("Мой друг, пауза", "мой друг").action, "stop")
        self.assertIsNone(voice.parse("Хорошо, пауза", "Джарвис"))

    def test_every_phrase_leads_to_its_own_command(self):
        seen = {}
        for action, languages in voice.COMMANDS.items():
            self.assertEqual(set(languages), {"ru", "kk", "en"}, action)
            for phrase in (p for phrases in languages.values() for p in phrases):
                self.assertEqual(seen.setdefault(phrase, action), action, phrase)
                self.assertEqual(voice.parse(f"Хорошо, {phrase}", "").action, action, phrase)


class PhrasesTest(unittest.TestCase):
    def test_split(self):
        from ui.prompter import breakable, phrases

        text = "Индекс ускоряет поиск, но замедляет запись в таблицу. Да.\n1. Первый пункт списка из слов"
        found = phrases(text)
        self.assertEqual(" ".join(part for _, part in found).split(), text.split())
        words = text.split()
        for start, part in found:
            self.assertEqual(words[start:start + len(part.split())], part.split())
            self.assertLessEqual(len(part.split()), 4)
        self.assertEqual(found[0][1], "Индекс ускоряет поиск,")
        self.assertFalse(any(part.endswith(" в") for _, part in found))
        self.assertIn("1. Первый", found[-2][1])
        self.assertGreater(len(found[-1][1].split()), 1)
        self.assertEqual(phrases(""), [])
        self.assertEqual(breakable("обычный текст"), "обычный текст")
        self.assertEqual(breakable("a" * 60).split("\u200b"), ["a" * 24, "a" * 24, "a" * 12])


PAGE = """<html><head><title> Заметка </title><script>var bad=1</script></head><body>
<nav>Меню сайта</nav><ul><li><a href=/1>Раздел один</a><li><a href=/2>Раздел два</a>
<li><a href=/3>Раздел три</a><li><a href=/4>Раздел четыре</a></ul>
<h1>Индексы</h1><p>Индекс ускоряет <b>поиск</b>.</p><p>""" + "Длинный текст. " * 30 + """</p>
<footer>Подвал</footer></body></html>"""


class WebTest(unittest.TestCase):
    def setUp(self):
        for name in ("_check_address", "TAVILY_URL", "DEADLINE", "search", "read_page"):
            self.addCleanup(setattr, web, name, getattr(web, name))
        self.site = fake.URL.removesuffix("/v1")

    def test_links(self):
        text = "Сравни https://ru.wikipedia.org/wiki/Python_(язык), и (https://a.com/x?y=1)."
        self.assertEqual(
            web.find_links(text), ["https://ru.wikipedia.org/wiki/Python_(язык)", "https://a.com/x?y=1"]
        )
        self.assertEqual(web.find_links("xmlns=http://www.w3.org/2000/svg " + "код " * 400), [])
        self.assertEqual(web.find_links("без ссылок, ftp://a.com"), [])

    def test_page_text(self):
        title, text = web.extract(PAGE.encode())
        self.assertEqual(title, "Заметка")
        self.assertIn("Индекс ускоряет поиск.", text)
        for noise in ("bad", "Меню", "Раздел", "Подвал"):
            self.assertNotIn(noise, text)

    def test_reading(self):
        with self.assertRaisesRegex(web.WebError, "внутри вашей сети"):
            web.read_page(f"{self.site}/page")
        with self.assertRaisesRegex(web.WebError, "внутри вашей сети"):
            web.read_page("http://[::1]/")
        real = web._check_address
        web._check_address = lambda url: None
        self.assertEqual(web.read_page(f"{self.site}/page").title, "Заметка")
        self.assertEqual(web.read_page(f"{self.site}/moved").url, f"{self.site}/moved")
        long = web.read_page(f"{self.site}/long").text
        self.assertLess(len(long), web.PAGE_CHARS + 10)
        for path, error in (("picture", "не текстовая"), ("missing", "404"), ("loop", "переадресаций")):
            with self.assertRaisesRegex(web.WebError, error):
                web.read_page(f"{self.site}/{path}")
        # Чужой сайт не должен увести программу на адрес внутри сети.
        web._check_address = lambda url: None if url.endswith("/moved") else real(url)
        with self.assertRaisesRegex(web.WebError, "внутри вашей сети"):
            web.read_page(f"{self.site}/moved")

    def test_tavily(self):
        web.TAVILY_URL = f"{self.site}/tavily"
        found = web.search("что  нового", 3, "tavily", "good")
        self.assertEqual([s.site for s in found], ["a.com", "b.org", "c.net"])
        for key, error in (("", "не указан"), ("bad", "не принят"), ("limit", "лимит"), ("ключ", "не принят")):
            with self.assertRaisesRegex(web.WebError, error):
                web.search("что", 3, "tavily", key)

    def test_used_sources(self):
        sources = [web.Source(f"T{n}", f"https://s{n}.com", "") for n in range(1, 6)]
        numbers = lambda answer: [n for n, _ in web.used(answer, sources)]
        self.assertEqual(numbers("Да [4], а ещё [2, 9] и [4]."), [2, 4])
        self.assertEqual(numbers("Без ссылок, `a[5]`"), [1, 2, 3])
        self.assertEqual(web.used("Да [1]", []), [])
        self.assertEqual(web.without_numbers("Да [4], точно [1, 2]."), "Да, точно.")

    def look_up(self, query, links):
        got = []
        lookup = web.WebLookup(query, links, DEFAULTS["web"])
        lookup.done.connect(lambda *result: got.append(result))
        lookup.start()
        end = time.monotonic() + 5
        while not got and time.monotonic() < end:
            app.processEvents()
            time.sleep(0.01)
        self.assertTrue(lookup.wait(3000))
        return got[0]

    def test_lookup_never_fails_or_hangs(self):
        def broken(*_args):
            raise web.WebError("нет соединения")

        def crash(*_args):
            raise ZeroDivisionError

        page = web.Source("Страница", "https://a.com", "текст")
        web.search, web.read_page = broken, lambda link: page
        sources, failed, problem = self.look_up("что", ["https://a.com"])
        self.assertEqual((sources, failed), ([page], []))
        self.assertIn("без поиска: нет соединения", problem)
        web.read_page = crash
        self.assertEqual(self.look_up("", ["https://a.com"])[:2], ([], ["https://a.com"]))
        web.DEADLINE, web.search = 0.3, lambda *_args: time.sleep(3)
        started = time.monotonic()
        self.assertIn("вовремя", self.look_up("что", [])[2])
        self.assertLess(time.monotonic() - started, 1.5)

class LLMTest(unittest.TestCase):
    def setUp(self):
        LLMClient._paused.clear()
        LLMClient._efforts.clear()

    def ask(self, *models, first=1.0, timeout=3.0, key="good", efforts=("",)):
        client, log = LLMClient(), []
        client.chunk.connect(lambda _r, t: log.append(("text", t)))
        client.rerouted.connect(lambda _r, m, why: log.append(("reroute", m, why)))
        client.finished.connect(lambda _r: log.append(("done",)))
        client.failed.connect(lambda _r, t: log.append(("fail", t)))
        routes = [{"base_url": fake.URL, "api_key": key, "model": m, "efforts": efforts} for m in models]
        client.ask(routes, [{"role": "user", "content": "?"}], timeout, first)
        end = time.monotonic() + 8
        while time.monotonic() < end and not (log and log[-1][0] in ("done", "fail")):
            app.processEvents()
            time.sleep(0.005)
        return log

    def test_plain_answer(self):
        self.assertEqual(self.ask("a-model")[-1], ("done",))
        self.assertEqual(self.ask("plain")[0], ("text", "целиком"))

    def test_thinking_level_is_found_and_remembered(self):
        fast = THINKING["fast"][1]
        for model, tried in (("a-model", ["minimal"]), ("no-minimal", ["minimal", "low"]),
                             ("no-effort", ["minimal", "low", None])):
            with self.subTest(model=model):
                fake.seen.clear()
                self.assertEqual(self.ask(model, efforts=fast)[-1], ("done",))
                self.assertEqual([b.get("reasoning_effort") for b in fake.chats()], tried)
                fake.seen.clear()
                self.ask(model, efforts=fast)
                self.assertEqual([b.get("reasoning_effort") for b in fake.chats()], tried[-1:])
        fake.seen.clear()
        self.assertIn("Ключ не принят", self.ask("badkey", efforts=fast)[-1][1])
        self.assertEqual(len(fake.chats()), 1)
        self.assertIn("too long", self.ask("bad", efforts=fast)[-1][1])

    def test_errors_are_readable(self):
        for model, words in (("429", "8 с"), ("html", "502"), ("empty", "пустой"),
                             ("miderr", "boom"), ("", "Не выбрана модель")):
            with self.subTest(model=model):
                self.assertIn(words, self.ask(model)[-1][1])

    def test_fallback_on_each_failure(self):
        for model in ("429", "html", "empty", "silent", "stall", "miderr"):
            with self.subTest(model=model):
                LLMClient._paused.clear()
                log = self.ask(model, "a-model")
                self.assertEqual(log[-1], ("done",))
                self.assertIn("reroute", [row[0] for row in log])

    def test_limited_model_rests(self):
        self.ask("429", "a-model")
        fake.seen.clear()
        self.assertEqual(self.ask("429", "a-model")[-1], ("done",))
        self.assertEqual([b["model"] for b in fake.chats()], ["a-model"])

    def test_all_failed(self):
        text = self.ask("429", "html")[-1][1]
        self.assertIn("429", text)
        self.assertIn("502", text)

    def test_bad_address_and_key(self):
        for url in ("http://[bad", "ftp://x", "", "http://a:xx"):
            with self.subTest(url=url), self.assertRaises(ApiError):
                fetch_models(url, "k")
        with self.assertRaisesRegex(ApiError, "401"):
            fetch_models(fake.URL, "bad")


class PhraseTest(unittest.TestCase):
    """Фраза должна закрываться и в шумной комнате."""

    def play(self, detector, *parts):
        """Кусками по 50 мс: (громкость, секунды). Возвращает время каждой готовой фразы."""
        moment, ready, noise = 0.0, [], np.random.default_rng(1)
        for level, seconds in parts:
            for _ in range(round(seconds / 0.05)):
                # У речи между слогами провалы, у шума громкость ровная.
                pcm = (noise.normal(0, level, 800) * 32767).astype(np.int16).tobytes()
                moment += 0.05
                if detector.feed(pcm, 0.05):
                    ready.append(round(moment, 2))
        return ready

    def test_noise_does_not_hold_the_phrase(self):
        talk = [(0.12, 0.2), (0.02, 0.1)] * 5  # 1,5 с речи поверх гула 0,02
        parts = [(0.02, 2), *talk, (0.02, 6)]
        plain = self.play(PhraseDetector(0.008, 0.5, 18), *parts)
        self.assertEqual(plain, [])  # постоянный порог: гул принят за речь
        ready = self.play(PhraseDetector(0.008, 0.5, 18, adaptive=True), *parts)
        self.assertEqual(len(ready), 1)
        self.assertLess(ready[0], 4.1)  # речь кончилась на 3,4–3,5 с

    def test_long_speech_is_marked_as_continued(self):
        detector, tails = PhraseDetector(0.008, 0.5, 2, adaptive=False), []
        for level, seconds in ((0.1, 2), (0.1, 1), (0.001, 1), (0.1, 1), (0.001, 1)):
            tails += [detector.tail for _ in self.play(detector, (level, seconds))]
        # Вторая фраза продолжает первую, третья началась после тишины.
        self.assertEqual(tails, [False, True, False])

    def test_quiet_room_and_finish(self):
        detector = PhraseDetector(0.008, 0.5, 18, adaptive=True)
        self.assertEqual(len(self.play(detector, (0.001, 1), (0.1, 1), (0.001, 1))), 1)
        self.assertIsNone(detector.finish())  # нечего закрывать
        self.assertEqual(self.play(detector, (0.1, 0.6)), [])
        self.assertTrue(detector.speaking)
        self.assertTrue(detector.finish())
        self.assertFalse(detector.speaking)


class SpeechTest(unittest.TestCase):
    def test_gemini_and_whisper_requests(self):
        def ask(model, language=""):
            fake.seen.clear()
            text = llm_client.transcribe(fake.URL, "good", model, b"RIFFdata", language)
            return text, fake.seen[-1]

        self.assertEqual(ask("whisper-x")[0], "Какая столица Франции?")
        saved, llm_client.GEMINI_HOST = llm_client.GEMINI_HOST, "127.0.0.1"
        self.addCleanup(setattr, llm_client, "GEMINI_HOST", saved)
        text, (_, body) = ask("gemini-transcribe-1", "ru")
        self.assertEqual((text, body["key"]), ("Привет, мир", "good"))
        self.assertEqual(body["path"], "/v1beta/models/gemini-transcribe-1:generateContent")
        self.assertEqual(body["generationConfig"]["audioTranscriptionConfig"]["languageCodes"], ["ru"])
        sound = body["contents"][0]["parts"][0]["inlineData"]
        self.assertEqual(base64.b64decode(sound["data"]), b"RIFFdata")
        self.assertIn("Расшифруй", str(ask("gemini-x")[1]))
        self.assertEqual(ask("quiet")[0], "")
        with self.assertRaisesRegex(ApiError, "429"):
            ask("limit")


class KnowledgeTest(Files):
    def test_formats_and_errors(self):
        (self.dir / "a.txt").write_bytes("Привет из cp1251".encode("cp1251"))
        (self.dir / "b.pdf").write_bytes(pdf("Refund window is 14 days"))
        (self.dir / "c.pdf").write_bytes(b"not a pdf")
        (self.dir / "d.md").write_text("", encoding="utf-8")
        docs = [knowledge.load(str(self.dir / n)) for n in ("a.txt", "b.pdf", "c.pdf", "d.md", "x.md")]
        self.assertIn("Привет", docs[0].text)
        self.assertIn("14 days", docs[1].text)
        self.assertTrue(all(d.error for d in docs[2:]))
        self.assertIn("14 days", knowledge.KnowledgeBase(docs).context("что угодно"))

    def test_docx(self):
        w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        def p(text):
            return f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"
        cells = "".join(f"<w:tc>{p(t)}</w:tc>" for t in ("Срок", "14 дней"))
        body = p("Условия") + f"<w:tbl><w:tr>{cells}</w:tr></w:tbl>" + p("Конец")
        with zipfile.ZipFile(self.dir / "a.docx", "w") as archive:
            archive.writestr("word/document.xml", f"<w:document {w}><w:body>{body}</w:body></w:document>")
        (self.dir / "b.docx").write_bytes(b"not a zip")
        good, bad = (knowledge.load(str(self.dir / n)) for n in ("a.docx", "b.docx"))
        self.assertEqual(good.text, "Условия\n\nСрок | 14 дней\n\nКонец")
        self.assertIn("повреждён", bad.error)

    def test_scan(self):
        document = knowledge.load(str(Path(__file__).parent / "scan.pdf"))
        self.assertEqual((document.error, document.note), ("", "скан"))
        self.assertIn("Срок возврата товара составляет 14 дней", document.text)
        self.assertIn("refund window is 30 days", document.text)

    def test_search_in_big_file(self):
        filler = "\n\n".join(f"Абзац {i} о погоде и природе. " * 12 for i in range(200))
        (self.dir / "big.md").write_text(
            filler + "\n\nИндексы в PostgreSQL ускоряют выборку.\n\n" + filler, encoding="utf-8")
        base = knowledge.KnowledgeBase.from_paths([str(self.dir / "big.md")])
        text = base.context("как работает индекс postgresql?")
        self.assertIn("ускоряют выборку", text)
        self.assertLess(len(text), 9000)


class HistoryTest(Files):
    def test_save_search_export(self):
        store = history.HistoryStore(self.dir / "h")
        session = store.new_session("m")
        store.hear(session, "Собеседник", "Расскажите о себе")
        self.assertEqual(store.add(session, "Вопрос", "Что такое GIL?", "Замок", "m"), "")
        session["summary"] = "Обсудили GIL"
        store.save(session)
        (self.dir / "h" / "bad.json").write_text("{")
        loaded = store.load_all()
        self.assertEqual(len(loaded), 1)
        for word in ("gil", "замок", "обсудили", "расскажите"):
            self.assertIn(word, history.search_text(loaded[0]))
        text = history.export(session, self.dir / "нет" / "папки").read_text(encoding="utf-8")
        self.assertIn("## Итог", text)
        self.assertIn("**Собеседник:** Расскажите", text)


class LanguageTest(Files):
    def tearDown(self):
        i18n.use("ru")

    def test_every_text_is_translated(self):
        from check_translations import problems

        self.assertEqual(problems(), [])

    def test_forms_and_config(self):
        for code, texts in (("ru", ["1 файл", "3 файла", "21 файл"]),
                            ("en", ["1 file", "3 files", "21 files"]),
                            ("kk", ["1 файл", "3 файл", "21 файл"])):
            (self.dir / "config.json").write_text(json.dumps({"ui": {"language": code}}))
            config = Config(self.dir / "config.json")
            self.assertEqual([i18n.plural(n, "файл", "файла", "файлов") for n in (1, 3, 21)], texts)
            self.assertIn(i18n.UI_LANGUAGES[code], config.full_prompt())
        self.assertIn("Кілт қабылданбады", self.error_in_kazakh())

    @staticmethod
    def error_in_kazakh() -> str:
        i18n.use("kk")
        try:
            fetch_models(fake.URL, "bad")
        except ApiError as exc:
            return str(exc)
        return ""


class UpdateTest(Files):
    """Настоящий HTTP: описание релиза и файл отдаёт локальный сервер."""

    def setUp(self):
        super().setUp()
        self.body, self.tag = b"new installer", "v99.0.1"
        self.digest = "sha256:" + hashlib.sha256(self.body).hexdigest()
        test = self

        class Release(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_GET(self):
                test.hits.append(self.path)
                name = f"Marginel-Setup-{test.tag[1:]}.exe"
                data = test.body if self.path == "/assets/7" else json.dumps({
                    "tag_name": test.tag,
                    "assets": [{"name": name, "digest": test.digest, "id": test.asset}],
                }).encode()
                self.send_response(200)
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.hits: list[str] = []
        self.asset = 7
        server = ThreadingHTTPServer(("127.0.0.1", 0), Release)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        root = f"http://127.0.0.1:{server.server_port}"
        for name, value in (("RELEASES", root), ("FOLDER", self.dir / "updates")):
            patch = mock.patch.object(updates, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_download_once_then_install_once(self):
        started = []
        self.assertEqual(updates.fetch(started.append), "99.0.1")
        info = updates.pending()
        self.assertEqual((started, info["tried"]), (["99.0.1"], False))
        updates.fetch(started.append)
        self.assertEqual(sum(h.startswith("/assets/") for h in self.hits), 1)
        with mock.patch.object(updates.subprocess, "Popen") as run:
            self.assertTrue(updates.install(info))
        self.assertIn("/RELAUNCH=1", run.call_args[0][0])
        self.assertTrue(updates.pending()["tried"])

    def test_wrong_file_is_never_ready(self):
        self.digest = "sha256:" + "0" * 64
        with self.assertRaises(ValueError):
            updates.fetch(lambda _v: None)
        self.assertEqual(list((self.dir / "updates").iterdir()), [])
        self.digest = ""
        with self.assertRaises(ValueError):
            updates.fetch(lambda _v: None)
        self.digest, self.asset = "sha256:" + "0" * 64, "7/../../other"
        with self.assertRaises(ValueError):
            updates.fetch(lambda _v: None)

    def test_file_changed_after_download(self):
        updates.fetch(lambda _v: None)
        (self.dir / "updates" / updates.pending()["file"]).write_bytes(b"other")
        self.assertEqual(updates.pending(), {})
        updates.clean()
        self.assertEqual(list((self.dir / "updates").iterdir()), [])

    def test_same_or_older_version_is_ignored(self):
        for self.tag in (f"v{updates.APP_VERSION}", "v0.9.9", "nightly"):
            self.assertEqual(updates.fetch(lambda _v: None), "")
        self.assertFalse((self.dir / "updates").exists())


class HotkeyTest(unittest.TestCase):
    def test_stop_is_immediate(self):
        worst = 0.0
        for _ in range(100):
            manager = HotkeyManager({"a": "неверно"})
            manager.start()
            start = time.monotonic()
            manager.stop()
            worst = max(worst, time.monotonic() - start)
        self.assertLess(worst, 0.5)


if __name__ == "__main__":
    unittest.main()
