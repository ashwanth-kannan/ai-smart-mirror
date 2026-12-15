"""Smart home control.

Devices are switched by publishing to MQTT topics. This works with Home
Assistant, Tasmota, Zigbee2MQTT and ESP32/ESP8266 boards running a simple MQTT
client. The dry-run backend only records commands, so the mirror can be tested
without any hardware.
"""

from __future__ import annotations

import logging
from typing import Protocol

from .config import Device

log = logging.getLogger(__name__)


class Backend(Protocol):
    def publish(self, topic: str, payload: str) -> None: ...
    def close(self) -> None: ...


class DryRunBackend:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def publish(self, topic: str, payload: str) -> None:
        self.sent.append((topic, payload))
        log.info("[dry run] %s <- %s", topic, payload)

    def close(self) -> None:
        pass


class MqttBackend:
    def __init__(self, host: str, port: int = 1883, username: str = "", password: str = ""):
        import paho.mqtt.client as mqtt  # imported here so dry-run needs no MQTT library

        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ai-smart-mirror")
        if username:
            self._client.username_pw_set(username, password or None)
        self._client.connect(host, port, keepalive=60)
        self._client.loop_start()

    def publish(self, topic: str, payload: str) -> None:
        self._client.publish(topic, payload, qos=1)

    def close(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()


class SmartHome:
    def __init__(self, devices: dict[str, Device], backend: Backend):
        self.devices = devices
        self.backend = backend
        self.state: dict[str, bool] = {name: False for name in devices}

    def aliases(self) -> dict[str, list[str]]:
        return {name: d.aliases for name, d in self.devices.items()}

    def set(self, device_name: str, state: str) -> str:
        """Switch a device. state is "on", "off" or "toggle". Returns a reply."""
        device = self.devices.get(device_name)
        if device is None:
            return f"I don't know a device called {device_name}."
        if state == "toggle":
            turn_on = not self.state[device_name]
        elif state in ("on", "off"):
            turn_on = state == "on"
        else:
            return f"I can't set the {device_name} to {state}."
        payload = device.payload_on if turn_on else device.payload_off
        self.backend.publish(device.topic, payload)
        self.state[device_name] = turn_on
        return f"Turning the {device_name} {'on' if turn_on else 'off'}."

    def close(self) -> None:
        self.backend.close()


def build_smart_home(cfg) -> SmartHome:
    sh = cfg.smart_home
    backend_name = sh.get("backend", "dry_run")
    if backend_name == "mqtt":
        m = sh.get("mqtt", {})
        backend: Backend = MqttBackend(
            host=m.get("host", "localhost"),
            port=int(m.get("port", 1883)),
            username=m.get("username", ""),
            password=m.get("password", ""),
        )
    elif backend_name == "dry_run":
        backend = DryRunBackend()
    else:
        raise ValueError(f"Unknown smart_home.backend: {backend_name}")
    return SmartHome(cfg.devices(), backend)
