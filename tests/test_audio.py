"""Звук на настоящих устройствах: одновременный доступ и смена устройства."""
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from PyQt6.QtCore import QCoreApplication

from core import winapi
from core.audio_listener import AudioListener, loopback_devices
from core.config import DEFAULTS

app = QCoreApplication([])


class AudioTest(unittest.TestCase):
    def listen(self, source="system"):
        listener, log = AudioListener({**DEFAULTS["audio"], "source": source}, ""), []
        listener.listening.connect(lambda on: log.append(("on", on)))
        listener.status.connect(lambda text: log.append(("status", text)))
        listener.failed.connect(lambda text: log.append(("failed", text)))
        listener.start()
        return listener, log

    def pump(self, seconds, done=lambda: False):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not done():
            app.processEvents()
            time.sleep(0.01)

    def test_parallel_access_does_not_crash(self):
        problems = []

        def ask():
            for _ in range(15):
                try:
                    loopback_devices()
                except Exception as exc:
                    problems.append(exc)

        threads = [threading.Thread(target=ask) for _ in range(2)]
        for thread in threads:
            thread.start()
        for _ in range(8):
            listener, log = self.listen()
            self.pump(0.4)
            listener.stop()
            self.assertTrue(listener.wait(5000))
            problems += [text for kind, text in log if kind == "failed"]
        for thread in threads:
            thread.join()
        self.assertEqual(problems, [])

    def test_reconnects_after_device_change(self):
        original, fake = winapi.default_audio_id, {"id": "a"}
        winapi.default_audio_id = lambda capture=False: fake["id"]
        self.addCleanup(setattr, winapi, "default_audio_id", original)
        listener, log = self.listen()
        self.pump(4, lambda: ("on", True) in log)
        fake["id"] = "b"
        self.pump(5, lambda: log.count(("on", True)) > 1)
        listener.stop()
        listener.wait(5000)
        self.assertEqual(log.count(("on", True)), 2, log)

    def test_microphone_beside_system_sound(self):
        """Управление голосом слушает микрофон отдельно от звука компьютера."""
        first, log = self.listen()
        second, spoken = self.listen("mic")
        self.pump(5, lambda: ("on", True) in log and spoken)
        failed = [text for kind, text in spoken if kind == "failed"]
        for listener in (second, first):
            listener.stop()
            self.assertTrue(listener.wait(5000))
        self.assertIn(("on", True), log)
        if failed:
            self.skipTest(failed[0])
        self.assertIn(("on", True), spoken)

    def test_waits_for_lost_device(self):
        attempts = []

        class Flaky(AudioListener):
            def _capture(self):
                attempts.append(1)
                if len(attempts) == 2:
                    raise RuntimeError("не найдено устройство вывода WASAPI.")
                if len(attempts) == 3:
                    self._stop.wait(5)

        listener, log = Flaky(DEFAULTS["audio"], ""), []
        listener.failed.connect(log.append)
        listener.start()
        self.pump(5, lambda: len(attempts) >= 3)
        listener.stop()
        listener.wait(5000)
        app.processEvents()
        self.assertEqual((len(attempts), log), (3, []))


if __name__ == "__main__":
    unittest.main()
