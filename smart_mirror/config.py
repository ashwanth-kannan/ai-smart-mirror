"""Load and validate the mirror's YAML configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class Device:
    name: str
    topic: str
    aliases: list[str] = field(default_factory=list)
    payload_on: str = "ON"
    payload_off: str = "OFF"


@dataclass
class UserProfile:
    user_id: str
    display_name: str
    widgets: list[str] = field(default_factory=lambda: ["clock"])


@dataclass
class Config:
    raw: dict[str, Any]
    base_dir: Path

    # Mirror
    @property
    def wake_word(self) -> str:
        return str(self.raw.get("mirror", {}).get("wake_word", "mirror")).lower()

    @property
    def fullscreen(self) -> bool:
        return bool(self.raw.get("mirror", {}).get("fullscreen", True))

    @property
    def away_after_seconds(self) -> float:
        return float(self.raw.get("mirror", {}).get("away_after_seconds", 20))

    # Location / weather
    @property
    def location(self) -> dict[str, Any]:
        return self.raw.get("location", {})

    # Camera / face recognition
    @property
    def camera_index(self) -> int:
        return int(self.raw.get("camera", {}).get("index", 0))

    @property
    def camera_interval(self) -> float:
        return float(self.raw.get("camera", {}).get("check_every_seconds", 1.0))

    def path(self, value: str) -> Path:
        """Resolve a path from the config relative to the config file."""
        p = Path(value)
        return p if p.is_absolute() else self.base_dir / p

    @property
    def face(self) -> dict[str, Any]:
        return self.raw.get("face_recognition", {})

    # Voice
    @property
    def voice(self) -> dict[str, Any]:
        return self.raw.get("voice", {})

    # Users
    def users(self) -> dict[str, UserProfile]:
        out: dict[str, UserProfile] = {}
        for user_id, data in (self.raw.get("users") or {}).items():
            data = data or {}
            out[user_id] = UserProfile(
                user_id=user_id,
                display_name=str(data.get("display_name", user_id.title())),
                widgets=list(data.get("widgets", ["clock"])),
            )
        if "guest" not in out:
            out["guest"] = UserProfile("guest", "there", ["clock"])
        return out

    # Smart home
    @property
    def smart_home(self) -> dict[str, Any]:
        return self.raw.get("smart_home", {})

    def devices(self) -> dict[str, Device]:
        out: dict[str, Device] = {}
        for name, data in (self.smart_home.get("devices") or {}).items():
            data = data or {}
            if "topic" not in data:
                raise ValueError(f"smart_home.devices.{name} needs a 'topic'")
            out[name] = Device(
                name=name,
                topic=str(data["topic"]),
                aliases=[str(a).lower() for a in data.get("aliases", [name])],
                payload_on=str(data.get("payload_on", "ON")),
                payload_off=str(data.get("payload_off", "OFF")),
            )
        return out


def load_config(path: str | Path) -> Config:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Copy config.example.yaml to config.yaml and edit it."
        )
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"{path} must contain a YAML mapping at the top level")
    return Config(raw=raw, base_dir=path.resolve().parent)
