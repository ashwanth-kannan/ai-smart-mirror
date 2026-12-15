"""Turn a spoken (or typed) sentence into a command the mirror can act on.

A small rule-based parser is enough for a fixed set of mirror commands and it
runs instantly on a Raspberry Pi. A local LLM could replace it later.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class Intent:
    name: str
    slots: dict[str, str] = field(default_factory=dict)
    text: str = ""


_ON_OFF = re.compile(r"\b(?:turn|switch|put)\s+(on|off)\b|\b(on|off)\b")


def strip_wake_word(text: str, wake_word: str) -> str | None:
    """Return the command after the wake word, or None if it was not said.

    "Mirror, turn on the lights" -> "turn on the lights"
    """
    text = text.strip().lower()
    wake = wake_word.strip().lower()
    match = re.match(rf"^(?:hey\s+|ok\s+|okay\s+)?{re.escape(wake)}\b[\s,.!?]*", text)
    if not match:
        return None
    return text[match.end():].strip()


def _find_device(text: str, device_aliases: dict[str, Iterable[str]]) -> str | None:
    # Longest alias first, so "bedroom light" wins over "light".
    candidates = [
        (alias.lower(), device)
        for device, aliases in device_aliases.items()
        for alias in list(aliases) + [device]
    ]
    for alias, device in sorted(candidates, key=lambda c: -len(c[0])):
        if re.search(rf"\b{re.escape(alias)}\b", text):
            return device
    return None


def parse(text: str, device_aliases: dict[str, Iterable[str]] | None = None) -> Intent:
    """Parse a command that no longer contains the wake word."""
    device_aliases = device_aliases or {}
    t = re.sub(r"[^\w\s']", " ", text.lower())
    t = re.sub(r"\s+", " ", t).strip()

    if not t:
        return Intent("empty", text=text)

    device = _find_device(t, device_aliases)
    if device:
        m = _ON_OFF.search(t)
        if m:
            state = m.group(1) or m.group(2)
            return Intent("device", {"device": device, "state": state}, text)
        if re.search(r"\btoggle\b", t):
            return Intent("device", {"device": device, "state": "toggle"}, text)

    if re.search(r"\b(time)\b", t):
        return Intent("time", text=text)
    if re.search(r"\b(date|day is it|today)\b", t):
        return Intent("date", text=text)
    if re.search(r"\b(weather|temperature|rain|hot|cold)\b", t):
        return Intent("weather", text=text)
    if re.search(r"\bwho am i\b|\bdo you know me\b|\brecogni[sz]e me\b", t):
        return Intent("identity", text=text)
    if re.search(r"\b(sleep|goodbye|good night|bye|screen off)\b", t):
        return Intent("sleep", text=text)
    if re.search(r"\b(wake up|screen on|hello|hi)\b", t):
        return Intent("wake", text=text)
    if re.search(r"\b(help|what can you do)\b", t):
        return Intent("help", text=text)

    return Intent("unknown", text=text)
