"""Поддельный OpenAI-совместимый сервер: поведение задаётся именем модели."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
        if not self.path.startswith("/v1"):
            return self.page()
        if self.headers.get("authorization") != "Bearer good":
            return self.reply(401, '{"error":{"message":"bad key"}}')
        names = ("models/b-model", "a-model", "spare", "whisper-x")
        self.reply(200, json.dumps({"data": [{"id": n} for n in names]}))

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["content-length"]))
        if "transcriptions" in self.path:
            seen.append(("stt", raw))
            return self.reply(200, '{"text":"Какая столица Франции?"}')
        body = json.loads(raw)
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


def chats():
    return [body for kind, body in seen if kind == "chat"]
