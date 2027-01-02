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

from core import follow, history, i18n, knowledge, llm_client, pdf_aes, rag, scan, updates, voice
from core import scholar_search as scholar
from core import web_search as web
from core.audio_listener import PhraseDetector
from core.config import BASE_PROMPT, DEFAULTS, THINKING, Config
from core.hotkeys import HotkeyManager
from core.llm_client import ApiError, LLMClient, fetch_models, short_name
from core.lookup import Lookup, Needs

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


def russian_ocr() -> bool:
    """Язык распознавания ставится вместе с Windows: на сервере GitHub русского нет."""
    from winrt.windows.globalization import Language
    from winrt.windows.media.ocr import OcrEngine

    return OcrEngine.is_language_supported(Language("ru"))


needs_ocr = unittest.skipUnless(russian_ocr(), "в Windows нет русского распознавания текста")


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

    def test_wrong_types_are_repaired(self):
        config = self.load({
            "version": 4, "providers": {"Мой": 5}, "hotkeys": {"web": 7, "лишнее": 5},
            "web": {"results": 4.5}, "scholar": {"results": 3.2, "provider": "google", "old_key": "k"}, "request_timeout": 30.7,
            "audio": {"context_phrases": 3.6, "silence_seconds": 1.5},
        })
        self.assertNotIn("Мой", config["providers"])
        self.assertEqual(config["hotkeys"], DEFAULTS["hotkeys"])
        counts = (config["web"]["results"], config["scholar"]["results"], config["audio"]["context_phrases"])
        self.assertEqual([type(n) for n in counts], [int] * 3)
        self.assertEqual(config["audio"]["silence_seconds"], 1.5)
        self.assertEqual(config["scholar"], DEFAULTS["scholar"] | {"results": 3})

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
        config = self.load({"version": 4, "hotkeys": {
            "screenshot": "Ctrl+Shift+S", "wipe": "Ctrl+Alt+Q", "move_left": "Ctrl+Alt+Shift+Left",
            "click_through": "Ctrl+Shift+C", "listen": "Ctrl+M"}})
        keys = config["hotkeys"]  # прежние стандартные меняются, свои и занятые остаются
        self.assertEqual([keys[k] for k in ("screenshot", "wipe", "move_left", "click_through", "listen")],
                         ["Ctrl+Enter", "Ctrl+Alt+Q", "Ctrl+Left", "Ctrl+Shift+C", "Ctrl+M"])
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

    def look_up(self, query, links, **more):
        got = []
        lookup = Lookup(Needs(query=query, links=links, web=DEFAULTS["web"], **more))
        lookup.done.connect(got.append)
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
        found = self.look_up("что", ["https://a.com"])
        self.assertEqual((found.sources, found.failed), ([page], []))
        self.assertIn("без поиска: нет соединения", found.problem)
        web.read_page = crash
        found = self.look_up("", ["https://a.com"])
        self.assertEqual((found.sources, found.failed), ([], ["https://a.com"]))
        web.DEADLINE, web.search = 0.3, lambda *_args: time.sleep(3)
        started = time.monotonic()
        self.assertIn("вовремя", self.look_up("что", []).problem)
        self.assertLess(time.monotonic() - started, 1.5)

class ScholarTest(unittest.TestCase):
    def setUp(self):
        site = fake.URL.removesuffix("/v1") + "/papers"
        for name in ("openalex", "semantic"):
            self.patch(f"{name.upper()}_URL", f"{site}/{name}")
        fake.seen.clear()

    def patch(self, name, value):
        patcher = mock.patch.object(scholar, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_two_catalogues_are_merged(self):
        found = scholar.search("Какие есть исследования sleep memory?", 4)
        self.assertEqual([p.title for p in found], ["Sleep and memory", "Second work", "Third work"])
        first = found[0]
        self.assertEqual((first.citations, first.pdf, first.abstract),
                         (15, "https://x.org/s.pdf", "Sleep helps memory"))
        self.assertEqual([p.label for p in found],
                         ["Smith et al., 2024", "Second work, n.d.", "Smith & Иванов, 2021"])
        self.assertEqual(found[2].pdf, "")  # из каталога берём только веб-адреса
        self.assertEqual(fake.seen[0][1].get("search") or fake.seen[0][1]["query"], "sleep memory")
        self.assertEqual(first.google, "https://scholar.google.com/scholar?q=Sleep+and+memory")
        self.assertEqual(len(scholar.search("one", 3)), 2)  # второй каталог отказал

    def test_years(self):
        scholar.search("sleep", 3, recent=True)
        asked = dict(fake.seen)
        self.assertRegex(asked["openalex"]["filter"], r"^from_publication_date:20\d\d-01-01$")
        self.assertRegex(asked["semantic"]["year"], r"^20\d\d-$")

    def test_soft_errors(self):
        for query, error in (("limit", "лимит"), ("html", "ошибкой"), ("odd", "непонятный")):
            with self.assertRaisesRegex(scholar.ScholarError, error):
                scholar.search(query)
        self.assertEqual(scholar.search("nothing"), [])
        self.assertIn("не называй", scholar.context([]))
        self.patch("TIMEOUT", 0.3)
        started = time.monotonic()
        with self.assertRaisesRegex(scholar.ScholarError, "вовремя"):
            scholar.search("slow")
        self.assertLess(time.monotonic() - started, 1.2)

    def test_abstract_keeps_comparisons(self):
        text = scholar._clean("<i>In vivo</i> p < 0.05 and r > 0.3 <jats:p>end</jats:p>")
        self.assertEqual(text, "In vivo p < 0.05 and r > 0.3 end")

    def test_citations(self):
        paper = scholar.Paper(
            "Sleep & memory", ("John A. Smith", "Lee, Ann", "Jan van Dijk", "Иванов И. И."), 2024,
            "Nature", doi="10.1/x_y",
        )
        self.assertEqual(
            scholar.apa(paper),
            "Smith, J. A., Lee, A., van Dijk, J., & Иванов, И. И. (2024). Sleep & memory. Nature. "
            "https://doi.org/10.1/x_y",
        )
        bib = scholar.bibtex(paper)
        self.assertTrue(bib.startswith("@article{smith2024sleep,\n"))
        self.assertIn("title = {{Sleep \\& memory}}", bib)
        self.assertIn("doi = {10.1/x_y}", bib)
        same = scholar.labelled([paper, paper, scholar.Paper("T", ("Ann Lee",), 2020)])
        self.assertEqual([p.label for p in same], ["Smith et al., 2024a", "Smith et al., 2024b", "Lee, 2020"])
        answer = "Сон полезен [Smith et al., 2024b; Lee, 2020]. Код `a[10]` остаётся."
        self.assertEqual(scholar.used(answer, same), same[1:])
        self.assertEqual(scholar.without_labels(answer, same), "Сон полезен. Код `a[10]` остаётся.")
        self.assertEqual(len(scholar.used("ни на что", same * 2)), 3)


class FollowTest(unittest.TestCase):
    TEXT = (
        "Индекс ускоряет поиск, но замедляет запись в таблицу. Масштабируемость базы зависит от "
        "выбора ключа. Для частых чтений подходит B-дерево, а для точных совпадений лучше хеш. "
        "После большого удаления строк индекс стоит перестроить."
    ).split()

    def after(self, spoken, place, lost=False):
        word = follow.match(self.TEXT, spoken, place, lost)
        return None if word is None else self.TEXT[word - 1]

    def test_reading_is_recognised(self):
        self.assertEqual(self.after("индекс ускоряет поиск", 0), "поиск,")
        self.assertEqual(self.after("ну масштабируемости базы как бы зависит", 8), "зависит")
        self.assertEqual(self.after("после большого удаления строк", 12), "строк")  # пропустили абзац
        self.assertEqual(self.after("индекс ускоряет поиск", 12), "поиск,")  # вернулись и перечитали

    def test_other_talk_is_ignored(self):
        for spoken in ("привет как дела сегодня", "слушай а ты завтра придёшь на работу", "и", "", "для"):
            self.assertIsNone(self.after(spoken, 10), spoken)
        self.assertIsNone(follow.match([], "индекс", 0))
        # Прошлая фраза из текста не делает посторонние слова чтением, но помогает коротким.
        for spoken, word in (("мама мыла раму вчера", None), ("но замедляет", 5), ("запись", 6)):
            self.assertEqual(follow.match(self.TEXT, spoken, 3, False, "индекс ускоряет поиск"), word)

    def test_works_in_its_own_thread(self):
        thread, got = follow.SpeechFollower(), []
        thread.found.connect(lambda *found: got.append(found))
        thread.missed.connect(lambda: got.append(None))
        thread.start()
        text = " ".join(self.TEXT)
        thread.feed(text, "индекс ускоряет поиск", 0, 5.0, False)
        thread.feed(text, "совсем другие слова", 3, 6.0, False)
        end = time.monotonic() + 3
        while len(got) < 2 and time.monotonic() < end:
            app.processEvents()
            time.sleep(0.01)
        thread.stop()
        self.assertTrue(thread.wait(2000))
        self.assertEqual(got, [(3, 5.0), None])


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

    def test_key_with_a_gap(self):
        for key in ("good\nkey", "good key"):
            with self.assertRaisesRegex(ApiError, "недопустимые символы"):
                fetch_models(fake.URL, key)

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

    def test_damaged_files_are_explained(self):
        whole = (Path(__file__).parent / "scan.pdf").read_bytes()
        files = {
            "empty.pdf": b"", "junk.pdf": b"junk" * 50, "cut.pdf": whole[:len(whole) // 2],
            "head.pdf": b"%PDF-1.4\n", "odd.txt": b"\xff\xfea", "empty.docx": b"", "empty.txt": b"",
        }
        for name, data in files.items():
            (self.dir / name).write_bytes(data)
        (self.dir / "folder.txt").mkdir()
        for name in (*files, "folder.txt", "missing.pdf"):
            with self.subTest(name):
                error = knowledge.load(str(self.dir / name)).error
                self.assertRegex(error, "[а-я]")
                self.assertNotRegex(error, "[A-Za-z]{3}")

    @needs_ocr
    def test_pdf_with_unsupported_cipher_goes_to_windows(self):
        from pypdf import PdfReader, PdfWriter
        from pypdf.errors import DependencyError

        source = Path(__file__).parent / "scan.pdf"
        for name, password in (("free.pdf", ""), ("locked.pdf", "secret")):
            writer = PdfWriter(clone_from=source)
            writer.encrypt(password, "owner", algorithm="RC4-128")
            writer.write(self.dir / name)
        with mock.patch.object(PdfReader, "decrypt", side_effect=DependencyError("AES")):
            free, locked = (knowledge.load(str(self.dir / n)) for n in ("free.pdf", "locked.pdf"))
        self.assertIn("Срок возврата товара", free.text)
        self.assertEqual((free.error, free.note), ("", "скан"))
        self.assertEqual(locked.error, "PDF защищён паролем")

    def test_protected_pdf(self):
        from pypdf import PdfWriter

        key, block = bytes(range(32)), bytes.fromhex("00112233445566778899aabbccddeeff")
        self.assertEqual(pdf_aes.ecb_encrypt(key, block).hex(), "8ea2b7ca516745bfeafc49904b496089")  # FIPS 197
        self.assertEqual(pdf_aes.ecb_decrypt(key, pdf_aes.ecb_encrypt(key, block)), block)
        (self.dir / "text.pdf").write_bytes(pdf("Refund in 14 days, as agreed by both sides"))
        pdf_aes.install()
        for cipher in ("AES-128", "AES-256"):
            for password in ("", "secret"):
                with self.subTest(cipher=cipher, password=password):
                    writer = PdfWriter(clone_from=self.dir / "text.pdf")
                    writer.encrypt(password, "owner", algorithm=cipher)
                    writer.write(self.dir / "closed.pdf")
                    found = knowledge.load(str(self.dir / "closed.pdf"))
                    self.assertEqual(found.error, "PDF защищён паролем" if password else "")
                    self.assertEqual("Refund in 14 days" in found.text, not password)

    @needs_ocr
    def test_scan_that_forbids_copying(self):
        from pypdf import PdfWriter

        pdf_aes.install()
        writer = PdfWriter(clone_from=Path(__file__).parent / "scan.pdf")
        writer.encrypt("", "owner", algorithm="AES-256")
        writer.write(self.dir / "scan.pdf")
        found = knowledge.load(str(self.dir / "scan.pdf"))
        self.assertEqual((found.error, found.note), ("", "скан"))
        self.assertIn("Срок возврата товара", found.text)

    def test_scan_stops_with_the_program(self):
        source, errors = Path(__file__).parent / "scan.pdf", []
        self.addCleanup(scan._closed.clear)

        def work():
            try:
                scan.read_pages(source, [0] * 60)
            except ValueError as exc:
                errors.append(str(exc))

        thread = threading.Thread(target=work)
        thread.start()
        end = time.monotonic() + 5
        while not scan._running and time.monotonic() < end:
            time.sleep(0.01)
        self.assertTrue(scan._running)
        scan.stop()
        thread.join(3)
        self.assertFalse(thread.is_alive() or scan._running)
        self.assertEqual(len(errors), 1)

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

    @needs_ocr
    def test_scan(self):
        document = knowledge.load(str(Path(__file__).parent / "scan.pdf"))
        self.assertEqual((document.error, document.note), ("", "скан"))
        self.assertIn("Срок возврата товара составляет 14 дней", document.text)
        self.assertIn("refund window is 30 days", document.text)

    def test_search_in_big_file(self):
        filler = "\n\n".join(f"Абзац {i} о погоде и природе. " * 12 for i in range(200))
        (self.dir / "big.md").write_text(
            filler + "\n\nИндексы в PostgreSQL ускоряют выборку.\n\n" + filler, encoding="utf-8")
        base = knowledge.KnowledgeBase([knowledge.load(str(self.dir / "big.md"))])
        text = base.context("как работает индекс postgresql?")
        self.assertIn("ускоряют выборку", text)
        self.assertLess(len(text), 9000)

    # --- поиск по смыслу

    ROUTE = {"base_url": fake.URL, "api_key": "good", "model": "embed-x"}

    def index(self, documents, **route):
        patcher = mock.patch.object(rag, "CACHE_DIR", self.dir / "rag_cache")
        patcher.start()
        self.addCleanup(patcher.stop)
        got = []
        indexer = rag.Indexer(documents, self.ROUTE | route)
        indexer.done.connect(lambda *result: got.append(result))
        indexer.start()
        end = time.monotonic() + 8
        while not got and time.monotonic() < end:
            app.processEvents()
            time.sleep(0.01)
        indexer.wait(2000)
        return got[0]

    def big(self, name="big.md", extra=""):
        filler = "\n\n".join(f"Абзац {i} о погоде и природе. " * 12 for i in range(60))
        path = self.dir / name
        path.write_text(
            f"{filler}\n\nСотруднику положены каникулы 28 дней.\n\n{filler}{extra}", encoding="utf-8")
        return str(path)

    def test_search_by_meaning(self):
        path = self.big()
        base = knowledge.KnowledgeBase([knowledge.load(path)])
        question = "Сколько длится отпуск?"
        self.assertNotIn("28 дней", base.context(question))  # таких слов в файле нет
        self.assertFalse(base.semantic)
        route, count, error = self.index(base.documents, model="")
        self.assertEqual((route["model"], count, error), ("embed-x", len(base.documents[0].chunks), ""))
        self.assertTrue(base.semantic)
        vector = rag.embed(route, [question])[0]
        self.assertIn("28 дней", base.context(question, vector))
        self.assertLess(len(base.context(question, vector)), 10_000)
        # Ничего не поменялось — ничего не считаем заново.
        fake.seen.clear()
        again = [knowledge.load(path)]
        self.assertEqual(self.index(again)[1:], (count, ""))
        self.assertEqual(len(fake.embeds()), 0)
        self.assertTrue(np.array_equal(again[0].vectors, base.documents[0].vectors))
        self.assertIs(knowledge.refresh(path, again[0]), again[0])
        self.big(extra="\n\nНовый абзац.")
        fresh = knowledge.refresh(path, again[0])
        self.assertIsNot(fresh, again[0])
        self.index([fresh])
        self.assertGreater(len(fake.embeds()), 0)

    def test_meaning_falls_back_to_words(self):
        documents = [knowledge.load(self.big())]
        _, count, error = self.index(documents, model="embed-broken")
        self.assertEqual((count, documents[0].vectors), (0, None))
        self.assertTrue(error)
        self.assertEqual(self.index(documents, model="embed-limit")[2], "")  # подождали и досчитали
        with self.assertRaises(ApiError):
            rag.embed(self.ROUTE | {"api_key": "good", "model": "embed-broken"}, ["а"])

    def test_damaged_cache_is_rebuilt(self):
        documents = [knowledge.load(self.big())]
        self.index(documents)
        for path in (self.dir / "rag_cache").glob("*.npy"):
            path.write_bytes(b"broken")
        self.assertEqual(self.index(documents)[2], "")
        self.assertIsNotNone(documents[0].vectors)

    def test_fragments_overlap(self):
        document = knowledge.load(self.big())
        before, window = document.chunks[0], document.window(1)
        tail = before[-60:].split()[-1]
        self.assertIn(tail, window.partition("\n")[0])
        self.assertTrue(window.endswith(document.chunks[1]))
        self.assertEqual(document.window(0), before)

    def test_past_sessions(self):
        folder = self.dir / "notes"
        folder.mkdir()
        (folder / "session-1.md").write_text("Решили взять PostgreSQL для склада.", encoding="utf-8")
        (folder / "session-2.md").write_text("Говорили про отпуск Марата.", encoding="utf-8")
        (folder / "note.txt").write_text("PostgreSQL", encoding="utf-8")
        base = knowledge.KnowledgeBase([knowledge.load(p) for p in knowledge.notes(folder)], past=True)
        self.assertEqual(len(base.documents), 2)
        text = base.context("Почему решили взять PostgreSQL?")
        self.assertIn("session-1.md", text)
        self.assertNotIn("Марата", text)
        self.assertEqual(base.context("Что такое рекурсия в программировании?"), "")
        self.assertEqual(knowledge.notes(self.dir / "нет"), [])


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


class ReleaseTest(unittest.TestCase):
    def test_changelog_describes_this_version(self):
        sys.path.append(str(Path(__file__).parent.parent / "packaging"))
        from release_notes import ROOT, notes

        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("- ", notes(updates.APP_VERSION, text))
        self.assertEqual(notes("2.4", text), "")
        self.assertEqual(notes("1.0.0", "## 1.0.0 — дата\n\nодно\n\n### два\n\n## 0.9\nстарое"), "одно\n\n### два")


class SandboxTest(unittest.TestCase):
    """Код из ответа не должен навредить компьютеру и узнать ключи."""

    def check(self, code, language="python", seconds=5.0):
        from core.sandbox import CodeRunner

        found = []
        runner = CodeRunner(language, code, seconds=seconds)
        runner.done.connect(found.append)
        runner.run()
        return found[0]

    def test_results(self):
        self.assertEqual((self.check("print('привет')").state, self.check("print('привет')").output), ("ok", "привет"))
        run = self.check("def f():\n    return 1 / 0\nf()")
        self.assertEqual((run.state, run.error), ("error", "ZeroDivisionError: division by zero"))
        self.assertIn("line 2", run.details)

    def test_limits(self):
        self.assertIn("1 с", self.check("while True: pass", seconds=1.0).error)
        self.assertIn("вывода", self.check("while True: print('x' * 99)").error)
        self.assertIn("MemoryError", self.check("x = bytearray(3 * 1024 ** 3)").error)

    def test_children_die_with_the_program(self):
        child = "import time\nwhile True: time.sleep(.05); print(1, flush=True)"
        run = self.check(
            f"import subprocess, sys\np = subprocess.Popen([sys.executable, '-c', {child!r}])\n"
            "print(p.pid, flush=True)\nwhile True: pass", seconds=1.5,
        )
        self.assertEqual(run.state, "error")
        pid = int(run.output.split()[0])
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x100000, False, pid)
        if handle:  # номер ещё не освободился, но сам процесс должен быть завершён
            self.assertEqual(kernel.WaitForSingleObject(handle, 1000), 0)
            kernel.CloseHandle(handle)

    def test_files_and_keys_are_safe(self):
        with tempfile.TemporaryDirectory() as folder:
            mine = Path(folder) / "mine.txt"
            mine.write_text("цел", encoding="utf-8")
            for code in (f"open({str(mine)!r}, 'w')", f"import os; os.remove({str(mine)!r})"):
                run = self.check(code)
                self.assertIn("PermissionError", run.error)
                self.assertNotIn(Path.home().name + "\\", run.details)  # имя пользователя не уходит
            self.assertEqual(mine.read_text(encoding="utf-8"), "цел")
        with mock.patch.dict("os.environ", {"SOME_API_KEY": "secret"}):
            self.assertEqual(self.check("import os; print('SOME_API_KEY' in os.environ)").output, "False")

    def test_cards(self):
        from core import cards

        broken = 'Список: [{"q": "a;b", "a": "c"}, {"q": "", "a": "x"}, {"z": 1}, {"q": "a;b", "a": "d"}, {"q": "обрыв'
        self.assertEqual(cards.parse(broken), [("a;b", "c")])
        self.assertEqual(cards.parse("не список"), [])
        self.assertEqual(cards.parse('{"cards": [{"q": "a", "a": "b"}]}'), [("a", "b")])
        self.assertEqual(cards.parse('{"a":' * 20000), [])
        with tempfile.TemporaryDirectory() as folder:
            paths = [cards.save([("q\ud83d", "a")], Path(folder)) for _ in range(3)]
            self.assertEqual(len(set(paths)), 3)  # старый файл не затирается
            self.assertEqual(paths[0].read_text("utf-8"), "q\ufffd;a\n")
            store = history.HistoryStore(Path(folder))
            session = store.new_session("m")
            self.assertEqual(store.add(session, "Вопрос", "q", "\ud83d", "m"), "")
        rows = [('say "hi"', "1\r\n2"), ("#include", "x")]
        text = cards.to_csv(rows)
        import csv
        import io

        self.assertEqual(list(csv.reader(io.StringIO(text), delimiter=";")), [['say "hi"', "1\n2"], ["#include", "x"]])
        self.assertTrue(text.splitlines()[-1].startswith('"#include"'))

    def test_screen_difference(self):
        from core.screen_watch import STEP, difference

        self.assertEqual(difference(bytes(100), bytes([STEP] * 100)), 0)  # сжатие и сглаживание
        self.assertEqual(difference(bytes(100), b"\xff" * 5 + bytes(95)), 5)

if __name__ == "__main__":
    unittest.main()
