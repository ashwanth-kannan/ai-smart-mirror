"""Stores face embeddings for each enrolled user and matches new faces.

Kept separate from the camera code so it can be tested with plain NumPy.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np


def _normalise(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32).reshape(-1)
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


class FaceDatabase:
    def __init__(self, threshold: float = 0.363):
        self.threshold = threshold
        self._embeddings: dict[str, list[np.ndarray]] = {}

    def add(self, user_id: str, embedding: np.ndarray) -> None:
        self._embeddings.setdefault(user_id, []).append(_normalise(embedding))

    def users(self) -> list[str]:
        return sorted(self._embeddings)

    def count(self, user_id: str) -> int:
        return len(self._embeddings.get(user_id, []))

    def match(self, embedding: np.ndarray) -> tuple[str | None, float]:
        """Return (user_id, cosine similarity) of the best match.

        user_id is None when no stored face is close enough.
        """
        query = _normalise(embedding)
        best_user, best_score = None, -1.0
        for user_id, vectors in self._embeddings.items():
            score = max(float(np.dot(query, v)) for v in vectors)
            if score > best_score:
                best_user, best_score = user_id, score
        if best_score < self.threshold:
            return None, best_score
        return best_user, best_score

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        arrays = {
            f"{user}__{i}": vec
            for user, vectors in self._embeddings.items()
            for i, vec in enumerate(vectors)
        }
        np.savez(path, **arrays)

    @classmethod
    def load(cls, path: str | Path, threshold: float = 0.363) -> "FaceDatabase":
        db = cls(threshold)
        path = Path(path)
        if not path.exists():
            return db
        with np.load(path) as data:
            for key in data.files:
                user = key.rsplit("__", 1)[0]
                db.add(user, data[key])
        return db
