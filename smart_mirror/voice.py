"""Voice input (offline, with Vosk) and spoken replies (pyttsx3).

In --demo mode the keyboard replaces the microphone, so the whole mirror can be
tried on a laptop without a microphone or speech model.
"""

from __future__ import annotations

import json
import logging
import queue
import threading
from pathlib import Path
from typing import Callable

log = logging.getLogger(__name__)


class VoskListener(threading.Thread):
    """Streams microphone audio into Vosk and calls on_text for each sentence."""

    def __init__(self, model_dir: str | Path, on_text: Callable[[str], None],
                 sample_rate: int = 16000, device: int | None = None):
        super().__init__(daemon=True)
        self.model_dir = Path(model_dir)
        self.on_text = on_text
        self.sample_rate = sample_rate
        self.device = device
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        try:
            import sounddevice as sd
            from vosk import KaldiRecognizer, Model
        except ImportError:
            log.error("vosk and sounddevice are not installed; voice input is off")
            return
        if not self.model_dir.exists():
            log.error("Vosk model not found at %s; voice input is off", self.model_dir)
            return

        model = Model(str(self.model_dir))
        rec = KaldiRecognizer(model, self.sample_rate)
        audio: "queue.Queue[bytes]" = queue.Queue()

        def callback(indata, frames, time_info, status):  # runs on the audio thread
            if status:
                log.debug("Audio status: %s", status)
            audio.put(bytes(indata))

        with sd.RawInputStream(samplerate=self.sample_rate, blocksize=8000, dtype="int16",
                               channels=1, device=self.device, callback=callback):
            log.info("Listening on the microphone")
            while not self._stop.is_set():
                try:
                    data = audio.get(timeout=0.5)
                except queue.Empty:
                    continue
                if rec.AcceptWaveform(data):
                    text = json.loads(rec.Result()).get("text", "").strip()
                    if text:
                        self.on_text(text)


class KeyboardListener(threading.Thread):
    """Demo input: each line typed in the terminal counts as something said."""

    def __init__(self, on_text: Callable[[str], None], on_eof: Callable[[], None] | None = None):
        super().__init__(daemon=True)
        self.on_text = on_text
        self.on_eof = on_eof

    def run(self) -> None:
        while True:
            try:
                line = input()
            except EOFError:
                if self.on_eof:
                    self.on_eof()
                return
            if line.strip():
                self.on_text(line.strip())


class Speaker:
    """Speaks replies with pyttsx3 when it is available; otherwise stays silent."""

    def __init__(self, enabled: bool = True):
        self._engine = None
        self._lock = threading.Lock()
        if not enabled:
            return
        try:
            import pyttsx3

            self._engine = pyttsx3.init()
        except Exception as exc:
            log.warning("Text-to-speech is off: %s", exc)

    def say(self, text: str) -> None:
        if self._engine is None:
            return

        def _run() -> None:
            with self._lock:
                self._engine.say(text)
                self._engine.runAndWait()

        threading.Thread(target=_run, daemon=True).start()
