"""Всё, что нужно узнать до ответа: страницы, поиск в сети, статьи, место в материалах."""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field

from PyQt6.QtCore import QThread, pyqtSignal

from core import rag, scholar_search, web_search
from core.i18n import t

log = logging.getLogger("overlay")


@dataclass
class Needs:
    query: str = ""      # искать в сети
    links: list[str] = field(default_factory=list)
    papers: str = ""     # искать статьи
    materials: str = ""  # найти по смыслу в материалах
    web: dict = field(default_factory=dict)
    scholar: dict = field(default_factory=dict)
    embed: dict = field(default_factory=dict)  # адрес, ключ и модель эмбеддингов

    def __bool__(self) -> bool:
        return bool(self.query or self.links or self.papers or self.materials)


@dataclass
class Found:
    sources: list = field(default_factory=list)
    failed: list[str] = field(default_factory=list)  # непрочитанные ссылки
    papers: list | None = None   # None — не искали или не вышло
    vector: object = None        # вопрос в виде вектора
    embed_failed: bool = False
    problem: str = ""            # что сказать человеку


class Lookup(QThread):
    """Делает всё одновременно. Не дольше DEADLINE, даже если сайт завис."""

    done = pyqtSignal(object)

    def __init__(self, needs: Needs, parent=None):
        super().__init__(parent)
        self._needs = needs
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def _jobs(self) -> list[tuple[str, object, float]]:
        """Что сделать и сколько секунд на это есть."""
        n, limit = self._needs, web_search.DEADLINE
        jobs = [("link", lambda link=link: web_search.read_page(link), limit) for link in n.links]
        if n.query:
            w = n.web
            jobs.append(("web", lambda: web_search.search(
                n.query, w["results"], w["provider"], w["tavily_key"]), limit))
        if n.papers:
            s = n.scholar
            jobs.append(("papers", lambda: scholar_search.search(
                n.papers, s["results"], s["provider"], s["serpapi_key"], s["recent"]), limit))
        if n.materials:
            jobs.append(("vector", lambda: rag.embed(n.embed, [n.materials], rag.QUERY_TIMEOUT)[0],
                         min(limit, rag.QUERY_TIMEOUT + 0.5)))
        return jobs

    def run(self) -> None:
        results: dict[int, tuple[object, str]] = {}

        def work(number: int, job) -> None:
            try:
                results[number] = (job(), "")
            except (web_search.WebError, scholar_search.ScholarError) as exc:
                results[number] = (None, str(exc))
            except Exception as exc:
                log.warning("Подготовка ответа: %s", type(exc).__name__)
                results[number] = (None, t("внутренняя ошибка"))

        jobs, started = self._jobs(), time.monotonic()
        for number, (_, job, _) in enumerate(jobs):
            threading.Thread(target=work, args=(number, job), daemon=True).start()
        while any(
            number not in results and time.monotonic() - started < limit
            for number, (_, _, limit) in enumerate(jobs)
        ):
            if self._cancel.wait(0.02):
                return
        found, problems, links = Found(), [], iter(self._needs.links)
        for number, (kind, _, _) in enumerate(jobs):
            value, error = results.get(number, (None, t("нет ответа вовремя")))
            if kind == "link":
                link = next(links)
                if error:
                    found.failed.append(link)
                    problems.append(t("Страница не прочитана: {0}", error))
                else:
                    found.sources.append(value)
            elif kind == "web":
                found.sources += value or []
                if error:
                    problems.append(t("Ответ без поиска: {0}", error))
            elif kind == "papers":
                found.papers = None if error else value
                if error:
                    problems.append(t("Ответ без научного поиска: {0}", error))
                elif not value:
                    problems.append(t("Статьи не найдены. Попробуйте спросить на английском"))
            else:  # поиск по словам работает и без этого, поэтому человеку не сообщаем
                found.vector, found.embed_failed = value, bool(error)
        found.problem = " · ".join(dict.fromkeys(problems))
        if not self._cancel.is_set():
            self.done.emit(found)
