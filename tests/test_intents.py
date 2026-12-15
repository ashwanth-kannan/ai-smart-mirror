from smart_mirror.intents import parse, strip_wake_word

DEVICES = {"lights": ["light", "lights", "lamp"], "fan": ["fan"]}


def test_wake_word():
    assert strip_wake_word("Mirror, turn on the lights", "mirror") == "turn on the lights"
    assert strip_wake_word("hey mirror what time is it", "mirror") == "what time is it"
    assert strip_wake_word("turn on the lights", "mirror") is None
    assert strip_wake_word("mirrors are nice", "mirror") is None


def test_device_on_off():
    i = parse("turn on the lights", DEVICES)
    assert (i.name, i.slots) == ("device", {"device": "lights", "state": "on"})
    i = parse("switch the lamp off", DEVICES)
    assert (i.name, i.slots) == ("device", {"device": "lights", "state": "off"})
    i = parse("toggle the fan", DEVICES)
    assert i.slots == {"device": "fan", "state": "toggle"}


def test_questions():
    assert parse("what time is it").name == "time"
    assert parse("what's the weather like").name == "weather"
    assert parse("what is the date today").name == "date"
    assert parse("who am I").name == "identity"
    assert parse("go to sleep").name == "sleep"
    assert parse("what can you do").name == "help"
    assert parse("sing a song").name == "unknown"
    assert parse("").name == "empty"
