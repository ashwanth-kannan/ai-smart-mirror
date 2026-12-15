"""User profiles and the greeting shown when someone stands in front of the mirror."""

from __future__ import annotations

from datetime import datetime

from .config import UserProfile


def part_of_day(now: datetime) -> str:
    hour = now.hour
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    return "night"


def greeting(profile: UserProfile | None, now: datetime | None = None) -> str:
    now = now or datetime.now()
    name = profile.display_name if profile else "there"
    pod = part_of_day(now)
    if pod == "night":
        return f"Hello, {name}. It is late, get some rest."
    return f"Good {pod}, {name}."


class ProfileStore:
    """Looks up a profile by the id the face recogniser returns."""

    def __init__(self, profiles: dict[str, UserProfile]):
        self._profiles = dict(profiles)
        self._profiles.setdefault("guest", UserProfile("guest", "there", ["clock"]))

    def get(self, user_id: str | None) -> UserProfile:
        if user_id and user_id in self._profiles:
            return self._profiles[user_id]
        return self._profiles["guest"]

    def ids(self) -> list[str]:
        return [u for u in self._profiles if u != "guest"]
