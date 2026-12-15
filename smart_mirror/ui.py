"""What the mirror shows.

TkMirrorUI draws white text on a black, full-screen window, so that only the
text shows through the two-way mirror. ConsoleUI prints the same updates and is
used with --headless (for example over SSH or in tests).
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable


class ConsoleUI:
    def __init__(self) -> None:
        self._last: dict[str, str] = {}
        self._on_close: Callable[[], None] | None = None

    def set(self, field: str, value: str) -> None:
        if self._last.get(field) != value:
            self._last[field] = value
            print(f"[{field}] {value}", flush=True)

    def show_widgets(self, widgets: list[str]) -> None:
        self.set("widgets", ", ".join(widgets) or "none")

    def sleep(self, asleep: bool) -> None:
        self.set("screen", "off" if asleep else "on")

    def every(self, ms: int, fn: Callable[[], None]) -> None:
        # Console mode has no event loop of its own; App.run_console drives it.
        pass

    def on_close(self, fn: Callable[[], None]) -> None:
        self._on_close = fn

    def get(self, field: str) -> str | None:
        return self._last.get(field)


class TkMirrorUI:
    def __init__(self, fullscreen: bool = True) -> None:
        import tkinter as tk

        self.tk = tk
        self.root = tk.Tk()
        self.root.title("AI Smart Mirror")
        self.root.configure(bg="black")
        self.root.config(cursor="none")
        if fullscreen:
            self.root.attributes("-fullscreen", True)
        else:
            self.root.geometry("800x1280")

        def label(size: int, anchor: str, **place) -> "tk.Label":
            lbl = tk.Label(self.root, text="", fg="white", bg="black",
                           font=("Helvetica", size), anchor=anchor, justify="left")
            lbl.place(**place)
            return lbl

        self.labels = {
            "clock": label(64, "nw", relx=0.04, rely=0.03),
            "date": label(24, "nw", relx=0.04, rely=0.12),
            "weather": label(28, "ne", relx=0.96, rely=0.03, anchor="ne"),
            "greeting": label(40, "center", relx=0.5, rely=0.55, anchor="center"),
            "heard": label(18, "center", relx=0.5, rely=0.88, anchor="center"),
            "reply": label(22, "center", relx=0.5, rely=0.93, anchor="center"),
        }
        self._widgets = ["clock", "weather"]
        self._asleep = False
        self.root.bind("<Escape>", lambda e: self._close())

    def set(self, field: str, value: str) -> None:
        lbl = self.labels.get(field)
        if lbl is not None:
            lbl.config(text=value)

    def show_widgets(self, widgets: list[str]) -> None:
        self._widgets = widgets
        self._refresh_visibility()

    def sleep(self, asleep: bool) -> None:
        self._asleep = asleep
        self._refresh_visibility()

    def _refresh_visibility(self) -> None:
        # The date belongs to the clock widget; greeting and replies always show.
        widget_for = {"clock": "clock", "date": "clock", "weather": "weather"}
        for name, lbl in self.labels.items():
            widget = widget_for.get(name)
            hidden = self._asleep or (widget is not None and widget not in self._widgets)
            lbl.config(fg="black" if hidden else "white")

    def every(self, ms: int, fn: Callable[[], None]) -> None:
        def tick() -> None:
            fn()
            self.root.after(ms, tick)
        self.root.after(0, tick)

    def on_close(self, fn: Callable[[], None]) -> None:
        self._on_close = fn
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _close(self) -> None:
        if getattr(self, "_on_close", None):
            self._on_close()
        self.root.destroy()

    def mainloop(self) -> None:
        self.root.mainloop()


def clock_text(now: datetime | None = None) -> tuple[str, str]:
    now = now or datetime.now()
    return now.strftime("%H:%M"), now.strftime("%A, %d %B")
