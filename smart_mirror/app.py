"""Wires the camera, microphone, smart home and display together.

Background threads (camera, microphone, keyboard) never touch the display
directly. They put events on a queue, and the main thread handles them, which
keeps Tkinter safe to use.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from datetime import datetime

from .config import Config
from .intents import Intent, parse, strip_wake_word
from .profiles import ProfileStore, greeting
from .smarthome import SmartHome
from .ui import clock_text

log = logging.getLogger(__name__)

HELP_TEXT = "Try: turn on the lights, what's the weather, what time is it, go to sleep."


class MirrorApp:
    def __init__(self, cfg: Config, ui, smart_home: SmartHome, speaker=None,
                 weather_fn=None, require_wake_word: bool = True):
        self.cfg = cfg
        self.ui = ui
        self.smart_home = smart_home
        self.speaker = speaker
        self.weather_fn = weather_fn
        self.require_wake_word = require_wake_word
        self.profiles = ProfileStore(cfg.users())
        self.events: "queue.Queue[tuple[str, object]]" = queue.Queue()
        self.current_user: str | None = None
        self.asleep = False
        self.weather_text: str | None = None
        self._last_weather = 0.0
        self.stopped = threading.Event()

    # Called from background threads -------------------------------------
    def post_face(self, user_id: str | None) -> None:
        self.events.put(("face", user_id))

    def post_speech(self, text: str) -> None:
        self.events.put(("speech", text))

    def post_quit(self) -> None:
        self.events.put(("quit", None))

    # Main-thread work ---------------------------------------------------
    def tick(self) -> None:
        """Update the clock and weather and handle queued events."""
        hhmm, date = clock_text()
        self.ui.set("clock", hhmm)
        self.ui.set("date", date)
        self._maybe_update_weather()
        self.refresh_weather_label()
        while True:
            try:
                kind, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "face":
                self.handle_face(payload)  # type: ignore[arg-type]
            elif kind == "speech":
                self.handle_speech(str(payload))
            elif kind == "quit":
                self.stopped.set()

    def _maybe_update_weather(self) -> None:
        if self.weather_fn is None or time.monotonic() - self._last_weather < 600:
            return
        self._last_weather = time.monotonic()

        def worker() -> None:
            text = self.weather_fn()
            if text:
                self.weather_text = text

        # The label is updated on a later tick, once the request finishes.
        threading.Thread(target=worker, daemon=True).start()

    def refresh_weather_label(self) -> None:
        if self.weather_text:
            self.ui.set("weather", self.weather_text)

    def handle_face(self, user_id: str | None) -> None:
        self.current_user = user_id
        if user_id is None:
            self.ui.set("greeting", "")
            self.ui.show_widgets(["clock"])
            return
        if self.asleep:
            self.set_asleep(False)
        profile = self.profiles.get(user_id)
        self.ui.set("greeting", greeting(profile))
        self.ui.show_widgets(profile.widgets)

    def handle_speech(self, text: str) -> str | None:
        if self.require_wake_word:
            command = strip_wake_word(text, self.cfg.wake_word)
            if command is None:
                return None  # not meant for the mirror
        else:
            command = text
        self.ui.set("heard", f"“{command}”")
        intent = parse(command, self.smart_home.aliases())
        reply = self.respond(intent)
        self.ui.set("reply", reply)
        if self.speaker:
            self.speaker.say(reply)
        return reply

    def respond(self, intent: Intent) -> str:
        now = datetime.now()
        if intent.name == "device":
            return self.smart_home.set(intent.slots["device"], intent.slots["state"])
        if intent.name == "time":
            return f"It is {now.strftime('%H:%M')}."
        if intent.name == "date":
            return f"Today is {now.strftime('%A, %d %B %Y')}."
        if intent.name == "weather":
            return self.weather_text or "I don't have the weather yet."
        if intent.name == "identity":
            if self.current_user in (None, "guest"):
                return "I don't recognise you yet."
            return f"You are {self.profiles.get(self.current_user).display_name}."
        if intent.name == "sleep":
            self.set_asleep(True)
            return "Going to sleep."
        if intent.name == "wake":
            self.set_asleep(False)
            return greeting(self.profiles.get(self.current_user))
        if intent.name == "help":
            return HELP_TEXT
        if intent.name == "empty":
            return "Yes?"
        return "Sorry, I didn't catch that. Say 'help' for ideas."

    def set_asleep(self, asleep: bool) -> None:
        self.asleep = asleep
        self.ui.sleep(asleep)
