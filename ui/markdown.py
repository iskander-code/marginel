"""Markdown ответа → HTML с подсветкой кода."""
from __future__ import annotations

from html import escape

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

from core.i18n import t
from core.sandbox import LANGUAGES, Run
from ui import theme


def code_blocks(text: str) -> list[str]:
    """Содержимое всех блоков кода ответа по порядку."""
    return [
        token.content.rstrip("\n")
        for token in MarkdownIt("commonmark").parse(text)
        if token.type in ("fence", "code_block")
    ]


def runnable(text: str) -> dict[int, tuple[str, str]]:
    """Блоки, которые можно проверить: номер блока → язык и код."""
    blocks = [
        token for token in MarkdownIt("commonmark").parse(text)
        if token.type in ("fence", "code_block")
    ]
    return {
        number: (LANGUAGES[word], token.content)
        for number, token in enumerate(blocks) if (word := _word(token.info)) in LANGUAGES
    }


def _word(info: str) -> str:
    return info.split()[0].lower() if info.split() else ""


class MarkdownRenderer:
    def __init__(self):
        self.masked = False
        self.code_size = 9
        self.copy_links = False  # ссылка «Копировать» над каждым блоком кода
        self.code_background = theme.COLOR["surface"]
        self._cache: dict[tuple, str] = {}
        self._formatter = HtmlFormatter(style=theme.CodeStyle, noclasses=True, nowrap=True)
        # Сырой HTML и картинки отключены: ответ модели не должен ничего загружать.
        self._md = MarkdownIt("commonmark", {"html": False, "breaks": True})
        self._md.enable(["table", "strikethrough"]).disable("image")
        # Эти адреса — кнопки программы: ссылка из ответа не должна сама запускать код.
        allowed = self._md.validateLink
        self._md.validateLink = lambda url: (
            allowed(url) and url.strip().partition(":")[0].lower() not in ("run", "fix", "copy")
        )
        # Заголовки модели — это выделенные строки, а не крупный текст на всё окно.
        self._md.add_render_rule(
            "heading_open", lambda *_: '<p style="margin-top: 6px;"><strong>'
        )
        self._md.add_render_rule("heading_close", lambda *_: "</strong></p>")
        self._md.add_render_rule("fence", self._fence)
        self._md.add_render_rule("code_block", self._fence)

    def _fence(self, tokens, index, _options, env) -> str:
        token = tokens[index]
        # Пока ответ идёт, блок перерисовывается много раз: подсветку готовых блоков храним.
        key = (token.info, token.content, self.masked, self.code_size)
        if key not in self._cache:
            if len(self._cache) > 200:
                self._cache.clear()
            self._cache[key] = self._code_html(token)
        html = self._cache[key]
        if not self.copy_links:
            return html
        number = sum(x.type in ("fence", "code_block") for x in tokens[:index])
        name = escape(token.info.split()[0]) if token.info.split() else ""
        color = theme.COLOR["masked-text" if self.masked else "text-muted"]
        size = max(7, self.code_size - 1)
        runs, check = env.get("runs"), ""
        if runs is not None and _word(token.info) in LANGUAGES:
            run = runs.get(number)
            if run is None or run.state != "running":
                again = t("Проверить ещё раз") if run else t("Проверить код")
                check = f'<a href="run:{number}" style="color: {color};">▶&nbsp;{again}</a> &nbsp;·&nbsp; '
            if run:
                html = html.replace("<!--run-->", self._run_html(run, number, size), 1)
        link = (
            f'<p align="right" style="margin: 0; font-size: {size}pt; color: {color};">{name} &nbsp;'
            f'{check}<a href="copy:{number}" style="color: {color};">{t("Копировать")}</a></p>'
        )
        return html.replace("<!--copy-->", link, 1)

    def _run_html(self, run: Run, number: int, size: int) -> str:
        """Итог проверки под кодом: что получилось, что напечатано и кнопка «Починить»."""
        c = theme.COLOR
        color = c["masked-text"] if self.masked else {
            "ok": c["listening"], "error": c["danger"], "missing": c["warning"],
        }.get(run.state, c["text-muted"])
        text = {"running": t("Проверяю…"), "ok": "✓ OK"}.get(run.state) or f"✕ {run.error}"
        html = f'<p style="margin: 6px 0 0 0; font-size: {size}pt; color: {color};">{escape(text)}'
        if run.state == "error":
            link = c["masked-text"] if self.masked else c["accent"]
            html += f' &nbsp;<a href="fix:{number}" style="color: {link};">{t("Починить")}</a>'
        html += "</p>"
        if run.output:
            muted = c["masked-text" if self.masked else "text-muted"]
            html += (
                f'<pre style="white-space: pre-wrap; margin: 2px 0 0 0; font-family: {theme.MONO}; '
                f'font-size: {size}pt; color: {muted};">{escape(run.output)}</pre>'
            )
        return html

    def _code_html(self, token) -> str:
        words = token.info.split()
        if self.masked:
            code, background = escape(token.content), ""
        else:
            try:
                lexer = get_lexer_by_name(words[0]) if words else TextLexer()
            except ClassNotFound:
                lexer = TextLexer()
            code = highlight(token.content, lexer, self._formatter)
            background = f' bgcolor="{self.code_background}"'
        return (
            f'<table width="100%" cellpadding="8" cellspacing="0"{background} '
            f'style="margin-top: 2px; margin-bottom: 8px;"><tr><td><!--copy-->'
            f'<pre style="white-space: pre-wrap; margin: 0; font-family: {theme.MONO}; '
            f'font-size: {self.code_size}pt;">'
            f"{code.rstrip()}</pre><!--run--></td></tr></table>"
        )

    def render(self, text: str, runs: dict[int, Run] | None = None) -> str:
        """runs — итоги проверки кода по номерам блоков; None — проверять нельзя."""
        return self._md.render(text, {"runs": runs})
