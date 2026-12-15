import numpy as np

from smart_mirror.face_db import FaceDatabase


def test_match_and_reject(tmp_path):
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=128), rng.normal(size=128)
    db = FaceDatabase(threshold=0.5)
    db.add("ashwanth", a)
    db.add("guest_b", b)

    user, score = db.match(a + rng.normal(scale=0.1, size=128))
    assert user == "ashwanth" and score > 0.9

    stranger = rng.normal(size=128)
    user, _ = db.match(stranger)
    assert user is None

    path = tmp_path / "faces.npz"
    db.save(path)
    loaded = FaceDatabase.load(path, threshold=0.5)
    assert loaded.users() == ["ashwanth", "guest_b"]
    assert loaded.match(a)[0] == "ashwanth"


def test_load_missing_file(tmp_path):
    assert FaceDatabase.load(tmp_path / "none.npz").users() == []
