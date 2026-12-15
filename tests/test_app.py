from datetime import datetime

from smart_mirror.app import MirrorApp
from smart_mirror.profiles import greeting
from smart_mirror.config import UserProfile
from smart_mirror.smarthome import build_smart_home
from smart_mirror.ui import ConsoleUI
from smart_mirror.weather import format_weather


def make_app(cfg, wake=True):
    ui = ConsoleUI()
    sh = build_smart_home(cfg)  # example config uses the dry-run backend
    return MirrorApp(cfg, ui, sh, require_wake_word=wake), ui, sh


def test_voice_controls_device(cfg):
    app, ui, sh = make_app(cfg)
    assert app.handle_speech("turn on the lights") is None  # no wake word, ignored
    reply = app.handle_speech("Mirror, turn on the lights")
    assert reply == "Turning the lights on."
    assert sh.backend.sent == [("home/bedroom/light/set", "ON")]
    app.handle_speech("mirror toggle the lights")
    assert sh.backend.sent[-1] == ("home/bedroom/light/set", "OFF")


def test_face_changes_greeting_and_widgets(cfg):
    app, ui, _ = make_app(cfg, wake=False)
    app.post_face("ashwanth")
    app.tick()
    assert "Ashwanth" in ui.get("greeting")
    assert ui.get("widgets") == "clock, weather"
    assert app.handle_speech("who am i") == "You are Ashwanth."
    app.post_face(None)
    app.tick()
    assert ui.get("greeting") == ""


def test_sleep_and_wake(cfg):
    app, ui, _ = make_app(cfg, wake=False)
    app.handle_speech("go to sleep")
    assert ui.get("screen") == "off"
    app.handle_speech("wake up")
    assert ui.get("screen") == "on"


def test_greeting_by_time():
    p = UserProfile("ashwanth", "Ashwanth")
    assert greeting(p, datetime(2026, 1, 1, 8)) == "Good morning, Ashwanth."
    assert greeting(None, datetime(2026, 1, 1, 19)) == "Good evening, there."


def test_weather_format():
    data = {"current": {"temperature_2m": 24.6, "weather_code": 61}}
    assert format_weather(data, "Bangalore") == "Bangalore: 25°C, Rain"
