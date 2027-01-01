"""Текст со сканов: распознавание, встроенное в Windows. Файлы никуда не отправляются.

Работает отдельным процессом: WinRT и Qt вместе падают при выходе, а повреждённый PDF
не должен закрывать приложение.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from core import i18n
from core.i18n import t

MAX_PAGES = 60
WRONG_PASSWORD = 1323  # код ошибки Windows
_running: set[subprocess.Popen] = set()
_closed = threading.Event()
WIDTH = 2000  # точек по ширине страницы: мельче текст теряется, крупнее — медленнее


def _command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--scan"]
    return [sys.executable, "-X", "utf8", str(Path(__file__).parent.parent / "main.py"), "--scan"]


def read_pages(path: Path, pages: list[int]) -> dict[int, str]:
    """Распознаёт страницы PDF с указанными номерами (с нуля), без номеров — все подряд.

    Запускать в фоне.
    """
    pages = pages[:MAX_PAGES]
    try:
        output = _run(path, pages, 30 + 5 * (len(pages) or MAX_PAGES))
        result = json.loads(output.decode("utf-8"))
    except subprocess.TimeoutExpired:
        raise ValueError(t("скан распознаётся слишком долго")) from None
    except (OSError, ValueError):
        raise ValueError(t("не удалось распознать скан")) from None
    if "error" in result:
        raise ValueError(t(result["error"]))
    return {int(number): text for number, text in result.items()}


def _run(path: Path, pages: list[int], timeout: float) -> bytes:
    if _closed.is_set():
        raise OSError
    process = subprocess.Popen(
        [*_command(), str(path), json.dumps(pages)], stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    _running.add(process)
    try:
        return process.communicate(timeout=timeout)[0]
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        _running.discard(process)


def stop() -> None:
    """Программа закрывается. Оставшийся процесс держал бы её файлы и мешал обновлению."""
    _closed.set()
    for process in list(_running):
        process.kill()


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
        try:
            document = await PdfDocument.load_from_stream_async(source)
        except OSError as exc:
            if (exc.winerror or 0) & 0xFFFF == WRONG_PASSWORD:
                raise ValueError(t("PDF защищён паролем")) from None
            raise
        result = {}
        for number in pages or range(min(document.page_count, MAX_PAGES)):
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
