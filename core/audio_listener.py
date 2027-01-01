"""Захват звука компьютера (WASAPI Loopback) и микрофона, нарезка на фразы, распознавание."""
from __future__ import annotations

import importlib.util
import io
import logging
import queue
import threading
import time
import wave
from collections import deque
from typing import TYPE_CHECKING

from PyQt6.QtCore import QThread, pyqtSignal

from core import winapi
from core.i18n import t
from core.llm_client import describe_error, transcribe

if TYPE_CHECKING:
    import numpy as np

log = logging.getLogger("overlay")
TARGET_RATE = 16000
PREROLL_SECONDS = 0.3   # сохраняем начало слова до срабатывания порога
MIN_SPEECH_SECONDS = 0.3
NOISE_SECONDS = 4.0     # за какое время оценивается фоновый шум микрофона
FOLLOW_REST = 20        # секунд без распознавания после 429, пока суфлёр идёт за голосом
NOISE_FACTOR = 2.0      # во сколько раз речь должна быть громче фона
# Whisper выдаёт эти строки на шуме и музыке.
HALLUCINATIONS = ("продолжение следует", "субтитры", "спасибо за просмотр", "thanks for watching")

# PortAudio не рассчитан на запуск и остановку из разных потоков: без замка он роняет процесс.
_portaudio = threading.Lock()
_local_model = None
_local_name = ""
_local_lock = threading.Lock()


def local_whisper_available() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


def loopback_devices() -> list[str]:
    """Названия устройств вывода, звук которых можно слушать."""
    import pyaudiowpatch as pyaudio

    with _portaudio:
        audio = pyaudio.PyAudio()
        try:
            return [d["name"] for d in audio.get_loopback_device_info_generator()]
        finally:
            audio.terminate()


def to_mono16k(pcm: bytes, channels: int, rate: int) -> np.ndarray:
    """int16 PCM → моно float32 16 кГц."""
    import numpy as np  # 11 МБ памяти: загружаем, только когда включают звук

    data = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768
    if channels > 1:
        data = data[: len(data) // channels * channels].reshape(-1, channels).mean(axis=1)
    if rate == TARGET_RATE or not len(data):
        return data
    width = max(1, round(rate / TARGET_RATE))
    if width > 1:  # простой фильтр от наложения частот
        data = np.convolve(data, np.ones(width, np.float32) / width, mode="same")
    count = int(len(data) * TARGET_RATE / rate)
    positions = np.arange(count) * (rate / TARGET_RATE)
    return np.interp(positions, np.arange(len(data)), data).astype(np.float32)


def to_wav(samples: np.ndarray) -> bytes:
    import numpy as np

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(TARGET_RATE)
        out.writeframes((np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes())
    return buffer.getvalue()


class PhraseDetector:
    """Детектор речи по порогу RMS: фраза закрывается после паузы или по лимиту длины.

    adaptive: порог поднимается над фоновым шумом. Иначе гул вентилятора громче порога
    считается речью, и фраза тянется до лимита длины.
    """

    def __init__(self, threshold: float, silence: float, max_seconds: float, adaptive=False):
        self.adaptive = adaptive
        self._levels: deque[tuple[float, float]] = deque()
        self.threshold = threshold
        self.silence = silence
        self.max_seconds = max_seconds
        self._preroll: deque[tuple[bytes, float]] = deque()
        self.tail = False   # фраза — продолжение той, что упёрлась в лимит длины
        self._cut = False
        self._gap = 0.0     # тишина после прошлой фразы
        self._reset()

    @property
    def speaking(self) -> bool:
        return self._voiced >= MIN_SPEECH_SECONDS

    @property
    def talking(self) -> bool:
        """Как speaking, но не прерывается там, где длинная речь порезана на фразы."""
        return self.speaking or self._cut or (self.tail and bool(self._chunks))

    def finish(self) -> bytes | None:
        """Закрывает фразу сразу, не дожидаясь паузы."""
        phrase = b"".join(self._chunks) if self.speaking else None
        self._reset()
        self._cut, self._gap = False, 0.0
        return phrase

    def _limit(self, rms: float, seconds: float) -> float:
        if not self.adaptive:
            return self.threshold
        self._levels.append((rms, seconds))
        while sum(s for _, s in self._levels) > NOISE_SECONDS:
            self._levels.popleft()
        # Между словами голос стихает до уровня фона, поэтому фон — это минимум.
        return max(self.threshold, NOISE_FACTOR * min(level for level, _ in self._levels))

    def _reset(self) -> None:
        self._chunks: list[bytes] = []
        self._length = self._voiced = self._quiet = 0.0

    def feed(self, pcm: bytes, seconds: float) -> bytes | None:
        """Принимает кусок звука (пустой = тишина). Возвращает готовую фразу или None."""
        rms = 0.0
        if pcm:
            import numpy as np

            samples = np.frombuffer(pcm, dtype=np.int16).astype(np.float32)
            rms = float(np.sqrt(np.mean(samples**2))) / 32768
        loud = rms >= self._limit(rms, seconds) if pcm else False

        if not self._chunks:
            if not loud:
                self._gap += seconds
                if self._gap >= self.silence:
                    self._cut = False
                if pcm:
                    self._preroll.append((pcm, seconds))
                    while sum(s for _, s in self._preroll) > PREROLL_SECONDS:
                        self._preroll.popleft()
                return None
            self.tail, self._cut = self._cut, False
            self._chunks = [p for p, _ in self._preroll]
            self._length = sum(s for _, s in self._preroll)
            self._preroll.clear()

        if pcm:
            self._chunks.append(pcm)
        self._length += seconds
        if loud:
            self._voiced += seconds
            self._quiet = 0.0
        else:
            self._quiet += seconds

        if self._quiet >= self.silence or self._length >= self.max_seconds:
            cut = self._quiet < self.silence
            phrase = self.finish()
            self._cut = cut
            return phrase
        return None


class AudioListener(QThread):
    phrase = pyqtSignal(str, str)  # источник (system | mic) и распознанный текст
    continued = pyqtSignal(str, str)  # то же, но перед этим не было паузы
    status = pyqtSignal(str)     # ход работы
    listening = pyqtSignal(bool)  # захват реально начался / закончился
    failed = pyqtSignal(str)
    speaking = pyqtSignal(bool)  # в микрофон начали и закончили говорить
    spoken = pyqtSignal(str, float)  # сказанное в микрофон и когда его договорили

    def __init__(self, audio: dict, stt_key: str, parent=None):
        super().__init__(parent)
        self._cfg = dict(audio)
        self._key = stt_key
        self._stop = threading.Event()
        self._finish = threading.Event()
        self._speaking = self._recognizing = False
        self.ready = False  # звук действительно идёт
        self._rest = 0.0  # до какого времени не распознавать: исчерпан лимит
        self._phrases: queue.Queue = queue.Queue(maxsize=4)
        source = self._cfg["source"]
        self._sources = ("system", "mic") if source == "both" else (source,)

    @property
    def uses_mic(self) -> bool:
        return "mic" in self._sources

    @property
    def busy(self) -> bool:
        """В микрофон говорят, или сказанное ещё распознаётся."""
        return self._speaking or self._recognizing or not self._phrases.empty()

    def finish(self) -> None:
        """Человек договорил: не ждать паузы."""
        self._finish.set()

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        winapi.com_start()
        try:
            if self._cfg["mode"] == "local" and not local_whisper_available():
                self.failed.emit(
                    t("Распознавание на компьютере недоступно: нет faster-whisper. "
                    "Выберите облачное распознавание.")
                )
                return
            # Распознавание идёт отдельно, чтобы не пропускать звук во время запроса.
            threading.Thread(target=self._transcribe_loop, daemon=True).start()
            worked = False
            while not self._stop.is_set():
                try:
                    self._capture()
                    worked = True
                except (OSError, LookupError, RuntimeError) as exc:
                    # Первая неудача — это настройка или права, о ней нужно сказать.
                    # Позже — отключили наушники: ждём, пока появится устройство.
                    if not worked:
                        raise
                    log.warning("Звук недоступен: %s", exc)
                    self.ready = False
                    self.listening.emit(False)
                    self.status.emit(t("Звук пропал, жду устройство…"))
                    self._stop.wait(1.5)
        except Exception as exc:
            self.failed.emit(t("Захват звука остановлен: {0}", exc))
        finally:
            self._stop.set()
            self.ready = False
            self.listening.emit(False)
            winapi.com_stop()

    def _signature(self) -> tuple:
        """Основные устройства Windows, от которых зависит захват."""
        parts = []
        if "system" in self._sources and not self._cfg["device"]:
            parts.append(winapi.default_audio_id())
        if "mic" in self._sources:
            parts.append(winapi.default_audio_id(capture=True))
        return tuple(parts)

    def _capture(self) -> None:
        """Слушает, пока не попросят остановиться или пока не сменится устройство."""
        import pyaudiowpatch as pyaudio

        signature = self._signature()
        packets: queue.Queue = queue.Queue(maxsize=1200)
        streams: dict[str, tuple] = {}  # источник → (поток, каналы, частота)
        with _portaudio:
            audio = pyaudio.PyAudio()
        try:
            with _portaudio:
                for source in self._sources:
                    streams[source] = self._open(audio, pyaudio, source, packets)
            detectors = {
                source: PhraseDetector(
                    self._cfg["rms_threshold"],
                    self._cfg["silence_seconds"],
                    self._cfg["max_phrase_seconds"],
                    adaptive=source == "mic",
                )
                for source in streams
            }
            self.ready = True
            self.listening.emit(True)
            self.status.emit("")
            now = time.monotonic()
            last, checked = dict.fromkeys(streams, now), now
            while not self._stop.is_set():
                try:
                    source, pcm = packets.get(timeout=0.1)
                    _, channels, rate = streams[source]
                    self._feed(detectors, streams, source, pcm, len(pcm) / (2 * channels * rate))
                    last[source] = time.monotonic()
                except queue.Empty:
                    pass
                if self._finish.is_set():
                    self._finish.clear()
                    if "mic" in detectors:
                        self._ready(streams, "mic", detectors["mic"].finish(), detectors["mic"].tail)
                        self._report(False)
                now = time.monotonic()
                for source, moment in last.items():
                    # Когда ничего не играет, WASAPI не присылает данных: это тоже тишина.
                    if now - moment > 0.25:
                        self._feed(detectors, streams, source, b"", now - moment)
                        last[source] = now
                if now - checked > 1:
                    checked = now
                    alive = all(stream.is_active() for stream, _, _ in streams.values())
                    if not alive or self._signature() != signature:
                        self.status.emit(t("Устройство звука сменилось, переключаюсь…"))
                        return
        finally:
            self._report(False)
            with _portaudio:
                for stream, _, _ in streams.values():
                    try:
                        stream.close()
                    except OSError:
                        pass
                audio.terminate()

    def _open(self, audio, pyaudio, source: str, packets: queue.Queue) -> tuple:
        try:
            if source == "mic":
                api = audio.get_host_api_info_by_type(pyaudio.paWASAPI)
                device = audio.get_device_info_by_index(api["defaultInputDevice"])
            else:
                device = self._find_device(audio) or audio.get_default_wasapi_loopback()
        except (OSError, LookupError):
            what = t("микрофон") if source == "mic" else t("устройство вывода WASAPI")
            raise RuntimeError(t("не найдено {0}.", what)) from None
        rate, channels = int(device["defaultSampleRate"]), int(device["maxInputChannels"])

        def on_audio(data, _count, _time, _status):
            try:
                packets.put_nowait((source, data))
            except queue.Full:
                pass
            return None, pyaudio.paContinue

        try:
            stream = audio.open(
                format=pyaudio.paInt16, channels=channels, rate=rate, input=True,
                input_device_index=device["index"], frames_per_buffer=rate // 20,  # по 50 мс
                stream_callback=on_audio,
            )
        except OSError as exc:
            hint = t(" Проверьте доступ к микрофону в параметрах Windows.") if source == "mic" else ""
            raise RuntimeError(f"{exc}.{hint}") from None
        return stream, channels, rate

    def _feed(self, detectors, streams, source: str, pcm: bytes, seconds: float) -> None:
        detector = detectors[source]
        ready = detector.feed(pcm, seconds)
        pause = 0.0 if detector.talking else self._cfg["silence_seconds"]
        self._ready(streams, source, ready, detector.tail, time.monotonic() - pause)
        if source == "mic":
            self._report(detector.talking)

    def _report(self, speaking: bool) -> None:
        if speaking != self._speaking:
            self._speaking = speaking
            self.speaking.emit(speaking)

    def _ready(self, streams, source: str, ready: bytes | None, tail: bool, ended=0.0) -> None:
        if ready and time.monotonic() >= self._rest:
            _, channels, rate = streams[source]
            ended = ended or time.monotonic()
            self._enqueue((source, to_mono16k(ready, channels, rate), tail, ended))

    def _find_device(self, audio) -> dict | None:
        name = self._cfg.get("device", "")
        if not name:
            return None
        for device in audio.get_loopback_device_info_generator():
            if device["name"] == name:
                return device
        self.status.emit(t("Выбранное устройство не найдено, слушаю основное"))
        return None

    def _enqueue(self, item: tuple[str, np.ndarray, bool, float]) -> None:
        if self._phrases.full():  # распознавание отстаёт: важнее свежие фразы
            try:
                self._phrases.get_nowait()
            except queue.Empty:
                pass
        self._phrases.put_nowait(item)

    def _transcribe_loop(self) -> None:
        try:
            while not self._stop.is_set():
                try:
                    source, samples, tail, ended = self._phrases.get(timeout=0.2)
                except queue.Empty:
                    continue
                self._recognizing = True
                try:
                    self.status.emit(t("Распознаю…"))
                    text = self._recognize(samples)
                except Exception as exc:
                    if self._cfg.get("follow") and getattr(exc, "code", 0) == 429:
                        self._rest = time.monotonic() + (exc.retry_after or FOLLOW_REST)
                    if not self._stop.is_set():
                        self.failed.emit(t("Распознавание речи: {0}", describe_error(exc)))
                    continue
                finally:
                    self._recognizing = False
                if self._stop.is_set():
                    return
                self.status.emit("")
                if text and not text.lower().startswith(HALLUCINATIONS):
                    if source == "mic":
                        self.spoken.emit(text, ended)
                    (self.continued if tail else self.phrase).emit(source, text)
        except RuntimeError:
            pass  # приложение закрывается

    def _recognize(self, samples: np.ndarray) -> str:
        cfg = self._cfg
        if cfg["mode"] == "cloud":
            return transcribe(
                cfg["stt_base_url"], self._key, cfg["stt_model"], to_wav(samples), cfg["language"]
            )
        global _local_model, _local_name
        with _local_lock:
            if _local_model is None or _local_name != cfg["local_model"]:
                self.status.emit(t("Загружаю локальную модель…"))
                from faster_whisper import WhisperModel

                _local_model = WhisperModel(cfg["local_model"], device="cpu", compute_type="int8")
                _local_name = cfg["local_model"]
            segments, _ = _local_model.transcribe(
                samples, language=cfg["language"].strip() or None, beam_size=1
            )
            return " ".join(s.text.strip() for s in segments).strip()
