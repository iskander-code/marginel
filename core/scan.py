"""Текст со сканов: распознавание, встроенное в Windows. Файлы никуда не отправляются.

Работает отдельным процессом: WinRT и Qt вместе падают при выходе, а повреждённый PDF
не должен закрывать приложение.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from core import i18n
from core.i18n import t

MAX_PAGES = 60
WIDTH = 2000  # точек по ширине страницы: мельче текст теряется, крупнее — медленнее


def _command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--scan"]
    return [sys.executable, "-X", "utf8", str(Path(__file__).parent.parent / "main.py"), "--scan"]


def read_pages(path: Path, pages: list[int]) -> dict[int, str]:
    """Распознаёт страницы PDF с указанными номерами (с нуля). Запускать в фоне."""
    pages = pages[:MAX_PAGES]
    try:
        done = subprocess.run(
            [*_command(), str(path), json.dumps(pages)],
            capture_output=True, stdin=subprocess.DEVNULL, timeout=30 + 5 * len(pages),
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        result = json.loads(done.stdout.decode("utf-8"))
    except subprocess.TimeoutExpired:
        raise ValueError(t("скан распознаётся слишком долго")) from None
    except (OSError, ValueError):
        raise ValueError(t("не удалось распознать скан")) from None
    if "error" in result:
        raise ValueError(t(result["error"]))
    return {int(number): text for number, text in result.items()}


def _recognize_pages(path: Path, pages: list[int]) -> dict[int, str]:
    try:
        from winrt.windows.data.pdf import PdfDocument, PdfPageRenderOptions
        from winrt.windows.graphics.imaging import BitmapDecoder
        from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream
    except ImportError:
        raise ValueError(t("для сканов выполните pip install -r requirements.txt")) from None

    async def work() -> dict[int, str]:
        recognize = _recognizer()
        source = InMemoryRandomAccessStream()
        writer = DataWriter(source)
        writer.write_bytes(path.read_bytes())
        await writer.store_async()
        writer.detach_stream()
        source.seek(0)
        document = await PdfDocument.load_from_stream_async(source)
        result = {}
        for number in pages:
            page = document.get_page(number)
            options = PdfPageRenderOptions()
            options.destination_width = WIDTH
            image = InMemoryRandomAccessStream()
            await page.render_with_options_to_stream_async(image, options)
            decoder = await BitmapDecoder.create_async(image)
            result[number] = await recognize(await decoder.get_software_bitmap_async())
            page.close()
        return result

    return asyncio.run(work())


def _recognizer() -> Callable:
    """Русский движок читает и латиницу, поэтому он первый; затем язык системы и любой другой."""
    from winrt.windows.globalization import Language
    from winrt.windows.media.ocr import OcrEngine

    engine = None
    if OcrEngine.is_language_supported(Language("ru")):
        engine = OcrEngine.try_create_from_language(Language("ru"))
    engine = engine or OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise ValueError(t("в Windows не установлено распознавание текста"))

    async def recognize(bitmap) -> str:
        found = await engine.recognize_async(bitmap)
        return "\n".join(line.text for line in found.lines)

    return recognize


def main(path: str, pages: str) -> None:
    """Тело отдельного процесса: печатает JSON с текстом страниц."""
    i18n.use("ru")  # ошибку переведёт приложение: выбранный язык известен только ему
    try:
        answer = _recognize_pages(Path(path), json.loads(pages))
    except Exception as exc:
        answer = {"error": str(exc) if type(exc) is ValueError else t("не удалось распознать скан")}
    sys.stdout.buffer.write(json.dumps(answer, ensure_ascii=False).encode("utf-8"))
    sys.stdout.flush()
