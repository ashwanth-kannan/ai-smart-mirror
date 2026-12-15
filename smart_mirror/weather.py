"""Current weather from Open-Meteo (free, no API key)."""

from __future__ import annotations

import logging

log = logging.getLogger(__name__)

API_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather codes used by Open-Meteo, grouped into short labels.
_CODES = {
    0: "Clear",
    1: "Mostly clear", 2: "Partly cloudy", 3: "Cloudy",
    45: "Fog", 48: "Fog",
    51: "Drizzle", 53: "Drizzle", 55: "Drizzle", 56: "Drizzle", 57: "Drizzle",
    61: "Rain", 63: "Rain", 65: "Heavy rain", 66: "Rain", 67: "Rain",
    71: "Snow", 73: "Snow", 75: "Snow", 77: "Snow",
    80: "Showers", 81: "Showers", 82: "Heavy showers",
    85: "Snow showers", 86: "Snow showers",
    95: "Thunderstorm", 96: "Thunderstorm", 99: "Thunderstorm",
}


def describe(code: int) -> str:
    return _CODES.get(int(code), "Unknown")


def format_weather(data: dict, place: str = "") -> str:
    current = data["current"]
    temp = round(float(current["temperature_2m"]))
    label = describe(current["weather_code"])
    where = f"{place}: " if place else ""
    return f"{where}{temp}°C, {label}"


def fetch_weather(latitude: float, longitude: float, place: str = "", timeout: float = 5.0) -> str | None:
    import requests

    try:
        resp = requests.get(
            API_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,weather_code",
                "timezone": "auto",
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        return format_weather(resp.json(), place)
    except Exception as exc:  # network errors should never crash the mirror
        log.warning("Weather update failed: %s", exc)
        return None
