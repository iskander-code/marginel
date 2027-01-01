"""Поддельный OpenAI-совместимый сервер: поведение задаётся именем модели."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

TOPICS = (("отпуск", "отдых", "каникул"), ("зарплат", "деньг", "оклад"), ("кот", "собак"), ("текст",))
seen = []  # («chat», тело) и («stt», байты)
CODE = ["Привет ", "**мир**\n\n```python\n", "def f():\n    return 1\n", "```\n\n```\nвторой\n```\n"]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def reply(self, code, body, kind="application/json", extra=()):
        data = body.encode()
        self.send_response(code)
        self.send_header("content-type", kind)
        for name, value in extra:
            self.send_header(name, value)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def page(self):
        """Страницы для чтения по ссылке."""
        text = "<title>Заметка</title><p>" + "Индекс ускоряет поиск. " * 20
        if self.path in ("/moved", "/loop"):
            self.reply(302, "", extra=[("location", "/page" if self.path == "/moved" else "/loop")])
        elif self.path == "/picture":
            self.reply(200, "x", "image/png")
        elif self.path in ("/page", "/long"):
            self.reply(200, text * (200 if self.path == "/long" else 1), "text/html; charset=utf-8")
        else:
            self.reply(404, "")

    def do_GET(self):
        if self.path.startswith("/papers/"):
            return self.papers()
        if not self.path.startswith("/v1"):
            return self.page()
        if self.headers.get("authorization") != "Bearer good":
            return self.reply(401, '{"error":{"message":"bad key"}}')
        names = ("models/b-model", "a-model", "spare", "whisper-x", "embed-new-preview",
                 "embed-x")
        self.reply(200, json.dumps({"data": [{"id": n} for n in names]}))

    def papers(self):
        """Каталоги статей. Слово в запросе выбирает поведение."""
        address = urlsplit(self.path)
        asked = dict(parse_qsl(address.query))
        name, query = address.path.removeprefix("/papers/"), asked.get("search") or asked.get("query") or asked["q"]
        seen.append((name, asked))
        if "limit" in query or name == "semantic" and "one" in query:
            return self.reply(429, "{}")
        if "html" in query:
            return self.reply(200, "<html>")
        if "odd" in query:
            return self.reply(200, '{"results": [1], "data": [1], "organic_results": [1]}')
        if "slow" in query:
            time.sleep(1.5)
        if "nothing" in query:
            return self.reply(200, "{}")
        if name == "google":
            if asked["api_key"] != "good":
                return self.reply(401, "{}")
            found = {"organic_results": [{
                "title": "Sleep [review]", "link": "https://x.org/1", "snippet": "About sleep",
                "publication_info": {"summary": "J Smith, A Lee - Nature, 2024 - nature.com"},
                "inline_links": {"cited_by": {"total": 7}},
                "resources": [{"file_format": "PDF", "link": "https://x.org/1.pdf"}],
            }]}
        elif name == "openalex":
            found = {"results": [{
                "doi": "https://doi.org/10.1/sleep", "display_name": "Sleep and <i>memory</i>",
                "publication_year": 2024, "cited_by_count": 12, "type": "article",
                "authorships": [{"author": {"display_name": n}} for n in ("John Smith", "Ann Lee", "Bo Wu")],
                "primary_location": {"source": {"display_name": "Nature"}}, "best_oa_location": None,
                "abstract_inverted_index": {"helps": [1], "Sleep": [0], "memory": [2]},
            }, {"display_name": "Second work", "publication_year": None, "authorships": [],
                "primary_location": None, "abstract_inverted_index": None}]}
        else:
            found = {"data": [{
                "title": "Sleep and memory", "authors": [{"name": "John Smith"}], "year": 2024,
                "venue": "Nature", "citationCount": 15, "abstract": None, "externalIds": {"DOI": "10.1/sleep"},
                "openAccessPdf": {"url": "https://x.org/s.pdf"}, "url": "https://s2.org/1",
            }, {"title": "Third work", "authors": [{"name": "Smith, John"}, {"name": "Иванов И. И."}],
                "year": 2021, "openAccessPdf": {"url": "javascript:alert(1)"}}]}
        return self.reply(200, json.dumps(found))

    def embeddings(self, body):
        """Вектор — сколько слов из каждой темы. Темы связывают слова с разными корнями."""
        seen.append(("embed", body))
        if body["model"] == "embed-broken":
            return self.reply(500, "{}")
        if body["model"] == "embed-limit" and len(embeds()) == 1:
            return self.reply(429, "{}", extra=[("retry-after", "0.1")])
        rows = []
        for text in body["input"]:
            low = text.lower()
            rows.append([sum(low.count(word) for word in topic) + 0.01 for topic in TOPICS])
        data = [{"index": n, "embedding": row} for n, row in enumerate(rows)]
        return self.reply(200, json.dumps({"data": data[::-1]}))

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["content-length"]))
        if "transcriptions" in self.path:
            seen.append(("stt", raw))
            return self.reply(200, '{"text":"Какая столица Франции?"}')
        body = json.loads(raw)
        if self.path == "/v1/embeddings":
            return self.embeddings(body)
        if self.path == "/tavily":
            key = self.headers.get("authorization", "").removeprefix("Bearer ")
            if key != "good":
                return self.reply(432 if key == "limit" else 401, '{"detail":{"error":"no"}}')
            found = [{"title": h, "url": f"https://{h}/", "content": body["query"]}
                     for h in ("a.com", "b.org", "c.net", "d.io")]
            return self.reply(200, json.dumps({"results": found[:body["max_results"]]}))
        if self.path.endswith(":generateContent"):
            seen.append(("gemini", {"path": self.path, "key": self.headers.get("x-goog-api-key"),
                                    **body}))
            if "limit" in self.path:
                return self.reply(429, '{"error":{"message":"quota"}}')
            parts = [] if "quiet" in self.path else [{"text": "Привет, "}, {"text": "мир"}]
            return self.reply(200, json.dumps({"candidates": [{"content": {"parts": parts}}]}))
        seen.append(("chat", body))
        model = body["model"]
        if model == "429":
            return self.reply(429, '[{"error":{"message":"quota"}}]', extra=[("retry-after", "7.5")])
        effort = body.get("reasoning_effort")
        if (model, effort) in (("no-minimal", "minimal"), ("no-effort", "minimal"),
                               ("no-effort", "low")):
            return self.reply(400, '[{"error":{"message":"level not supported"}}]')
        if model == "badkey":
            return self.reply(400, '[{"error":{"message":"API key not valid"}}]')
        if model == "bad":
            return self.reply(400, '{"error":{"message":"too long"}}')
        if model == "empty":
            return self.reply(200, "data: [DONE]\n\n", "text/event-stream")
        if model == "plain":
            return self.reply(200, '{"choices":[{"message":{"content":"целиком"}}]}')
        if model == "html":
            return self.reply(502, "<html>")
        if model == "silent":
            time.sleep(4)
            return None
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        try:
            if model == "stall":  # соединение живое, но ответа нет
                for _ in range(40):
                    self.wfile.write(b": processing\n\n")
                    self.wfile.flush()
                    time.sleep(0.1)
                return None
            for text in CODE:
                line = json.dumps({"choices": [{"delta": {"content": text}}]}, ensure_ascii=False)
                self.wfile.write(f"data: {line}\n\n".encode())
                self.wfile.flush()
                time.sleep(0.4 if model == "slow" else 0.03)
            if model == "miderr":
                self.wfile.write(b'data: {"error":{"message":"boom"}}\n\n')
                return None
            self.wfile.write(b'data: {"choices":[]}\n\ndata: [DONE]\n\n')
        except OSError:
            pass  # клиент отменил запрос
        return None


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}/v1"


def embeds():
    return [body for kind, body in seen if kind == "embed"]


def chats():
    return [body for kind, body in seen if kind == "chat"]
