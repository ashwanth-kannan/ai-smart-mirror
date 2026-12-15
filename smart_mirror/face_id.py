"""Face detection and recognition with OpenCV (YuNet detector + SFace recogniser).

Both models are small ONNX files that run on a Raspberry Pi CPU. Download them
with scripts/download_models.sh.
"""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Callable

import numpy as np

from .face_db import FaceDatabase

log = logging.getLogger(__name__)


class FaceRecognizer:
    def __init__(self, detector_model: str | Path, recognizer_model: str | Path,
                 score_threshold: float = 0.9):
        import cv2

        for p in (detector_model, recognizer_model):
            if not Path(p).exists():
                raise FileNotFoundError(f"Model not found: {p}. Run scripts/download_models.sh")
        self._cv2 = cv2
        self.detector = cv2.FaceDetectorYN.create(
            str(detector_model), "", (320, 320), score_threshold, 0.3, 5000
        )
        self.recognizer = cv2.FaceRecognizerSF.create(str(recognizer_model), "")

    def largest_face(self, frame: np.ndarray) -> np.ndarray | None:
        h, w = frame.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(frame)
        if faces is None or len(faces) == 0:
            return None
        # Each row: x, y, w, h, 5 landmarks (10 values), score
        return max(faces, key=lambda f: f[2] * f[3])

    def embed(self, frame: np.ndarray) -> np.ndarray | None:
        face = self.largest_face(frame)
        if face is None:
            return None
        aligned = self.recognizer.alignCrop(frame, face)
        return self.recognizer.feature(aligned).reshape(-1)


class FaceWatcher(threading.Thread):
    """Reads the camera in the background and reports who is in front of the mirror.

    on_change(user_id) is called with a user id when someone is recognised,
    "guest" for an unknown face, and None when nobody has been seen for
    away_after seconds.
    """

    def __init__(self, recognizer: FaceRecognizer, db: FaceDatabase,
                 on_change: Callable[[str | None], None], camera_index: int = 0,
                 interval: float = 1.0, away_after: float = 20.0):
        super().__init__(daemon=True)
        self.recognizer = recognizer
        self.db = db
        self.on_change = on_change
        self.camera_index = camera_index
        self.interval = interval
        self.away_after = away_after
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        import cv2

        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            log.error("Could not open camera %s; face recognition is off", self.camera_index)
            return
        current: str | None = None
        last_seen = 0.0
        try:
            while not self._stop.is_set():
                ok, frame = cap.read()
                now = time.monotonic()
                if ok:
                    emb = self.recognizer.embed(frame)
                    if emb is not None:
                        user, score = self.db.match(emb)
                        user = user or "guest"
                        last_seen = now
                        if user != current:
                            log.info("Face: %s (similarity %.2f)", user, score)
                            current = user
                            self.on_change(user)
                if current is not None and now - last_seen > self.away_after:
                    current = None
                    self.on_change(None)
                self._stop.wait(self.interval)
        finally:
            cap.release()
