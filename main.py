"""Точка входа, трей, сессии и связь модулей."""
from __future__ import annotations

import sys

if len(sys.argv) == 4 and sys.argv[1] == "--scan":
    # Отдельный процесс для чтения сканов. Qt в нём загружать нельзя, см. core/scan.py.
    from core import scan

    scan.main(sys.argv[2], sys.argv[3])
    sys.exit()

import base64
import json
import logging
import logging.handlers
import re
import tempfile
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from PyQt6.QtCore import QBuffer, QEvent, QIODevice, QLockFile, QObject, QProcess, Qt, QThread, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QCursor, QDesktopServices, QGuiApplication, QIcon, QImage
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon, QWidget

from core import cards, i18n, rag, scan, updates, voice, winapi
from core.audio_listener import AudioListener, local_whisper_available
from core.config import APP_DIR, APP_NAME, BREVITY, DATA_DIR, FROZEN, PROFILE_NAMES, Config, is_local
from core.follow import SpeechFollower, match
from core.history import HistoryStore, export, summary_messages
from core.hotkeys import HotkeyManager
from core.i18n import decimal, plural, t
from core.knowledge import KnowledgeBase, notes, refresh
from core.llm_client import LLMClient, describe_error, fetch_models, has_image, short_name
from core.lookup import Found, Lookup, Needs
from core.sandbox import CodeRunner, Run
from core.scholar_search import PROVIDERS as CATALOGS
from core.scholar_search import Paper
from core.scholar_search import context as papers_context
from core.scholar_search import used as used_papers
from core.screen_watch import ScreenWatcher, monitor_at
from core.web_search import PROVIDERS, Source, context, find_links, used
from ui import theme
from ui.launcher import Launcher
from ui.markdown import runnable
from ui.overlay import Overlay

log = logging.getLogger("overlay")
DIALOG_MESSAGES = 8
MAX_SHOTS = 3
OLD_SHOT = "[более ранний снимок экрана]"
LITE_SIDE, LITE_QUALITY = 1440, 72  # снимок в режиме экономии
CALL_SECONDS = 8.0  # сколько ждать распознавания после клавиши «Я договорил»
VOICE_SILENCE = 0.5  # после какой паузы команда считается законченной
VOICE_STEPS = 3     # на сколько шагов меняют скорость «быстрее» и «медленнее»
FOLLOW_SILENCE, FOLLOW_PHRASE = 0.35, 4.0  # так режем речь, пока суфлёр идёт за голосом
FOLLOW_TAIL = 6.0   # столько секунд прошлая фраза помогает узнать место следующей
EMBED_REST = 60.0   # после сбоя столько секунд ищем по материалам только по словам
EMBED_CHARS = 2000
CLIP_CHARS = 20_000
SEARCHING = -1      # номер запроса, пока ищем в сети: к модели он ещё не ушёл
NO_BRACKETS = {ord("["): "(", ord("]"): ")"}  # иначе скобки ломают ссылку
SPEAKERS = {"system": "Собеседник", "mic": "Я"}


class CaptureGuard(QObject):
    """Скрывает от захвата каждое окно приложения, включая меню, списки и подсказки."""

    failed = pyqtSignal()

    def __init__(self, enabled: bool):
        super().__init__()
        self.enabled = enabled

    def protect(self, widget: QWidget) -> None:
        hwnd = int(widget.winId())
        winapi.disable_animation(hwnd)
        winapi.remove_shadow(hwnd)
        if not winapi.set_capture_hidden(hwnd, self.enabled) and self.enabled:
            self.failed.emit()

    def eventFilter(self, obj, event) -> bool:
        # Show приходит до появления окна на экране, поэтому оно не мелькает в записи.
        if (
            event.type() in (QEvent.Type.Show, QEvent.Type.WinIdChange)
            and isinstance(obj, QWidget)
            and obj.isWindow()
            and (event.type() == QEvent.Type.Show or obj.isVisible())
        ):
            self.protect(obj)
        return False

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        for widget in QApplication.topLevelWidgets():
            if widget.isVisible():
                self.protect(widget)


def app_icon() -> QIcon:
    return QIcon(str(APP_DIR / "assets" / "icon.svg"))


def grab_screen(monitor: str) -> QImage:
    """Снимок выбранного монитора или того, на котором курсор."""
    screens = {s.name(): s for s in QGuiApplication.screens()}
    screen = (
        screens.get(monitor)
        or QGuiApplication.screenAt(QCursor.pos())
        or QGuiApplication.primaryScreen()
    )
    return screen.grabWindow(0).toImage()


def encode_image(image: QImage, max_side: int, quality: int = 88) -> str:
    """Уменьшает и сжимает снимок в data URL. Выполняется в фоне: это десятки миллисекунд."""
    if image.isNull():
        raise RuntimeError(t("Windows не дала сделать снимок экрана"))
    if max(image.width(), image.height()) > max_side:
        image = image.scaled(
            max_side, max_side,
            Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation,
        )
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "JPEG", quality)
    return "data:image/jpeg;base64," + base64.b64encode(bytes(buffer.data())).decode()


def is_secret(mime) -> bool:
    """Менеджеры паролей помечают такие копии, чтобы их никто не запоминал."""
    for name in mime.formats():
        if "ExcludeClipboardContentFromMonitorProcessing" in name or "Clipboard Viewer Ignore" in name:
            return True
        if "CanIncludeInClipboardHistory" in name and not any(bytes(mime.data(name))):
            return True
    return False


@dataclass
class Turn:
    """Один вопрос и ответ на него."""

    kind: str
    shown: str     # что показать в оверлее
    question: str  # что записать в историю
    content: list  # текст и снимки в формате API
    answer: str = ""
    error: str = ""
    model: str = ""
    sent: float = field(default_factory=time.monotonic)
    wait: float = 0  # секунд до первых слов ответа
    query: str = ""  # по каким словам искать в материалах
    role: str = ""  # fast | smart | fallback, пусто — основная модель
    topic: str = ""  # что искать в сети, если поиск включён
    search: bool = False  # искать попросили голосом, даже если поиск выключен
    links: list[str] = field(default_factory=list)  # страницы, которые просят прочитать
    sources: list[Source] = field(default_factory=list)
    pages: str = ""  # прочитанное по ссылкам: нужно и для следующих вопросов
    stage: str = ""  # что происходит до ответа
    problem: str = ""  # почему ответ без поиска или без страницы
    scholar: bool = False  # найти статьи попросили голосом
    papers: list[Paper] = field(default_factory=list)
    fragments: list[str] = field(default_factory=list)  # из каких материалов и сколько взято
    runs: dict[int, Run] = field(default_factory=dict)  # итоги проверки кода по блокам
    auto: bool = False  # снимок сделан сам, пользователь ни о чём не спрашивал
    mixed: int = 0  # сколько фрагментов материалов ушло с вопросом

    def info(self) -> str:
        parts = [t("резервная {0}", self.model) if self.role == "fallback" else self.model]
        if self.wait:
            parts.append(t("первые слова через {0} с", decimal(self.wait)))
        if self.mixed:
            parts.append(t("из файлов: {0}", plural(self.mixed, "фрагмент", "фрагмента", "фрагментов")))
        return "  ·  ".join(parts)


def text_part(text: str) -> dict:
    return {"type": "text", "text": text}


class Controller(QObject):
    crashed = pyqtSignal(str)
    connection_checked = pyqtSignal(object, list, str)
    shot_ready = pyqtSignal(object, str, str, bool)  # разговор, снимок, ошибка, отправить сразу
    auto_shot_ready = pyqtSignal(object, str, object)  # разговор, снимок, с чем сравнивать дальше
    cards_ready = pyqtSignal(str, int, str)  # файл, сколько карточек, ошибка
    knowledge_ready = pyqtSignal(int, object, object)

    def __init__(self, app: QApplication, config: Config | None = None):
        super().__init__()
        self.app = app
        self.config = config or Config()
        self.store = HistoryStore()
        self.guard = CaptureGuard(self.config["ui"]["hide_from_capture"])
        self.guard.failed.connect(self._capture_warning)
        app.installEventFilter(self.guard)

        self.session: dict | None = None
        self.llm = LLMClient(self)
        self.llm.chunk.connect(self._on_chunk)
        self.llm.rerouted.connect(self._on_rerouted)
        self.llm.answered.connect(self._on_answered)
        self.llm.finished.connect(self._on_finished)
        self.llm.failed.connect(self._on_failed)
        self.restart = False
        self.updating = False
        self._language = self.config["ui"]["language"]
        self.request = 0          # номер текущего запроса, 0 — свободны
        self.turns: list[Turn] = []
        self.position = -1        # какой ответ на экране
        self.dialog: list[dict] = []  # реплики для модели, вместе со снимками
        self._talk = object()     # меняется, когда разговор стёрт
        self.shots: list[str] = []    # снимки, которые ждут вопроса
        self.clip = ""            # последний скопированный текст, никуда не отправлен
        self.copied = 0           # какой блок кода копировать следующим
        self.summaries: set[LLMClient] = set()
        self.lookup: Lookup | None = None  # поиск, которого ждёт текущий вопрос
        self.old_lookups: set[Lookup] = set()
        self._waiting: tuple = ()  # кому отправить вопрос после поиска и по каким словам искать

        self.listener: AudioListener | None = None
        self.old_listeners: set[AudioListener] = set()
        self.phrases: deque[tuple[str, str]] = deque(maxlen=5)
        self.unanswered: deque[str] = deque(maxlen=20)  # услышано после последнего ответа
        self.audio_pending = False
        self.voice_on = False     # управление голосом включено
        self.voice: AudioListener | None = None  # свой микрофон, если звук слушает не его
        self._called = 0.0        # до какого времени обращение не нужно

        self.follower: SpeechFollower | None = None
        self.old_followers: set[SpeechFollower] = set()
        self._said: tuple[str, float] = ("", 0.0)  # последняя фраза, пока суфлёр идёт за голосом
        self._fed = ""            # текст, по которому ищут место
        self._voice_audio: dict = {}
        self._closing = False

        self.knowledge = KnowledgeBase()
        self.notes = KnowledgeBase(past=True)  # записи прошлых сессий
        self.indexer: rag.Indexer | None = None
        self.old_indexers: set[rag.Indexer] = set()
        self.embed: dict | None = None  # чем искать по смыслу, когда векторы готовы
        self._embed_wanted: dict | None = None
        self._embed_rest = 0.0
        self._materials_used = self._materials_settings()
        self._knowledge_number = 0
        self.knowledge_ready.connect(self._on_knowledge)
        self.shot_ready.connect(self._on_shot)
        self.auto_shot_ready.connect(self._on_auto_shot)
        self.cards_ready.connect(self._on_cards)
        self.runners: dict[CodeRunner, tuple] = {}  # проверка → вопрос и номер блока
        self.watcher: ScreenWatcher | None = None
        self.old_watchers: set[ScreenWatcher] = set()
        self._watch_used: tuple = ()
        self._card_maker: LLMClient | None = None

        self._build_overlay()
        self._build_launcher()
        self._build_tray()
        self.updater = updates.Updater(lambda: self.config["auto_update"], self)
        self.updater.status.connect(self.launcher.customize.show_update)
        self.updater.ready.connect(self.launcher.offer_update)
        self.launcher.customize.update_check_requested.connect(self.updater.check)
        self.launcher.update_requested.connect(self.install_update)
        self.hotkeys: HotkeyManager | None = None
        self._sound_used = self._sound_settings()
        self._checked: tuple | None = None   # настройки, для которых связь проверена
        self.connection_checked.connect(self._on_connection)
        self.crashed.connect(self.report)
        app.screenAdded.connect(self._sync_watch)
        app.screenRemoved.connect(self._sync_watch)
        self.clipboard = app.clipboard()
        self.clipboard.dataChanged.connect(self._on_clipboard)
        app.aboutToQuit.connect(self.shutdown)

    def _build_overlay(self) -> None:
        self.overlay = Overlay(self.config["ui"])
        self.overlay.asked.connect(self.ask_text)
        self.overlay.clear_requested.connect(self.clear)
        self.overlay.settings_requested.connect(self.open_launcher)
        self.overlay.listen_requested.connect(self.toggle_listening)
        self.overlay.click_through_requested.connect(self.toggle_click_through)
        self.overlay.answer_heard_requested.connect(self.answer_heard_now)
        self.overlay.brevity_selected.connect(self.select_brevity)
        self.overlay.screenshot_requested.connect(self.ask_screenshot)
        self.overlay.add_screenshot_requested.connect(self.add_screenshot)
        self.overlay.shown.connect(self._on_overlay_shown)
        self.overlay.watch_requested.connect(self.toggle_watch)
        self.overlay.cards_requested.connect(lambda: self.make_cards(self.session))
        self.overlay.run_requested.connect(self.run_code)
        self.overlay.fix_requested.connect(self.fix_code)
        self.overlay.set_keys(self.config["hotkeys"])
        self.overlay.clipboard_requested.connect(self.ask_clipboard)
        self.overlay.stop_requested.connect(self.stop_answer)
        self.overlay.retry_requested.connect(self.retry)
        self.overlay.copy_requested.connect(self._copy)
        self.overlay.turn_reached.connect(self._on_reached)
        self.overlay.smart_toggled.connect(self._on_smart)
        self.overlay.voice_requested.connect(self.toggle_voice)
        self.overlay.web_toggled.connect(self._on_web)
        self.overlay.scholar_toggled.connect(self._on_scholar)
        self.overlay.follow_requested.connect(self.toggle_follow)
        self.overlay.prompter_switched.connect(self._sync_voice)
        self.overlay.prompter_moved.connect(self._on_prompter_moved)
        self.overlay.set_brevity(self.config["brevity"])
        self._show_next_model()

    def _build_launcher(self) -> None:
        self.launcher = Launcher(self.config, self.store)
        self.launcher.quit_requested.connect(self.app.quit)
        self.launcher.home_shown.connect(self.refresh_status)
        home = self.launcher.home
        home.start_requested.connect(self.start_session)
        home.end_requested.connect(self.end_session)
        home.prompt_changed.connect(self.set_prompt)
        home.brevity_selected.connect(self.select_brevity)
        home.language_selected.connect(self.select_language)
        home.files_changed.connect(self.set_files)
        home.starter_changed.connect(self.launcher.customize.set_starter)
        self.launcher.history.cards_requested.connect(self.make_cards)
        customize = self.launcher.customize
        customize.changed.connect(self.apply_settings)
        customize.opacity_changed.connect(self.set_opacity)
        self.overlay.opacity_requested.connect(self.set_opacity)
        self.overlay.prompter_mode_requested.connect(self.toggle_prompter_mode)
        self.set_opacity(self.config["ui"]["opacity"])
        customize.recording.connect(self._on_recording)

    def _build_tray(self) -> None:
        self.menu = QMenu()
        self.menu.setStyleSheet(theme.menu_qss())
        self.menu.addAction(t("Открыть {0}", APP_NAME), self.open_launcher)
        self.menu.addAction(t("Показать / Скрыть"), self.toggle_visible)
        self.menu.addSeparator()
        # Эти пункты относятся к оверлею и нужны только во время сессии.
        self.session_actions = [
            self.menu.addAction(t("Клики сквозь окно"), self.toggle_click_through),
            self.menu.addAction(t("Маскировка"), self.toggle_masked),
            self.menu.addAction(t("Завершить сессию"), self.end_session),
        ]
        self.menu.addSeparator()
        self.menu.addAction(t("Выход"), self.app.quit)
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(APP_NAME)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._tray_clicked)
        self.tray.show()
        self._sync_session()

    def start(self) -> None:
        self._start_hotkeys()
        self.load_knowledge()
        self.launcher.present()
        if updates.installed():
            waiting = updates.pending()
            if waiting:  # прошлая установка сорвалась или автообновление выключено
                self.launcher.offer_update(waiting["version"])
            self.updater.start()
        if self.config.load_error:
            self.report(self.config.load_error)

    def report(self, text: str) -> None:
        """Показывает сообщение там, где сейчас работает пользователь."""
        if self.session and self.overlay.isVisible():
            self.overlay.show_error(text)
        else:
            self.launcher.show_notice(text)

    def _tray_clicked(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_visible()

    def _capture_warning(self) -> None:
        self.report(
            t("Windows не скрыла окно от записи экрана: его могут видеть другие. "
            "Нужна Windows 10 версии 2004 или новее.")
        )

    # --- сессия ------------------------------------------------------------

    def start_session(self) -> None:
        """Начинает сессию или возвращается к той, что уже идёт."""
        self.launcher.home.flush()
        fresh = self.session is None
        if fresh:
            self.session = self.store.new_session(self.config.llm["model"])
            self.clear()
            self.overlay.set_smart(False)
            self.overlay.set_web(self.config["web"]["enabled"])
            self.overlay.set_scholar(self.config["scholar"]["enabled"])
            self.launcher.offer("")
            if self.config["materials"]["past_sessions"]:
                self.load_knowledge()  # могла появиться запись прошлой сессии
            self._show_next_model()
            self._sync_session()
        self.launcher.hide()
        self.overlay.show()
        self.overlay.raise_()
        if fresh and self.config["ui"]["prompter_on_start"] and not self.overlay.prompting:
            self.overlay.toggle_prompter()
        if fresh and self.config["audio"]["listen_on_start"] and not self._sound_problem():
            self.start_listening()
        if fresh and self.config["voice"]["with_session"]:
            self.start_voice()
        if fresh and self.config["screen"]["auto"]:
            self.toggle_watch()

    def end_session(self) -> None:
        if not self.session:
            return
        session, self.session = self.session, None
        self.overlay.set_watching(False)
        self._sync_watch()
        self.stop_voice()
        self.stop_listening()
        self.clear()
        if self.overlay.click_through:
            self.overlay.set_click_through(False)
        if self.overlay.prompting:
            self.overlay.toggle_prompter()
        self.overlay.hide()
        self._sync_session()
        self.launcher.open("home")
        self.launcher.present()
        self._export(session)
        if session["items"] and not self._card_maker and not self.config.llm_problem():
            self.launcher.offer(
                t("Сделать из этой сессии карточки для запоминания? Это один запрос к модели."),
                t("Экспорт в Anki (.csv)"), lambda: self.make_cards(session),
            )

    def _export(self, session: dict, summary: bool = True) -> None:
        """Пишет запись сессии в .md сразу, а итог дописывает, когда он готов."""
        if not self.config["save_history"] or not (session["items"] or session["transcript"]):
            return
        error = self.store.save(session)  # здесь же сохраняется расшифровка без ответов
        path = None
        if self.config["auto_export"] and not error:
            try:
                path = export(session, self.config.export_dir())
            except OSError as exc:
                error = t("Не удалось сохранить файл сессии: {0}", exc)
        if error:
            self.launcher.show_notice(error)
            return
        enough = len(session["items"]) + len(session["transcript"]) > 1
        if not (summary and self.config["auto_summary"] and enough) or self.config.llm_problem():
            if path:
                self.launcher.show_notice(t("Запись сессии: {0}", path))
            return
        saved = t("Запись сессии: {0}. ", path) if path else ""
        self.launcher.show_notice(t("{0}Готовлю итог…", saved))
        client, parts = LLMClient(self), []

        def done(note: str) -> None:
            self.summaries.discard(client)
            client.deleteLater()
            if not self.session:
                self.launcher.show_notice(note)

        def finished(_rid: int) -> None:
            session["summary"] = "".join(parts).strip()
            problem = ""
            if (self.store.folder / f"{session['id']}.json").exists():  # могли удалить вручную
                problem = self.store.save(session)
            try:
                if path:
                    export(session, path.parent)
            except OSError as exc:
                problem = t("Не удалось дописать итог: {0}", exc)
            done(problem or t("{0}Итог добавлен.", saved))

        client.chunk.connect(lambda _rid, text: parts.append(text))
        client.rerouted.connect(lambda *_: parts.clear())
        client.finished.connect(finished)
        client.failed.connect(
            lambda _rid, text: done(t("{0}Итог не получен: {1}", saved, text.splitlines()[0]))
        )
        self.summaries.add(client)
        client.ask(self.config.routes(), summary_messages(session), *self._limits())

    def _sync_session(self) -> None:
        active = self.session is not None
        self.launcher.home.set_active(active)
        for action in self.session_actions:
            action.setEnabled(active)

    def open_launcher(self) -> None:
        self.launcher.present()

    def toggle_visible(self) -> None:
        """Прячет всё сразу. Возвращает оверлей, а вне сессии — главное окно."""
        if self.overlay.isVisible() or self.launcher.isVisible():
            self.launcher.hide()
            self.overlay.hide()
        elif self.session:
            self.overlay.show()
            self.overlay.raise_()
        else:
            self.launcher.present()

    # --- настройки ---------------------------------------------------------

    def _save(self) -> None:
        error = self.config.save()
        if error:
            self.report(error)

    def _sound_settings(self) -> tuple:
        return (json.dumps(self.config["audio"], sort_keys=True), self.config.stt_key())

    def install_update(self) -> None:
        if self.session:
            self.launcher.show_notice(t("Завершите сессию, чтобы обновить программу."))
            return
        self.updating = True
        self.app.quit()

    def _relaunch(self) -> None:
        """Язык меняется перезапуском: так все окна собираются заново."""
        self.restart = True
        self.app.quit()

    def apply_settings(self) -> None:
        if not self.request:
            self._show_next_model()
        self.overlay.apply_ui()
        self.overlay.set_keys(self.config["hotkeys"])
        self.guard.set_enabled(self.config["ui"]["hide_from_capture"])
        self.launcher.home.refresh()
        if not self.config["clipboard_watch"]:
            self.clip = ""
        self._show_attached()
        self._save()
        if self.config["ui"]["language"] != self._language:
            self._language = self.config["ui"]["language"]
            if not self.session:
                self._relaunch()
                return
            self.launcher.show_notice(t("Язык сменится после перезапуска программы."))
        if self._sound_settings() != self._sound_used:
            self._sound_used = self._sound_settings()
            if self.listener:  # новые параметры звука вступают в силу сразу
                self.stop_listening()
                self.start_listening()
            self._sync_voice(restart=True)
        else:
            self._sync_voice()
        if self._materials_settings() != self._materials_used:
            self._materials_used = self._materials_settings()
            self.load_knowledge()
        self._sync_watch()

    def set_prompt(self, text: str) -> None:
        self.config["system_prompt"] = text
        self._save()

    def select_brevity(self, value: str) -> None:
        self.config["brevity"] = value
        self.overlay.set_brevity(value)
        self.launcher.home.brevity.select(value)
        self._save()

    def select_language(self, code: str) -> None:
        self.config["audio"]["language"] = code
        self.apply_settings()

    def set_files(self, paths: list) -> None:
        self.config["files"] = paths
        self._save()
        self.load_knowledge()

    def load_knowledge(self) -> None:
        self._knowledge_number += 1
        number, paths = self._knowledge_number, list(self.config["files"])
        known = {d.path: d for d in self.knowledge.documents if not d.error}
        past = {d.path: d for d in self.notes.documents}
        folder = self.config.export_dir() if self.config["materials"]["past_sessions"] else None
        self.launcher.home.show_files(list(known.values()))

        def work():
            def read(names, before: dict):
                for name in names:
                    if number != self._knowledge_number:
                        return  # список уже другой: его читает следующий поток
                    yield refresh(name, before.get(name))

            base = KnowledgeBase(list(read(paths, known)))
            used_here = {Path(p) for p in paths}
            earlier = KnowledgeBase([
                d for d in read(notes(folder) if folder else (), past)
                if not d.error and Path(d.path) not in used_here
            ], past=True)
            try:
                self.knowledge_ready.emit(number, base, earlier)
            except RuntimeError:
                pass  # приложение закрывается

        threading.Thread(target=work, daemon=True).start()

    def _on_knowledge(self, number: int, base: KnowledgeBase, earlier: KnowledgeBase) -> None:
        if number == self._knowledge_number:
            self.knowledge, self.notes = base, earlier
            self.launcher.home.show_files(base.documents)
            self._show_attached()
            self._index()

    # --- поиск по смыслу ---------------------------------------------------

    def _materials_settings(self) -> tuple:
        folder = str(self.config.export_dir()) if self.config["materials"]["past_sessions"] else ""
        return json.dumps(self.config["materials"], sort_keys=True), str(self.config.embed_route()), folder

    def _index(self) -> None:
        """Считает векторы материалов в фоне. Пока их нет, поиск идёт по словам."""
        if self.indexer:
            self.indexer.cancel()
            self.old_indexers.add(self.indexer)  # держим ссылку, пока поток не завершится
            self.indexer = None
        wanted = self.config.embed_route()
        documents = [
            d for base in (self.knowledge, self.notes) if not base.whole
            for d in base.documents if d.chunks
        ]
        if wanted != self._embed_wanted:  # векторы разных моделей сравнивать нельзя
            self._embed_wanted, self.embed, self._embed_rest = wanted, None, 0.0
            for document in self.knowledge.documents + self.notes.documents:
                document.vectors = None
        show = self.launcher.customize.show_materials
        if not wanted:
            on = self.config["materials"]["semantic"]
            show(t("У этого провайдера не указан адрес или ключ.") if on else "")
            return
        if not documents:
            show(
                t("Материалы небольшие и уходят целиком: искать в них не нужно.")
                if self.knowledge else t("Пока искать негде: добавьте файлы на главной странице.")
            )
            return
        # Модель, найденную автоматически, не меняем, пока не поменяют настройку.
        self.indexer = rag.Indexer(documents, self.embed or wanted, self)
        self.indexer.progress.connect(self._on_index_progress)
        self.indexer.done.connect(self._on_indexed)
        self.indexer.finished.connect(self._on_indexer_finished)
        self.indexer.start()

    def _on_index_progress(self, ready: int, total: int) -> None:
        if self.sender() is self.indexer:
            self.launcher.customize.show_materials(t("Готовлю материалы: {0} из {1}…", ready, total))

    def _on_indexed(self, route: dict, ready: int, error: str) -> None:
        if self.sender() is not self.indexer:
            return
        if ready:
            self.embed = route
        if error:
            text = t("Поиск по смыслу: {0}. Остальное ищется по словам.", error)
        else:
            text = t("Готово, фрагментов: {0}. Модель: {1}.", ready, short_name(route["model"]))
        self.launcher.customize.show_materials(text)

    def _on_indexer_finished(self) -> None:
        indexer = self.sender()
        self.old_indexers.discard(indexer)
        if indexer is self.indexer:
            self.indexer = None
        indexer.deleteLater()

    def refresh_status(self) -> None:
        """Состояние подключений на главной. Связь проверяется через GET /models."""
        home = self.launcher.home
        problem = self._sound_problem()
        home.sound.set_state(problem or t("Готов"), "warning" if problem else "listening")
        llm = self.config.routes()[0]
        if not llm["base_url"].strip():
            home.show_step(t("Остался один шаг: укажите адрес сервиса."), t("Указать адрес"))
        elif not llm["api_key"] and not is_local(llm["base_url"]):
            home.show_step(t("Остался один шаг: добавьте API-ключ."), t("Добавить ключ"))
        elif not llm["model"]:
            home.show_step(t("Остался один шаг: выберите модель."), t("Выбрать модель"))
        else:
            home.show_step("")
        spares = len(self.config.routes()) - 1
        current = (llm["provider"], llm["base_url"], llm["api_key"], llm["model"], spares)
        if not llm["base_url"].strip() or (not llm["api_key"] and not is_local(llm["base_url"])):
            self._checked = None
            what = t("ключ не добавлен") if llm["base_url"].strip() else t("не указан Base URL")
            home.model.set_state(f"{current[0]}: {what}", "warning")
            return
        if current == self._checked:
            return
        self._checked = current
        home.model.set_state(t("Проверяю подключение…"), "border-input")

        def work():
            models, error = [], ""
            try:
                models = fetch_models(llm["base_url"], llm["api_key"])
            except Exception as exc:
                error = describe_error(exc)
            try:
                self.connection_checked.emit(current, models, error)
            except RuntimeError:
                pass  # приложение закрывается

        threading.Thread(target=work, daemon=True).start()

    def _on_connection(self, current: tuple, models: list, error: str) -> None:
        if current != self._checked:
            return  # настройки успели поменять
        status = self.launcher.home.model
        provider, model, spares = current[0], current[3], current[4]
        if error:
            self._checked = None  # при следующем открытии проверим снова
            status.set_state(error.splitlines()[0], "danger")
        elif not model:
            status.set_state(t("{0}: выберите модель", provider), "warning")
        elif models and model.removeprefix("models/") not in models:
            status.set_state(t("{0}: нет в списке провайдера", model), "warning")
        else:
            status.set_state(
                f"{model} · {t('есть резерв') if spares else t('подключено')}", "listening"
            )

    def _sound_problem(self) -> str:
        audio = self.config["audio"]
        if audio["mode"] == "local":
            return "" if local_whisper_available() else t("Не установлен faster-whisper")
        if not audio["stt_model"]:
            return t("Не выбрана модель речи")
        if not self.config.stt_key() and not is_local(audio["stt_base_url"]):
            return t("Не добавлен ключ")
        return ""

    # --- горячие клавиши ---------------------------------------------------

    def _start_hotkeys(self) -> None:
        self.hotkeys = HotkeyManager(self.config["hotkeys"], self, self.overlay.isVisible())
        self.hotkeys.pressed.connect(self.on_hotkey)
        self.hotkeys.problem.connect(self._on_hotkey_problem)
        self.hotkeys.start()

    def _stop_hotkeys(self) -> None:
        if self.hotkeys:
            self.hotkeys.stop()
            self.hotkeys.deleteLater()
            self.hotkeys = None

    def _on_hotkey_problem(self, text: str) -> None:
        text = text.replace("\n\n- ", " ").replace("\n- ", "; ")
        if self.launcher.isVisible():
            self.launcher.show_notice(text)
        else:
            self.report(text)

    def _on_overlay_shown(self, visible: bool) -> None:
        if self.hotkeys:
            self.hotkeys.set_window(visible)
        self._sync_watch()

    def _on_recording(self, active: bool) -> None:
        # Пока записывается новое сочетание, старые не должны срабатывать.
        self._stop_hotkeys()
        if not active:
            self.launcher.show_notice("")
            self._start_hotkeys()

    def on_hotkey(self, action: str) -> None:
        anytime = {
            "toggle": self.toggle_visible,
            "screenshot": self.ask_screenshot,
            "add_screenshot": self.add_screenshot,
            "ask_clipboard": self.ask_clipboard,
            "listen": self.toggle_listening,
            "voice": self.toggle_voice,
            "voice_done": self.finish_phrase,
            "opacity_up": lambda: self.set_opacity(self.config["ui"]["opacity"] + 5),
            "opacity_down": lambda: self.set_opacity(self.config["ui"]["opacity"] - 5),
        }
        in_session = {
            "focus_input": self.overlay.focus_input,
            "web": self.overlay.toggle_web,
            "scholar": self.overlay.toggle_scholar,
            "prompter_follow": self.toggle_follow,
            "prompter_profile": self.next_profile,
            "click_through": self.toggle_click_through,
            "expand": self.overlay.toggle_size,
            "prompter": self.toggle_prompter,
            "prompter_pause": self.pause_prompter,
            "previous": lambda: self._step(-1),
            "next": lambda: self._step(1),
            "scroll_up": lambda: self.overlay.scroll(-1),
            "scroll_down": lambda: self.overlay.scroll(1),
            "copy_code": self.copy_code,
            "move_left": lambda: self.overlay.nudge(-60, 0),
            "move_right": lambda: self.overlay.nudge(60, 0),
            "move_up": lambda: self.overlay.nudge(0, -60),
            "move_down": lambda: self.overlay.nudge(0, 60),
            "wipe": self.wipe,
        }
        run = anytime.get(action) or (in_session.get(action) if self.session else None)
        if run:
            run()

    def set_opacity(self, percent: int) -> None:
        """Одна прозрачность на оба окна, откуда бы её ни меняли."""
        self.overlay.set_opacity(percent)
        percent = self.config["ui"]["opacity"]
        self.launcher.set_opacity(percent)
        self.launcher.customize.sync()
        if self.overlay.isVisible():
            self.overlay.notice(t("Прозрачность {0}%", 100 - percent))

    def toggle_click_through(self) -> None:
        if not self.session:
            return
        enabled = not self.overlay.click_through
        self.overlay.set_click_through(enabled)
        if enabled:
            key = self.config["hotkeys"]["click_through"]
            self.overlay.notice(t("Клики проходят сквозь окно. Вернуть: {0}", key), 3000)

    def toggle_masked(self) -> None:
        self.config["ui"]["masked"] = not self.config["ui"]["masked"]
        self.overlay.apply_ui()

    def toggle_prompter_mode(self) -> None:
        ui = self.config["ui"]
        ui["prompter_mode"] = "scroll" if ui["prompter_mode"] == "phrases" else "phrases"
        self.overlay.apply_ui()
        self.launcher.customize.sync()

    def next_profile(self) -> None:
        ui = self.config["ui"]
        self.config.use_profile((ui["prompter_profile"] + 1) % len(PROFILE_NAMES))
        self.overlay.apply_ui()
        self.launcher.customize.sync()
        self._save()
        self.overlay.notice(self.config.profile_name(ui["prompter_profile"]), 2500)

    def _on_prompter_moved(self) -> None:
        self.config.store_profile()
        self.launcher.customize.sync()

    def toggle_follow(self) -> None:
        """Прокрутка суфлёра за голосом. Микрофон для неё работает, только пока суфлёр открыт."""
        ui = self.config["ui"]
        problem = "" if ui["prompter_follow"] else self._sound_problem()
        if problem:
            self.overlay.notice(t("Голос: {0}. Откройте «Настройка» → «Звук и голос».", problem), 4000)
            return
        ui["prompter_follow"] = not ui["prompter_follow"]
        self.launcher.customize.sync()
        self._sync_voice()
        self._save()
        self.overlay.notice(
            t("Суфлёр следит за голосом") if ui["prompter_follow"]
            else t("Суфлёр не следит за голосом"), 2500,
        )

    def clear(self) -> None:
        """Новый разговор: модель забывает прошлые вопросы, история на диске остаётся."""
        self._cancel_request()
        self.request = 0
        self.audio_pending = False
        for runner in self.runners:  # показать итог проверки уже негде
            runner.cancel()
        self._talk = object()  # снимок, который ещё сжимается, в новый разговор не попадёт
        self.turns.clear()
        self.position = -1
        self.dialog.clear()
        self.shots.clear()
        self.clip = ""
        self.phrases.clear()
        self.unanswered.clear()
        self.overlay.set_live("")
        self.overlay.reset()
        self._show_attached()

    def wipe(self) -> None:
        self.clear()
        self.overlay.hide()
        self.launcher.hide()

    # --- прошлые ответы и копирование ----------------------------------------

    def _show_turn(self) -> None:
        self.copied = 0
        self.overlay.go_to(self.position)
        self.overlay.set_position(self._position_text())

    def _on_reached(self, index: int) -> None:
        """Пользователь долистал до ответа колесом: клавиши продолжат отсюда."""
        if index != self.position and index < len(self.turns):
            self.position, self.copied = index, 0
            self.overlay.set_position(self._position_text())

    def _copy(self, text: str, message: str) -> None:
        self.clipboard.setText(text)
        self.overlay.notice(message)

    def _position_text(self) -> str:
        """Номер ответа и сколько его пришлось ждать."""
        turn, total = self.turns[self.position], len(self.turns)
        parts = [f"{self.position + 1}/{total}"] if total > 1 else []
        if turn.wait:
            parts.insert(0, t("ответ через {0} с", decimal(turn.wait)))
        if turn.mixed:
            parts.append(t("из файлов: {0}", plural(turn.mixed, "фрагмент", "фрагмента", "фрагментов")))
        return "  ·  ".join(parts)

    def browse(self, step: int) -> None:
        target = self.position + step
        if 0 <= target < len(self.turns):
            self.position = target
            self._show_turn()

    def _step(self, step: int) -> None:
        """Те же клавиши листают ответы в окне и меняют скорость суфлёра."""
        if self.overlay.prompting:
            self.overlay.prompter.change_speed(step)
        else:
            self.browse(step)

    def toggle_prompter(self) -> None:
        self.overlay.show()  # полоска нужна на экране, даже если окно спрятали
        self.overlay.toggle_prompter()

    def pause_prompter(self) -> None:
        if self.overlay.prompting:
            self.overlay.prompter.toggle_pause()

    def _on_latest(self) -> bool:
        return self.position == len(self.turns) - 1

    def copy_code(self) -> None:
        """Копирует блоки кода по очереди; если кода нет — весь ответ."""
        blocks = self.overlay.code_blocks()
        if blocks:
            index = self.copied % len(blocks)
            self.copied += 1
            which = t(" {0} из {1}", index + 1, len(blocks)) if len(blocks) > 1 else ""
            self._copy(blocks[index], t("Код{0} скопирован", which))
        elif self.overlay.current_answer():
            self._copy(self.overlay.current_answer(), t("Ответ скопирован"))

    # --- вложения: снимки и буфер обмена ---------------------------------------

    def _show_attached(self) -> None:
        parts = []
        if self.shots:
            parts.append(plural(len(self.shots), "снимок", "снимка", "снимков"))
        if self.clip:
            parts.append(t("буфер"))
        ready = sum(1 for d in self.knowledge.documents if not d.error)
        if ready:
            parts.append(plural(ready, "файл", "файла", "файлов"))
        if self.notes:
            parts.append(t("прошлые сессии"))
        self.overlay.set_attached(" · ".join(parts))

    def _on_clipboard(self) -> None:
        if not self.session or not self.config["clipboard_watch"]:
            return
        if self.clipboard.ownsClipboard():
            return  # это скопировали мы сами
        self.clip = self._read_clipboard()
        self._show_attached()

    def _read_clipboard(self) -> str:
        mime = self.clipboard.mimeData()
        if mime is None or not mime.hasText() or is_secret(mime):
            return ""
        return mime.text().strip()[:CLIP_CHARS]

    def ask_clipboard(self) -> None:
        if not self.session:
            self.start_session()
        text = self.clip or self._read_clipboard()
        if not text:
            self.overlay.notice(t("В буфере обмена нет текста"), 2500)
            return
        self.clip = ""
        content = [text_part(f"Разбери скопированный текст или код и ответь по сути:\n\n{text}")]
        self._send(content, "Буфер", text, text, text, links=self._links(text))

    def _capture(self, send: bool) -> None:
        if not self.session:
            self.start_session()
        talk = self._talk
        self._encode(lambda url, error: self.shot_ready.emit(talk, url, error, send))

    def _encode(self, ready) -> None:
        """Снимает экран и сжимает снимок в фоне. ready(снимок, ошибка) зовётся из того же фона."""
        settings = self.config["screen"]
        image, side, quality = grab_screen(settings["monitor"]), settings["max_side"], 88
        if self.config["ui"]["low_end"]:
            side, quality = min(side, LITE_SIDE), LITE_QUALITY

        def work():
            url = error = ""
            try:
                url = encode_image(image, side, quality)
            except Exception as exc:
                error = t("Скриншот не получен: {0}", exc)
            try:
                ready(url, error)
            except RuntimeError:
                pass  # приложение закрывается

        threading.Thread(target=work, daemon=True).start()

    def add_screenshot(self) -> None:
        self._capture(send=False)

    def ask_screenshot(self) -> None:
        self._capture(send=True)

    def _on_shot(self, talk, url: str, error: str, send: bool) -> None:
        if talk is not self._talk or not self.session:
            return
        if error:
            self.overlay.show_error(error)
            return
        self.shots = [*self.shots, url][-MAX_SHOTS:]
        if send:
            many = len(self.shots) > 1
            text = (
                "Скриншоты моего экрана по порядку, это одна задача." if many
                else "Скриншот моего экрана."
            )
            shown = plural(len(self.shots), "снимок", "снимка", "снимков")
            self._send([text_part(text)], "Экран", shown, t("Снимок экрана"), "")
        else:
            self._show_attached()
            self.overlay.notice(t("Снимков: {0}. Добавьте ещё или задайте вопрос", len(self.shots)), 2500)

    # --- снимок при изменении экрана -----------------------------------------

    def toggle_watch(self) -> None:
        if not self.session:
            return
        on = not self.overlay.watching
        if on and not winapi.is_capture_hidden(int(self.overlay.winId())):
            # Иначе программа снимала бы свои же ответы и отвечала на них без конца.
            self.overlay.notice(t("Авто-снимок работает, только пока окна скрыты от записи экрана"), 5000)
            return
        self.overlay.set_watching(on)
        self._sync_watch()
        self.overlay.notice(
            t("Экран снимается сам, когда меняется") if on else t("Авто-снимок выключен"), 2500
        )

    def _sync_watch(self, *_args) -> None:
        """Поток живёт, только пока режим включён и окно на экране."""
        screen = self.config["screen"]
        if self.overlay.watching and not self.config["ui"]["hide_from_capture"]:
            self.overlay.set_watching(False)
        needed = bool(
            self.overlay.watching and self.session and not self._closing and self.overlay.isVisible()
        )
        area = None
        for found in QGuiApplication.screens():
            if screen["monitor"] and found.name() == screen["monitor"]:
                corner = found.geometry().topLeft()  # угол монитора Qt не масштабирует
                area = monitor_at(corner.x(), corner.y())
        used = (area, screen["auto_interval"], screen["auto_cooldown"], screen["auto_level"])
        if self.watcher and (not needed or used != self._watch_used):
            self.watcher.stop()
            self.old_watchers.add(self.watcher)  # держим ссылку, пока поток не завершится
            self.watcher = None
        if needed and not self.watcher:
            self._watch_used = used
            self.watcher = ScreenWatcher(*used, self)
            self.watcher.changed.connect(self._on_screen_changed)
            self.watcher.finished.connect(self._on_watcher_finished)
            self.watcher.start(QThread.Priority.LowPriority)

    def _on_watcher_finished(self) -> None:
        watcher = self.sender()
        self.old_watchers.discard(watcher)
        if watcher is self.watcher:
            self.watcher = None
        watcher.deleteLater()

    def _auto_waits(self) -> bool:
        """Ответ, который ещё пишется, и начатый вопрос важнее. Слежение сообщит снова."""
        return bool(self.request or self.shots)

    def _on_screen_changed(self, frame: bytes) -> None:
        if self.sender() is self.watcher and self.session and not self._auto_waits():
            talk, watcher = self._talk, self.watcher

            def ready(url: str, _error: str) -> None:
                self.auto_shot_ready.emit(talk, url, (watcher, frame))

            self._encode(ready)

    def _on_auto_shot(self, talk, url: str, source: tuple) -> None:
        watcher, frame = source
        if not url or talk is not self._talk or watcher is not self.watcher or self._auto_waits():
            return
        if self.config.llm_problem("smart"):
            self.toggle_watch()  # без модели снимать незачем, а причину покажет _send
        watcher.accept(frame)
        content = [
            text_part(
                "Экран изменился, вот новый скриншот. Ответь на вопрос или реши задачу на нём. "
                "Если их нет, одной фразой скажи, что на экране."
            ),
            {"type": "image_url", "image_url": {"url": url}},
        ]
        self._send(content, "Экран", plural(1, "снимок", "снимка", "снимков"), t("Снимок экрана"), "", auto=True)

    # --- проверка кода -------------------------------------------------------

    def run_code(self, turn: Turn, number: int) -> None:
        """Запускает блок кода из ответа в отдельном процессе с пониженными правами."""
        language, code = runnable(turn.answer).get(number, ("", ""))
        if not language or number in turn.runs and turn.runs[number].state == "running":
            return
        turn.runs[number] = Run()
        runner = CodeRunner(language, code, self)
        self.runners[runner] = (turn, number)
        runner.done.connect(self._on_run)
        runner.finished.connect(self._on_runner_finished)
        runner.start()
        self.overlay.show_run(turn)

    def _on_run(self, run: Run) -> None:
        turn, number = self.runners[self.sender()]
        turn.runs[number] = run
        self.overlay.show_run(turn)

    def _on_runner_finished(self) -> None:
        runner = self.sender()
        self.runners.pop(runner, None)
        runner.deleteLater()

    def fix_code(self, turn: Turn, number: int) -> None:
        run, found = turn.runs.get(number), runnable(turn.answer).get(number)
        if not run or run.state != "error" or not found:
            return
        shown = t("Почини код: {0}", run.error)
        if self.request and self.turns[-1].shown == shown:
            return  # двойной щелчок
        language, code = found
        name = "python" if language == "python" else "javascript"
        fence = "`" * max(3, 1 + max(map(len, re.findall("`+", code)), default=0))
        text = (
            f"Этот код при запуске завершился ошибкой. Исправь его и пришли целиком.\n\n"
            f"{fence}{name}\n{code.rstrip()}\n{fence}\n\nОшибка:\n```\n{run.details or run.error}\n```"
        )
        self._send([text_part(text)], "Вопрос", shown, shown, "", topic=run.error)

    # --- карточки для запоминания ----------------------------------------------

    def make_cards(self, session: dict | None) -> None:
        """Один запрос к модели, из ответа — файл .csv в папке сессий."""
        if not session or self._card_maker:
            return
        problem = self.config.llm_problem()
        if session is self.session and not session["items"]:  # история выключена: берём с экрана
            session = {**session, "items": [
                {"time": session["started"], "kind": x.kind, "question": x.question, "answer": x.answer,
                 "model": x.model} for x in self.turns if x.answer
            ]}
        if problem or not (session["items"] or session["transcript"]):
            self._tell_cards(problem or t("В этой сессии пока нет ответов."))
            return
        client, parts = LLMClient(self), []
        self._card_maker = client
        folder = self.config.export_dir()

        def finished(_rid: int) -> None:
            def work():
                path, count, error = "", 0, ""
                try:
                    found = cards.parse("".join(parts))
                    count = len(found)
                    if found:
                        path = str(cards.save(found, folder))
                except Exception as exc:  # иначе кнопка осталась бы выключенной
                    error = t("Не удалось сохранить файл: {0}", exc)
                try:
                    self.cards_ready.emit(path, count, error)
                except RuntimeError:
                    pass  # приложение закрывается

            threading.Thread(target=work, daemon=True).start()

        client.chunk.connect(lambda _rid, text: parts.append(text))
        client.rerouted.connect(lambda *_: parts.clear())
        client.finished.connect(finished)
        client.failed.connect(lambda _rid, text: self._on_cards("", 0, text.splitlines()[0]))
        self._tell_cards(t("Готовлю карточки…"), stays=True)
        self.launcher.history.cards.setEnabled(False)
        client.ask(self.config.routes(), cards.messages(session), *self._limits())

    def _tell_cards(self, text: str, button: str = "", action=None, stays: bool = False) -> None:
        self.launcher.offer(text, button, action, stays)
        if self.session and self.overlay.isVisible():
            self.overlay.notice(text, 5000)

    def _on_cards(self, path: str, count: int, error: str) -> None:
        if self._card_maker:
            self._card_maker.deleteLater()
            self._card_maker = None
        self.launcher.history.cards.setEnabled(True)
        if error:
            self._tell_cards(t("Карточки не готовы: {0}", error))
        elif not path:
            self._tell_cards(t("Модель не нашла, что запоминать в этой сессии."))
        else:
            made = plural(count, "карточка", "карточки", "карточек")
            self._tell_cards(
                t("Готово, {0}: {1}", made, Path(path).name), t("Открыть папку"),
                lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent))),
            )

    # --- запросы к модели --------------------------------------------------

    def _task(self, kind: str, content: list) -> str:
        """Какая модель нужна: smart для снимков и по кнопке, fast для остального."""
        if self.overlay.smart or self.shots or has_image(content):
            return "smart"
        # Уточнение к недавнему снимку: отвечать должен тот, кто его видит.
        if kind == "Вопрос" and any(has_image(turn.content) for turn in self.turns[-3:]):
            return "smart"
        return "fast"

    def _show_next_model(self) -> None:
        """До первого ответа в статус-баре стоит модель, которой уйдёт вопрос."""
        self.overlay.set_routing(self.config["routing"]["enabled"])
        if not self.turns:
            route = self._next_route()
            self.overlay.set_model(route["model"], route["role"])

    def _next_route(self) -> dict:
        return self.config.routes("smart" if self.overlay.smart else "fast")[0]

    def _on_smart(self) -> None:
        """Кнопка со звездой. Имя того, кто уже ответил, остаётся в статус-баре."""
        self._show_next_model()
        if self.turns:
            name = short_name(self._next_route()["model"])
            self.overlay.notice(t("Дальше отвечает {0}", name))

    def _on_web(self) -> None:
        if self.overlay.web:
            name = PROVIDERS[self.config["web"]["provider"]]
            self.overlay.notice(t("Поиск включён: {0}", name), 3000)
        else:
            self.overlay.notice(t("Поиск в сети выключен"), 2000)

    def _on_scholar(self) -> None:
        if self.overlay.scholar:
            name = CATALOGS[self.config["scholar"]["provider"]]
            self.overlay.notice(t("Научный поиск: {0}", name), 3000)
        else:
            self.overlay.notice(t("Научный поиск выключен"), 2000)

    def _links(self, text: str) -> list[str]:
        return find_links(text) if self.config["web"]["read_links"] else []

    def _limits(self) -> tuple[float, float]:
        return self.config["request_timeout"], self.config["first_answer_timeout"]

    def _heard_context(self) -> str:
        count = self.config["audio"]["context_phrases"]
        return "\n".join(f"- {SPEAKERS[s]}: {p}" for s, p in list(self.phrases)[-count:])

    def _materials(self, turn: Turn, query: str, vector) -> list[str]:
        """Подходящие фрагменты материалов и прошлых сессий. Запоминает, сколько их."""
        texts, counts = [], {}
        for base in (self.knowledge, self.notes):
            chosen = base.pick(query, vector)
            texts.append(base.text(chosen))
            turn.mixed += len(chosen)
            for name in base.names(chosen):
                counts[name] = counts.get(name, 0) + 1
        turn.fragments = [f"{name}: {count}" for name, count in counts.items()]
        return texts

    def _messages(self, turn: Turn, query: str, shots: int = MAX_SHOTS, vector=None) -> list[dict]:
        """Промпт, материалы, память сессии и новый вопрос. Снимков уходит не больше трёх."""
        content = turn.content
        parts = (self.config.full_prompt(), *self._materials(turn, query, vector))
        system = "\n\n".join(p for p in parts if p)
        left = shots
        messages = []
        for message in reversed([*self.dialog, {"role": "user", "content": content}]):
            if isinstance(message["content"], list):
                parts = []
                for part in reversed(message["content"]):
                    part = {k: v for k, v in part.items() if k != "page"}  # наша пометка
                    if part["type"] == "image_url":
                        left -= 1
                        if left < 0:
                            part = text_part(OLD_SHOT)
                    parts.append(part)
                message = {**message, "content": parts[::-1]}
                if all(p["type"] == "text" for p in parts):  # так понимают и простые серверы
                    message["content"] = "\n\n".join(p["text"] for p in message["content"])
            messages.append(message)
        return [{"role": "system", "content": system}, *messages[::-1]]

    def _forget_shots(self) -> None:
        """Снимки старше трёх последних модели уже не уходят: не держим их в памяти."""
        kept = set()
        for turn in reversed(self.turns):
            for part in reversed(turn.content):
                if part["type"] != "image_url" or id(part) in kept:
                    continue  # повтор вопроса показывает тот же снимок
                if len(kept) < MAX_SHOTS:
                    kept.add(id(part))
                else:  # тот же словарь лежит и в памяти разговора
                    part.clear()
                    part.update(text_part(OLD_SHOT))

    def _send(self, content: list, kind: str, shown: str, question: str, query: str, **web) -> None:
        """web — поля вопроса для поиска: topic, search, scholar, links."""
        task = self._task(kind, content)
        problem = self.config.llm_problem(task)
        if problem:
            self.overlay.show_error(t("{0}. Откройте «Настройка» → «Модель».", problem))
            return
        if self.shots:
            content = content + [
                {"type": "image_url", "image_url": {"url": url}} for url in self.shots
            ]
            self.shots = []
        self._ask(Turn(kind, shown, question, content, query=query, **web))

    def _ask(self, turn: Turn) -> None:
        self._cancel_request()  # новый вопрос важнее недописанного ответа
        self._close_unfinished()
        if not turn.auto:  # снимок сделан сам: услышанный вопрос всё ещё ждёт Enter
            self.audio_pending = False
            self.unanswered.clear()
            self.overlay.set_live("")
        routes = self.config.routes(self._task(turn.kind, turn.content))
        # Быстрая модель может не понимать картинок, и с ними она отвечает дольше.
        shots = 0 if routes[0]["role"] == "fast" else MAX_SHOTS
        # На снимке вопрос не виден поиску: опираемся на прошлые вопросы.
        query = turn.query or " ".join(past.question for past in self.turns[-3:])
        # Новый ответ не отбирает экран, если пользователь перечитывает старый, а вопрос не его.
        follow = not (turn.kind == "Услышано" or turn.auto) or self._on_latest()
        turn.model, turn.role = routes[0]["model"], routes[0]["role"]
        self.turns.append(turn)
        self._forget_shots()
        self._show_attached()
        needs = self._needs(turn, query)
        if needs:
            self._look_up(turn, needs, (routes, query, shots))
        else:
            self.request = self.llm.ask(routes, self._messages(turn, query, shots), *self._limits())
        self.overlay.add_turn(turn, follow)
        if follow:
            self.position = len(self.turns) - 1
            self.overlay.set_model(turn.model, turn.role)
            self._show_turn()
        else:
            self.overlay.notice(t("Новый ответ: {0}", self.config['hotkeys']['next']), 3000)

    def _needs(self, turn: Turn, query: str) -> Needs:
        """Что узнать до ответа."""
        # Ссылка в вопросе — просьба прочитать именно её, поэтому искать тогда не нужно.
        web = (turn.search or self.overlay.web) and not turn.links
        papers = turn.scholar or self.overlay.scholar and not turn.links
        materials = (
            self.embed and time.monotonic() >= self._embed_rest
            and (self.knowledge.semantic or self.notes.semantic)
        )
        return Needs(
            query=turn.topic if web else "", links=turn.links, papers=turn.topic if papers else "",
            materials=query.strip()[:EMBED_CHARS] if materials else "",
            web=self.config["web"], scholar=self.config["scholar"], embed=self.embed or {},
        )

    def _look_up(self, turn: Turn, needs: Needs, waiting: tuple) -> None:
        turn.stage = (
            t("Ищу статьи…") if needs.papers else t("Ищу в сети…") if needs.query
            else t("Читаю страницу…") if needs.links else ""
        )
        self.request, self._waiting, self._needed = SEARCHING, waiting, needs
        self.lookup = Lookup(needs, self)
        self.lookup.done.connect(self._on_found)
        self.lookup.finished.connect(self._on_lookup_finished)
        self.lookup.start()

    def _on_found(self, found: Found) -> None:
        """Поиск закончен, удачно или нет: вопрос уходит модели."""
        if self.sender() is not self.lookup or self.request != SEARCHING:
            return
        self._drop_lookup()
        turn, (routes, query, shots), needs = self.turns[-1], self._waiting, self._needed
        turn.sources, turn.stage, turn.problem = found.sources, "", found.problem
        turn.papers = found.papers or []
        if found.embed_failed:
            self._embed_rest = time.monotonic() + EMBED_REST
            self.overlay.notice(t("Поиск по смыслу не ответил, ищу по словам"), 3000)
        texts = []
        if needs.query or needs.links:
            texts.append(context(found.sources, found.failed))
        if found.papers is not None:
            texts.append(papers_context(found.papers))
        added = "\n\n".join(texts)
        if turn.links and found.sources or found.papers:
            turn.pages = added  # «Расскажи подробнее о первой» спросят без нового поиска
        messages = self._messages(turn, query, shots, found.vector)
        last = messages[-1]
        if not added:
            pass
        elif isinstance(last["content"], str):
            last = {**last, "content": f"{last['content']}\n\n{added}"}
        else:
            last = {**last, "content": [*last["content"], text_part(added)]}
        self.request = self.llm.ask(routes, [*messages[:-1], last], *self._limits())
        self.overlay.refresh_answer()

    def _drop_lookup(self) -> None:
        if self.lookup:
            self.old_lookups.add(self.lookup)  # держим ссылку, пока поток не завершится
            self.lookup = None

    def _on_lookup_finished(self) -> None:
        lookup = self.sender()
        self.old_lookups.discard(lookup)
        lookup.deleteLater()

    def _cancel_request(self) -> None:
        self.llm.cancel()
        if self.lookup:
            self.lookup.cancel()
            self._drop_lookup()

    def ask_text(self, text: str, search: bool = False, scholar: bool = False) -> None:
        heard = self._heard_context()
        content = f"Недавно прозвучало:\n{heard}\n\nВопрос: {text}" if heard else text
        self._send([text_part(content)], "Вопрос", text, text, f"{text} {heard}",
                   topic=text, search=search, scholar=scholar, links=self._links(text))

    def ask_heard(self) -> None:
        heard, last = self._heard_context(), self.phrases[-1][1]
        content = (
            f"Последние фразы разговора:\n{heard}\n\n"
            "Ответь на последний вопрос или реплику с учётом предыдущих."
        )
        question = "\n".join(self.unanswered or [last])
        self._send([text_part(content)], "Услышано", last, question, heard, topic=last)

    def answer_heard_now(self) -> None:
        """Enter в пустом поле: отправить снимки или ответить на услышанное."""
        if self.shots:
            self._send(
                [text_part("Снимки моего экрана по порядку, это одна задача.")], "Экран",
                plural(len(self.shots), "снимок", "снимка", "снимков"), t("Снимок экрана"), "",
            )
        elif self.phrases:
            self.ask_heard()

    def _on_chunk(self, rid: int, text: str) -> None:
        if rid == self.request:
            turn = self.turns[-1]
            if not turn.answer:
                turn.wait = time.monotonic() - turn.sent
            turn.answer += text
            self.overlay.refresh_answer()

    def _on_rerouted(self, rid: int, model: str, reason: str) -> None:
        if rid != self.request:
            return
        turn = self.turns[-1]
        turn.answer, turn.model, turn.role = "", model, "fallback"
        self.overlay.set_model(model, turn.role)
        self.overlay.refresh_answer()
        self.overlay.notice(f"{model}: {reason}", 4000)

    def _on_answered(self, rid: int, model: str, role: str) -> None:
        """Пришли первые слова: в статус-баре тот, кто отвечает на самом деле."""
        if rid == self.request:
            self.turns[-1].model, self.turns[-1].role = model, role
            self.overlay.set_model(model, role)

    def _on_finished(self, rid: int) -> None:
        if rid != self.request:
            return
        self._complete()
        self._answer_pending()

    def _complete(self) -> None:
        """Ответ готов или остановлен: запоминаем его для разговора и истории."""
        if self.voice and self._reading():
            QTimer.singleShot(0, self._sync_voice)  # язык ответа теперь известен
        turn = self.turns[-1]
        self.request = 0
        self.overlay.end_answer()
        self.overlay.set_position(self._position_text())
        content = turn.content
        if turn.kind == "Услышано":
            content = [text_part(turn.question)]
        if turn.pages:  # в памяти остаются страницы только из последнего такого вопроса
            for message in self.dialog:
                if isinstance(message["content"], list):
                    message["content"] = [p for p in message["content"] if not p.get("page")]
            content = [*content, {**text_part(turn.pages), "page": True}]
        self.dialog += [
            {"role": "user", "content": content},
            {"role": "assistant", "content": turn.answer},
        ]
        del self.dialog[:-DIALOG_MESSAGES]
        if self.session and self.config["save_history"]:
            answer = turn.answer
            links = [f"[{n}] [{s.site}](<{s.url}>)" for n, s in used(answer, turn.sources)]
            if links:
                answer += "\n\n" + " · ".join(links)
            if turn.papers:
                answer += "\n\n" + "\n".join(
                    f"- [{p.label}] [{p.title.translate(NO_BRACKETS)}](<{p.link}>)"
                    for p in used_papers(answer, turn.papers)
                )
            error = self.store.add(self.session, turn.kind, turn.question, answer, turn.model)
            if error:
                self.overlay.notice(error, 4000)

    def _close_unfinished(self) -> None:
        """Прерванный ответ остаётся в ленте вместе с тем, что модель успела написать."""
        if not self.request:
            return
        turn = self.turns[-1]
        if turn.answer:
            self._complete()
        else:
            self.request = 0
            turn.error = t("Ответ остановлен.")
            self.overlay.end_answer()

    def stop_answer(self) -> None:
        self._cancel_request()
        self.audio_pending = False
        self._close_unfinished()

    def retry(self) -> None:
        """Спрашивает то же самое ещё раз вместо последнего ответа."""
        if self.request or not self.turns:
            return
        turn = self.turns.pop()
        self.overlay.remove_last()
        if self.dialog and self.dialog[-1] == {"role": "assistant", "content": turn.answer}:
            del self.dialog[-2:]
        self.position = len(self.turns) - 1
        self._ask(Turn(
            turn.kind, turn.shown, turn.question, turn.content, query=turn.query,
            topic=turn.topic, search=turn.search, scholar=turn.scholar, links=turn.links,
        ))

    def _on_failed(self, rid: int, text: str) -> None:
        if rid == self.request:
            turn = self.turns[-1]
            turn.error = text
            self.audio_pending = False  # после ошибки (например, 429) не повторяем сразу
            if turn.answer:  # связь оборвалась на середине: написанное остаётся в истории
                self._complete()
                return
            self.request = 0
            self.overlay.end_answer()

    def _answer_pending(self) -> None:
        if self.audio_pending and self.phrases:
            self.ask_heard()

    # --- звук --------------------------------------------------------------

    def toggle_listening(self) -> None:
        if self.listener:
            self.stop_listening()
            return
        if not self.session:
            self.start_session()
        if not self.listener:  # сессия могла включить звук сама
            self.start_listening()

    def start_listening(self) -> None:
        self.phrases.clear()
        self.unanswered.clear()
        self.overlay.set_live("")
        listener = AudioListener(self.config["audio"], self.config.stt_key(), self)
        self.listener = listener
        listener.phrase.connect(self._on_phrase)
        listener.continued.connect(self._on_continued)
        listener.speaking.connect(self._on_mic_speaking)
        listener.spoken.connect(self._on_spoken)
        listener.status.connect(self._on_audio_status)
        listener.listening.connect(self._on_listening)
        listener.failed.connect(self._on_audio_failed)
        listener.finished.connect(self._on_listener_finished)
        listener.start()
        self._sync_voice()

    def stop_listening(self) -> None:
        if self.listener:
            self.listener.stop()
            self.old_listeners.add(self.listener)  # держим ссылку, пока поток не завершится
            self.listener = None
        self.audio_pending = False
        self.overlay.set_listening(False)
        self.overlay.set_live("")
        self._sync_voice()

    def _on_listening(self, active: bool) -> None:
        if self.sender() is self.listener:
            self.overlay.set_listening(active)
            self._sync_follow()

    def _on_audio_status(self, text: str) -> None:
        if self.sender() is self.listener:
            self.overlay.set_live(text)

    def _on_audio_failed(self, text: str) -> None:
        if self.sender() is self.listener:
            self.overlay.set_live("")
            if self.turns:
                self.overlay.notice(text, 5000)  # не портим ответ на экране
            else:
                self.overlay.show_error(text)

    def _on_listener_finished(self) -> None:
        listener = self.sender()
        self.old_listeners.discard(listener)
        if listener is self.listener:
            self.listener = None
            self.overlay.set_listening(False)
            self._sync_voice()
        listener.deleteLater()

    def _on_phrase(self, source: str, text: str) -> None:
        if self.sender() is not self.listener or not self.session:
            return
        if source == "mic" and self.voice_on and self._obey(text):
            return  # это сказано программе, а не собеседнику
        self._hear(source, text)

    def _on_continued(self, source: str, text: str) -> None:
        """Продолжение длинной речи: обращение в её середине — просто слово."""
        called = source == "mic" and self.voice_on and time.monotonic() < self._called
        if not self.session or (called and self._obey(text)):
            return
        if self.sender() is self.listener:
            self._hear(source, text)

    def _hear(self, source: str, text: str) -> None:
        self.phrases.append((source, text))
        self.unanswered.append(text)
        if self.config["save_history"]:
            self.store.hear(self.session, SPEAKERS[source], text)
        # На свои слова с микрофона автоответ не нужен, если слышно и собеседника.
        # Ответ, который человек читает вслух с суфлёра, — тоже не вопрос.
        own = source == "mic" and (
            self.config["audio"]["source"] == "both" or self._is_reading(text)
        )
        auto = self.config["audio"]["auto_answer"] and not own
        if auto and not self.request:
            self.ask_heard()
            return
        # Ответ на экране не трогаем: новая фраза ждёт своей очереди отдельной строкой.
        self.audio_pending = self.audio_pending or auto
        self.overlay.set_live(text if self.audio_pending else t("{0}  ·  Enter — ответить", text))

    # --- управление голосом ------------------------------------------------

    def toggle_voice(self) -> None:
        if self.voice_on:
            self.stop_voice()
            self.overlay.notice(t("Управление голосом выключено"), 2500)
            return
        if not self.session:
            self.start_session()
        if not self.voice_on:  # сессия могла включить голос сама
            self.start_voice()

    def start_voice(self) -> None:
        problem = self._sound_problem()
        if problem:
            self.overlay.show_error(t("Голос: {0}. Откройте «Настройка» → «Звук и голос».", problem))
            return
        self.voice_on = True
        self._called = 0.0
        self.overlay.set_voice(True)
        self._sync_voice()
        name = voice.call_title(self.config["voice"]["name"])
        # Подсказка стоит до первой команды: в малом окне статус-бар для неё узок.
        self.overlay.set_live(t("Скажите: «{0}, {1}»", name, voice.examples()[0]))

    def stop_voice(self) -> None:
        if self.voice_on:
            self.overlay.set_live("")
        self.voice_on = False
        self.overlay.set_voice(False)
        self._sync_voice()

    def _sync_voice(self, restart: bool = False) -> None:
        """Свой микрофон нужен, только если его не слушает сам режим звука."""
        shared = self.listener is not None and self.listener.uses_mic
        reading = self._reading()
        needed = (self.voice_on or reading) and not shared
        # Команды говорят на языке интерфейса, а не на языке собеседника.
        audio = {
            **self.config["audio"], "source": "mic", "silence_seconds": VOICE_SILENCE,
            "language": i18n.current(),
        }
        if reading:
            audio |= {
                "silence_seconds": FOLLOW_SILENCE, "max_phrase_seconds": FOLLOW_PHRASE,
                "language": self._reading_language(), "follow": True,
            }
        restart = restart or audio != self._voice_audio
        if self.voice and (restart or not needed):
            self.voice.stop()
            self.old_listeners.add(self.voice)
            self.voice = None
        if needed and not self.voice:
            self._voice_audio = audio
            self.voice = AudioListener(audio, self.config.stt_key(), self)
            self.voice.spoken.connect(self._on_spoken)
            self.voice.listening.connect(self._sync_follow)
            self.voice.phrase.connect(self._on_voice)
            self.voice.continued.connect(self._on_continued)
            self.voice.speaking.connect(self._on_speaking)
            self.voice.status.connect(self._on_voice_status)
            self.voice.failed.connect(self._on_voice_failed)
            self.voice.finished.connect(self._on_voice_finished)
            self.voice.start()
        self._sync_follow()

    # --- суфлёр за голосом ---------------------------------------------------

    def _reading(self) -> bool:
        """Нужен ли микрофон, чтобы вести текст за голосом."""
        return bool(
            self.session and not self._closing and self.overlay.isVisible()
            and self.overlay.prompting and self.config["ui"]["prompter_follow"]
            and not self._sound_problem()
        )

    def _reading_language(self) -> str:
        """Язык текста в суфлёре: ответ бывает не на языке интерфейса."""
        text = self.overlay.prompter.script.text if self.turns else ""
        if re.search("[әғқңөұүһі]", text, re.I):
            return "kk"
        if re.search("[а-яё]", text, re.I):
            return "ru"
        return "en" if re.search("[a-z]{3}", text, re.I) else i18n.current()

    def _is_reading(self, text: str) -> bool:
        """Сказанное — это чтение текста с полоски."""
        if not self.follower:
            return False
        script = self.overlay.prompter.script
        return match(script.text.split(), text, script.reading, script.misses > 0) is not None

    def _sync_follow(self, *_args) -> None:
        """Ведёт текст за голосом, только когда микрофон действительно слушает."""
        source = self.voice or (self.listener if self.listener and self.listener.uses_mic else None)
        active = self._reading() and source is not None and source.ready
        if active and not self.follower:
            self._said = ("", 0.0)
            self.follower = SpeechFollower(self)
            self.follower.found.connect(self._on_place_found)
            self.follower.missed.connect(self._on_place_missed)
            self.follower.finished.connect(self._on_follower_finished)
            self.follower.start()
        elif not active and self.follower:
            self.follower.stop()
            self.old_followers.add(self.follower)
            self.follower = None
        self.overlay.prompter.set_following(active)

    def _on_follower_finished(self) -> None:
        follower = self.sender()
        self.old_followers.discard(follower)
        follower.deleteLater()

    def _on_mic_speaking(self, active: bool) -> None:
        if self.sender() in (self.voice, self.listener):
            self.overlay.prompter.script.set_voiced(active)

    def _on_spoken(self, text: str, ended: float) -> None:
        """Сказанное в микрофон сверяется с текстом суфлёра и больше никуда не идёт."""
        if not self.follower or self.sender() not in (self.voice, self.listener):
            return
        script = self.overlay.prompter.script
        before, moment = self._said
        self._said = (text, ended)
        if ended - moment > FOLLOW_TAIL:
            before = ""
        self._fed = script.text
        self.follower.feed(script.text, text, script.reading, ended, script.misses > 0, before)

    def _on_place_found(self, word: int, ended: float) -> None:
        script = self.overlay.prompter.script
        if self.sender() is self.follower and script.text.startswith(self._fed):
            script.heard_at(word, ended)

    def _on_place_missed(self) -> None:
        if self.sender() is self.follower:
            self.overlay.prompter.script.not_heard()

    def _on_voice(self, _source: str, text: str) -> None:
        # Сказанное не программе нигде не остаётся: ни в истории, ни в разговоре.
        if self.sender() is self.voice and self.session and self.voice_on:
            self._obey(text)

    def finish_phrase(self) -> None:
        """Человек договорил: паузу не ждём, и обращение уже не нужно."""
        if not self.voice_on:
            self.overlay.notice(t("Управление голосом выключено"), 2500)
            return
        listener = self.voice or self.listener
        if listener is None or not listener.busy:
            self.overlay.notice(t("Сначала скажите команду или вопрос"), 2500)
            return
        self._called = time.monotonic() + CALL_SECONDS
        listener.finish()

    def _on_speaking(self, active: bool) -> None:
        self._on_mic_speaking(active)
        self._on_voice_status(t("Говорите…") if active else "")

    def _on_voice_status(self, text: str) -> None:
        # В суфлёре читают вслух: надпись мигала бы на каждой фразе.
        if self.sender() is self.voice and not self.overlay.prompting:
            self.overlay.notice(text, 20000 if text else 1)

    def _on_voice_failed(self, text: str) -> None:
        if self.sender() is self.voice:
            self.overlay.notice(text.splitlines()[0], 5000)

    def _on_voice_finished(self) -> None:
        listener = self.sender()
        self.old_listeners.discard(listener)
        if listener is self.voice:  # остановился сам: микрофон недоступен
            self.voice = None
            self.voice_on = False
            self.overlay.set_voice(False)
            self._sync_follow()
        listener.deleteLater()

    def _obey(self, text: str) -> bool:
        """Выполняет сказанное. False — обращались не к программе."""
        heard = voice.parse(text, self.config["voice"]["name"], time.monotonic() < self._called)
        if not heard:
            return False
        self._called = 0.0
        self.overlay.set_live("")
        if heard.action == "ask":
            self.ask_text(heard.text)
        elif heard.action == "search":
            self.ask_text(heard.text, search=True)
        elif heard.action == "scholar":
            self.ask_text(heard.text, scholar=True)
        else:
            self.overlay.notice(t("Команда: {0}", heard.text), 2500)
            self._command(heard)
        return True

    def _command(self, heard: voice.Heard) -> None:
        o = self.overlay
        action, script = heard.action, o.prompter.script

        def switch(now: bool, wanted: bool, toggle) -> None:
            if now != wanted:
                toggle()

        if action in BREVITY:
            self.select_brevity(action)
        elif action == "speed":
            o.prompter.set_speed(heard.number)
        elif action == "stop":  # в суфлёре это пауза, в окне — остановить ответ
            if o.prompting:
                switch(script.paused, True, o.prompter.toggle_pause)
            elif self.request:
                self.stop_answer()
        elif action == "answer":
            if self.shots or self.phrases:
                self.answer_heard_now()
            else:
                o.notice(t("Пока не на что отвечать"), 2500)
        elif action in ("smart_on", "smart_off"):
            if not self.config["routing"]["enabled"]:
                o.notice(t("Автовыбор модели выключен в настройке"), 3000)
            elif o.smart != (action == "smart_on"):
                o.set_smart(not o.smart)
                self._on_smart()
        else:
            {
                "screenshot": self.ask_screenshot,
                "add_screenshot": self.add_screenshot,
                "ask_clipboard": self.ask_clipboard,
                "listen_on": lambda: switch(bool(self.listener), True, self.toggle_listening),
                "listen_off": lambda: switch(bool(self.listener), False, self.toggle_listening),
                "prompter_on": lambda: switch(o.prompting, True, self.toggle_prompter),
                "prompter_off": lambda: switch(o.prompting, False, self.toggle_prompter),
                "resume": lambda: switch(script.paused, False, o.prompter.toggle_pause),
                "faster": lambda: o.prompter.change_speed(VOICE_STEPS),
                "slower": lambda: o.prompter.change_speed(-VOICE_STEPS),
                "next": lambda: self.browse(1),
                "previous": lambda: self.browse(-1),
                "scroll_down": lambda: o.scroll(1),
                "scroll_up": lambda: o.scroll(-1),
                "retry": self.retry,
                "copy": self.copy_code,
                "big": lambda: self._resize(True),
                "small": lambda: self._resize(False),
                "hide": o.hide,
                "show": self._show_overlay,
                "masked_on": lambda: switch(self.config["ui"]["masked"], True, self.toggle_masked),
                "masked_off": lambda: switch(self.config["ui"]["masked"], False, self.toggle_masked),
                "clear": self.clear,
                "wipe": self.wipe,
                "end": self.end_session,
                "web_on": lambda: switch(o.web, True, o.toggle_web),
                "web_off": lambda: switch(o.web, False, o.toggle_web),
                "scholar_on": lambda: switch(o.scholar, True, o.toggle_scholar),
                "scholar_off": lambda: switch(o.scholar, False, o.toggle_scholar),
                "follow_on": lambda: switch(self.config["ui"]["prompter_follow"], True, self.toggle_follow),
                "follow_off": lambda: switch(self.config["ui"]["prompter_follow"], False, self.toggle_follow),
                "profile": self.next_profile,
                "voice_off": self.toggle_voice,
            }[action]()

    def _resize(self, big: bool) -> None:
        if self.overlay.prompting:
            self.overlay.toggle_prompter()
        if self.config["ui"]["expanded"] != big:
            self.overlay.toggle_size()

    def _show_overlay(self) -> None:
        self.overlay.show()
        self.overlay.raise_()

    # --- завершение --------------------------------------------------------

    def shutdown(self) -> None:
        self._closing = True
        self.launcher.customize.flush()
        self.launcher.home.flush()
        self._stop_hotkeys()
        self._cancel_request()
        self._knowledge_number += 1
        scan.stop()
        if self.indexer:
            self.indexer.cancel()
            self.old_indexers.add(self.indexer)
        for client in [*self.summaries, self._card_maker]:
            if client:
                client.cancel()
        self.overlay.set_watching(False)
        self._sync_watch()
        for runner in list(self.runners):
            runner.cancel()
        self.stop_voice()
        self.stop_listening()
        if self.session:
            self._export(self.session, summary=False)
        for listener in list(self.old_listeners):
            listener.wait(3000)
        for lookup in list(self.old_lookups):
            lookup.wait(1000)
        for thread in [*self.old_indexers, *self.old_followers, *self.old_watchers, *self.runners]:
            thread.wait(1000)
        self.overlay.save_geometry()
        error = self.config.save()
        if error:
            log.error(error)
        self.tray.hide()


def install_error_hooks(controller: Controller) -> None:
    """Непойманные ошибки пишутся в app.log и показываются в окне, не закрывая приложение."""

    def report(kind, value, trace):
        log.error("Непойманная ошибка", exc_info=(kind, value, trace))
        try:
            controller.crashed.emit(t("Внутренняя ошибка: {0}. Подробности в app.log.", value))
        except RuntimeError:
            pass

    sys.excepthook = report
    threading.excepthook = lambda a: report(a.exc_type, a.exc_value, a.exc_traceback)


def tell(app: QApplication, text: str) -> None:
    """Сообщение до открытия окон. Скрыто от записи экрана, как и всё остальное."""
    guard = CaptureGuard(True)
    app.installEventFilter(guard)
    box = QMessageBox(QMessageBox.Icon.NoIcon, APP_NAME, text, QMessageBox.StandardButton.Ok)
    box.setWindowFlags(
        Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowCloseButtonHint
    )
    box.setOption(QMessageBox.Option.DontUseNativeDialog)
    box.exec()
    app.removeEventFilter(guard)


def main() -> int:
    logging.basicConfig(
        level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.handlers.RotatingFileHandler(
                DATA_DIR / "app.log", maxBytes=500_000, backupCount=1, encoding="utf-8"
            )
        ],
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(app_icon())
    app.setStyle("Fusion")
    app.setPalette(theme.palette())
    app.setQuitOnLastWindowClosed(False)
    config = Config()  # здесь же выбирается язык сообщений ниже
    lock = QLockFile(str(Path(tempfile.gettempdir()) / f"{APP_NAME.lower()}.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        tell(app, t("{0} уже запущен. Ищите значок в трее, рядом с часами.", APP_NAME))
        return 1
    # Установщик открывает программу сам, ещё не закрывшись, и передаёт --installed.
    if "--installed" not in sys.argv and winapi.is_marked(f"{APP_NAME}Setup"):
        tell(app, t("{0} обновляется и сейчас откроется.", APP_NAME))
        return 1
    if updates.installed():
        updates.clean()
        waiting = updates.pending()
        if waiting and config["auto_update"] and not waiting["tried"] and updates.install(waiting):
            return 0
    # По этой метке установщик просит закрыть программу.
    mark = winapi.mark_running(f"{APP_NAME}Running")
    controller = Controller(app, config)
    install_error_hooks(controller)
    QTimer.singleShot(0, controller.start)
    code = app.exec()
    waiting = updates.pending() if controller.updating else {}
    if waiting:
        winapi.unmark(mark)
        lock.unlock()
        if updates.install(waiting):
            return code
    if controller.restart or controller.updating:
        lock.unlock()
        QProcess.startDetached(sys.executable, [] if FROZEN else [str(APP_DIR / "main.py")])
    return code


if __name__ == "__main__":
    sys.exit(main())
