"""Универсальный клиент OpenAI-совместимых API: чат со стримингом, модели, распознавание."""
from __future__ import annotations

import base64
import itertools
import json
import re
import threading
import time
from urllib.parse import urlsplit

import httpx
from PyQt6.QtCore import QObject, pyqtSignal

from core.config import is_local
from core.i18n import t


class ApiError(Exception):
    """Ошибка с готовым для показа пользователю текстом."""

    def __init__(self, text: str, code: int = 0, retry_after: float = 0):
        super().__init__(text)
        self.code = code
        self.retry_after = retry_after


def _url(base_url: str, path: str) -> str:
    base = base_url.strip().rstrip("/")
    try:
        parts = urlsplit(base)
        valid = parts.scheme in ("http", "https") and parts.hostname and parts.port != 0
    except ValueError:
        valid = False
    if not valid:
        raise ApiError(t("Неверный Base URL. Он должен начинаться с http:// или https://."))
    return f"{base}/{path}"


_clients: dict[bool, httpx.Client] = {}
_clients_lock = threading.Lock()


def _client(base_url: str) -> httpx.Client:
    """Общий клиент: соединение остаётся открытым, и следующий ответ начинается быстрее."""
    local = is_local(base_url)
    with _clients_lock:
        if local not in _clients:
            # Локальный сервер не должен идти через системный прокси.
            _clients[local] = httpx.Client(
                trust_env=not local, limits=httpx.Limits(keepalive_expiry=90)
            )
        return _clients[local]


def _timeout(seconds: float) -> httpx.Timeout:
    return httpx.Timeout(seconds, connect=10)


def _headers(api_key: str) -> dict[str, str]:
    key = api_key.strip()
    if not key:
        return {}
    if re.search(r"[^\x21-\x7e]", key):  # пробел или перенос строки внутри тоже не годится
        raise ApiError(t("В API-ключе есть недопустимые символы. Скопируйте его заново."))
    return {"Authorization": f"Bearer {key}"}


def _detail(body) -> str:
    """Достаёт текст ошибки из разных форматов ответа."""
    if isinstance(body, list) and body:
        body = body[0]
    if isinstance(body, dict):
        err = body.get("error", body)
        if isinstance(err, dict):
            return str(err.get("message") or err.get("detail") or "")[:500]
        return str(err)[:500]
    return ""


def _http_error(response: httpx.Response) -> ApiError:
    try:
        detail = _detail(json.loads(response.read()))
    except (ValueError, httpx.HTTPError):
        detail = ""
    code = response.status_code
    try:
        wait = max(0.0, min(3600.0, float(response.headers.get("retry-after", ""))))
    except ValueError:  # нет заголовка или в нём дата
        wait = 0.0
    if code == 429:
        hint = t(" Повторите через {0:.0f} с.", wait) if wait else t(" Подождите и повторите.")
        text = t("Слишком много запросов или исчерпана квота (429).") + hint
    elif code in (401, 403) or (code == 400 and "api key" in detail.lower()):
        text = t("Ключ не принят ({0}). Проверьте API Key в настройках.", code)
        code = 401  # Gemini сообщает о неверном ключе кодом 400
    elif code == 402:
        text = t("Недостаточно средств на счёте провайдера (402).")
    elif code == 404:
        text = (
            t("Модель или адрес не найдены (404). Возможно, модель сняли с поддержки: "
            "нажмите «Загрузить модели» в настройках и выберите другую.")
        )
    elif code == 413:
        text = t("Запрос слишком большой для этой модели (413).")
    elif code >= 500:
        text = t("Сбой на стороне провайдера ({0}). Повторите позже.", code)
    else:
        text = t("Запрос отклонён ({0}). Возможно, модель не поддерживает такой ввод.", code)
    return ApiError(f"{text}\n\n{detail}" if detail else text, code, wait)


def describe_error(exc: Exception) -> str:
    if isinstance(exc, ApiError):
        return str(exc)
    if isinstance(exc, httpx.TimeoutException):
        return t("Сервер не ответил вовремя (таймаут). Повторите запрос.")
    if isinstance(exc, httpx.ConnectError):
        return t("Нет соединения. Проверьте интернет и Base URL. Для Ollama: запущен ли сервер?")
    if isinstance(exc, httpx.HTTPError):
        return t("Ошибка сети: {0}.", type(exc).__name__)
    return t("Непредвиденная ошибка: {0}: {1}", type(exc).__name__, exc)


def fetch_models(base_url: str, api_key: str) -> list[str]:
    """GET /models. Блокирующий вызов — запускать в фоне."""
    response = _client(base_url).get(
        _url(base_url, "models"), headers=_headers(api_key), timeout=_timeout(20)
    )
    if response.status_code != 200:
        raise _http_error(response)
    try:
        body = response.json()
    except ValueError:
        raise ApiError(t("Сервер вернул не JSON. Проверьте Base URL.")) from None
    items = body.get("data") if isinstance(body, dict) else body
    if not isinstance(items, list):
        raise ApiError(t("Неожиданный формат списка моделей."))
    ids = {
        str(item["id"]).removeprefix("models/")  # так отдаёт Gemini
        for item in items
        if isinstance(item, dict) and item.get("id")
    }
    return sorted(ids, key=str.lower)


def short_name(model: str) -> str:
    """Короткое имя для статус-бара: gemini-2.5-flash-lite → flash-lite.

    Списка моделей здесь нет: отбрасываем поставщика, семейство, версии и служебные слова.
    """
    name = model.strip().rpartition("/")[2].partition(":")[0]
    parts = [
        part for part in name.split("-")
        if part and not any(c.isdigit() for c in part)
        and part.lower() not in ("preview", "latest", "exp", "experimental", "instruct", "it")
    ]
    return "-".join(parts[1:]) or name


def has_image(content) -> bool:
    return isinstance(content, list) and any(part["type"] == "image_url" for part in content)


GEMINI_HOST = "generativelanguage.googleapis.com"


def _transcribe_gemini(base_url: str, api_key: str, model: str, wav: bytes, language: str) -> str:
    """У Gemini нет /audio/transcriptions: звук уходит через generateContent."""
    parts = urlsplit(base_url)
    sound = {"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(wav).decode()}}
    body: dict = {"contents": [{"role": "user", "parts": [sound]}]}
    if "transcri" in model:
        if language:
            body["generationConfig"] = {"audioTranscriptionConfig": {"languageCodes": [language]}}
    else:  # обычная модель: просим только расшифровать
        order = "Расшифруй речь дословно на языке оригинала. Выведи только текст. "
        body["contents"][0]["parts"].append({"text": order + "Если речи нет, не выводи ничего."})
    key = _headers(api_key).get("Authorization", "").removeprefix("Bearer ")
    response = _client(base_url).post(
        f"{parts.scheme}://{parts.netloc}/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key}, json=body, timeout=_timeout(45),
    )
    if response.status_code != 200:
        raise _http_error(response)
    try:
        found = response.json().get("candidates") or [{}]
        pieces = (found[0].get("content") or {}).get("parts") or []
        return "".join(p.get("text") or "" for p in pieces if not p.get("thought")).strip()
    except (ValueError, AttributeError):
        raise ApiError(t("Неожиданный ответ сервиса распознавания.")) from None


def transcribe(base_url: str, api_key: str, model: str, wav: bytes, language: str = "") -> str:
    """POST /audio/transcriptions. Блокирующий вызов — запускать в фоне."""
    if not model.strip():
        raise ApiError(t("Не выбрана модель распознавания (Настройки → Звук)."))
    if GEMINI_HOST in base_url:
        return _transcribe_gemini(base_url, api_key, model.strip(), wav, language.strip())
    data = {"model": model.strip(), "response_format": "json"}
    if language.strip():
        data["language"] = language.strip()
    response = _client(base_url).post(
        _url(base_url, "audio/transcriptions"),
        headers=_headers(api_key),
        data=data,
        files={"file": ("speech.wav", wav, "audio/wav")},
        timeout=_timeout(45),
    )
    if response.status_code != 200:
        raise _http_error(response)
    try:
        return str(response.json().get("text") or "").strip()
    except (ValueError, AttributeError):
        raise ApiError(t("Неожиданный ответ сервиса распознавания.")) from None


def _delta_text(payload: dict) -> str:
    choices = payload.get("choices") or []
    if not choices:
        return ""
    part = choices[0].get("delta") or choices[0].get("message") or {}
    content = part.get("content")
    if isinstance(content, list):  # некоторые серверы отдают список частей
        return "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return content or ""


class LLMClient(QObject):
    """Выполняет запросы в фоновых потоках и сообщает о результате сигналами.

    Если модель не ответила, тот же вопрос уходит следующей из списка `routes`.
    """

    chunk = pyqtSignal(int, str)
    rerouted = pyqtSignal(int, str, str)  # запрос, новая модель, причина
    answered = pyqtSignal(int, str, str)  # запрос, кто на самом деле отвечает, его роль
    finished = pyqtSignal(int)
    failed = pyqtSignal(int, str)

    # Модели, которым нужна пауза после 429 или сбоя: не тратим на них время каждый раз.
    _paused: dict[tuple[str, str], float] = {}
    # Какой уровень размышления модель приняла, чтобы не подбирать его каждый раз.
    _efforts: dict[tuple, str] = {}

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._ids = itertools.count(1)
        self._cancel = threading.Event()

    def ask(self, routes: list[dict], messages: list[dict], timeout: float, first: float) -> int:
        """Отменяет предыдущий запрос и начинает новый. Возвращает его номер.

        timeout — предел ожидания для последней модели, first — для тех, у кого есть замена.
        """
        self.cancel()
        self._cancel = threading.Event()
        request_id = next(self._ids)
        threading.Thread(
            target=self._run,
            args=(request_id, routes, messages, timeout, first, self._cancel),
            daemon=True,
        ).start()
        return request_id

    def cancel(self) -> None:
        self._cancel.set()

    def _run(self, rid, routes, messages, timeout, first, cancel) -> None:
        try:
            now = time.monotonic()
            # Модели на паузе уходят в конец очереди, но не выбрасываются совсем.
            order = sorted(routes, key=lambda r: self._paused.get(self._key(r), 0) > now)
            errors: list[tuple[str, str]] = []
            if order[0] is not routes[0]:
                self.rerouted.emit(rid, order[0]["model"], t("у основной модели пауза после сбоя"))
            for number, route in enumerate(order, start=1):
                limit = timeout if number == len(order) else min(first, timeout)
                try:
                    got_text = False
                    for text in self._stream(route, messages, limit, cancel):
                        if cancel.is_set():
                            return
                        if not got_text:
                            self.answered.emit(rid, route["model"], route.get("role", ""))
                        got_text = True
                        self.chunk.emit(rid, text)
                    if cancel.is_set():
                        return
                    if not got_text:
                        raise ApiError(t("Модель вернула пустой ответ. Попробуйте ещё раз."))
                    self._paused.pop(self._key(route), None)
                    self.finished.emit(rid)
                    return
                except Exception as exc:  # поток не должен уронить приложение
                    if cancel.is_set():
                        return
                    self._pause(route, exc)
                    errors.append((route["model"] or t("модель не выбрана"), describe_error(exc)))
                    if number < len(order):
                        self.rerouted.emit(
                            rid, order[number]["model"], errors[-1][1].splitlines()[0]
                        )
            if len(errors) == 1:
                self.failed.emit(rid, errors[0][1])
            else:
                lines = [f"{model}: {text.splitlines()[0]}" for model, text in errors]
                self.failed.emit(rid, t("Не ответила ни одна модель.\n\n") + "\n".join(lines))
        except RuntimeError:
            pass  # приложение уже закрывается, объект Qt удалён

    @staticmethod
    def _key(route: dict) -> tuple[str, str]:
        return route["base_url"], route["model"]

    def _pause(self, route: dict, exc: Exception) -> None:
        seconds = 0.0
        if isinstance(exc, ApiError):
            if exc.code == 429:
                seconds = exc.retry_after or 60
            elif exc.code in (401, 402, 403, 404) or exc.code >= 500:
                seconds = 60
        elif isinstance(exc, httpx.HTTPError):
            seconds = 30
        if seconds:
            self._paused[self._key(route)] = time.monotonic() + seconds

    def _stream(self, settings, messages, timeout, cancel):
        """Поток текста. Уровень размышления понижается до принятого моделью."""
        efforts = settings.get("efforts") or ("",)
        key = (*self._key(settings), efforts)
        if key in self._efforts:
            efforts = efforts[efforts.index(self._efforts[key]):]
        for effort in efforts:
            try:
                for text in self._stream_once(settings, messages, timeout, cancel, effort):
                    self._efforts[key] = effort
                    yield text
                return
            except ApiError as exc:
                # 400 и 422 приходят до начала ответа: сервер не принял параметр.
                refused = exc.code in (400, 422)
                if not refused or effort == efforts[-1]:
                    raise

    @staticmethod
    def _stream_once(settings, messages, timeout, cancel, effort):
        model = settings["model"].strip()
        if not model:
            raise ApiError(t("Не выбрана модель. Откройте настройки и укажите Model ID."))
        base_url = settings["base_url"]
        body = {"model": model, "messages": messages, "stream": True}
        if effort:
            body["reasoning_effort"] = effort
        deadline = time.monotonic() + timeout
        with _client(base_url).stream(
            "POST",
            _url(base_url, "chat/completions"),
            headers=_headers(settings["api_key"]),
            json=body,
            timeout=_timeout(timeout),
        ) as response:
            if response.status_code != 200:
                raise _http_error(response)
            if "application/json" in response.headers.get("content-type", ""):
                # Сервер проигнорировал stream=True и ответил целиком.
                body = json.loads(response.read())
                if isinstance(body, dict) and body.get("error"):
                    raise ApiError(t("Ошибка провайдера: {0}", _detail(body)))
                yield _delta_text(body)
                return
            started = False
            for line in response.iter_lines():
                if cancel.is_set():
                    return
                # Служебные строки «ещё думаю» не считаются ответом и таймаут не продлевают.
                if not started and time.monotonic() > deadline:
                    raise httpx.ReadTimeout(t("нет начала ответа"))
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                try:
                    payload = json.loads(data)
                except ValueError:
                    continue
                if not isinstance(payload, dict):
                    continue
                if payload.get("error"):
                    raise ApiError(t("Ошибка провайдера: {0}", _detail(payload)))
                text = _delta_text(payload)
                if text:
                    started = True
                    yield text
