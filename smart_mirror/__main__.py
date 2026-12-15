"""Run the mirror.

    python -m smart_mirror                 # full mirror: camera, microphone, display
    python -m smart_mirror --demo          # keyboard instead of microphone, no camera
    python -m smart_mirror --demo --headless   # no display either (prints to the terminal)

In --demo mode, type a sentence and press Enter as if you had said it. Type
"/face ashwanth" to pretend a user stepped in front of the mirror, "/face" to
pretend they left, and "/quit" to stop.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time

from .app import MirrorApp
from .config import load_config
from .smarthome import build_smart_home


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="smart_mirror", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--demo", action="store_true", help="keyboard input, no camera or microphone")
    ap.add_argument("--headless", action="store_true", help="print to the terminal instead of a window")
    ap.add_argument("--no-weather", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_config(args.config)

    if args.headless:
        from .ui import ConsoleUI
        ui = ConsoleUI()
    else:
        from .ui import TkMirrorUI
        ui = TkMirrorUI(fullscreen=cfg.fullscreen)

    weather_fn = None
    if not args.no_weather and cfg.location.get("latitude") is not None:
        from .weather import fetch_weather
        loc = cfg.location
        weather_fn = lambda: fetch_weather(loc["latitude"], loc["longitude"], loc.get("name", ""))

    speaker = None
    if not args.demo and cfg.voice.get("speak_replies", True):
        from .voice import Speaker
        speaker = Speaker()

    smart_home = build_smart_home(cfg)
    app = MirrorApp(cfg, ui, smart_home, speaker=speaker, weather_fn=weather_fn,
                    require_wake_word=not args.demo)

    threads = []
    if args.demo:
        from .voice import KeyboardListener

        def on_line(line: str) -> None:
            if line == "/quit":
                app.post_quit()
            elif line.startswith("/face"):
                parts = line.split(maxsplit=1)
                app.post_face(parts[1].strip() if len(parts) > 1 else None)
            else:
                app.post_speech(line)

        threads.append(KeyboardListener(on_line, on_eof=app.post_quit))
        print("Demo mode. Type a command, '/face <user>', '/face' or '/quit'.", flush=True)
    else:
        from .face_db import FaceDatabase
        from .face_id import FaceRecognizer, FaceWatcher
        from .voice import VoskListener

        face = cfg.face
        db = FaceDatabase.load(cfg.path(face.get("database", "data/faces.npz")),
                               threshold=float(face.get("match_threshold", 0.363)))
        if not db.users():
            logging.warning("No faces enrolled yet. Run scripts/enroll_face.py first.")
        recognizer = FaceRecognizer(cfg.path(face["detector_model"]), cfg.path(face["recognizer_model"]))
        threads.append(FaceWatcher(recognizer, db, app.post_face, cfg.camera_index,
                                   cfg.camera_interval, cfg.away_after_seconds))
        threads.append(VoskListener(cfg.path(cfg.voice.get("vosk_model", "models/vosk-model")),
                                    app.post_speech, int(cfg.voice.get("sample_rate", 16000))))

    for t in threads:
        t.start()

    try:
        if args.headless:
            while not app.stopped.is_set():
                app.tick()
                time.sleep(0.2)
        else:
            def tick() -> None:
                app.tick()
                if app.stopped.is_set():
                    ui.root.quit()
            ui.every(200, tick)
            ui.mainloop()
            try:
                ui.root.destroy()
            except Exception:
                pass  # the window was already closed
    except KeyboardInterrupt:
        pass
    finally:
        for t in threads:
            stop = getattr(t, "stop", None)
            if stop:
                stop()
        smart_home.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
