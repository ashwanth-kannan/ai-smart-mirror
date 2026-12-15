"""Add a person's face to the mirror.

    python scripts/enroll_face.py ashwanth            # use the camera
    python scripts/enroll_face.py ashwanth photos/*.jpg  # use saved photos

With the camera, look at it and press SPACE a few times from slightly
different angles; press Q to finish. Add the same user id under `users:` in
config.yaml to give them a name and their own widgets.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402

from smart_mirror.config import load_config  # noqa: E402
from smart_mirror.face_db import FaceDatabase  # noqa: E402
from smart_mirror.face_id import FaceRecognizer  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("user_id")
    ap.add_argument("images", nargs="*", help="photos to use instead of the camera")
    ap.add_argument("--config", default="config.yaml")
    args = ap.parse_args()

    cfg = load_config(args.config)
    face = cfg.face
    db_path = cfg.path(face.get("database", "data/faces.npz"))
    db = FaceDatabase.load(db_path, float(face.get("match_threshold", 0.363)))
    rec = FaceRecognizer(cfg.path(face["detector_model"]), cfg.path(face["recognizer_model"]))

    added = 0
    if args.images:
        for img_path in args.images:
            frame = cv2.imread(img_path)
            emb = rec.embed(frame) if frame is not None else None
            if emb is None:
                print(f"No face found in {img_path}")
                continue
            db.add(args.user_id, emb)
            added += 1
    else:
        cap = cv2.VideoCapture(cfg.camera_index)
        print("SPACE = capture, Q = finish")
        while True:
            ok, frame = cap.read()
            if not ok:
                print("Could not read from the camera")
                break
            face_box = rec.largest_face(frame)
            if face_box is not None:
                x, y, w, h = map(int, face_box[:4])
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, f"{args.user_id}: {added} captured", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow("Enrol face", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord(" "):
                emb = rec.embed(frame)
                if emb is None:
                    print("No face in view, try again")
                else:
                    db.add(args.user_id, emb)
                    added += 1
            elif key in (ord("q"), 27):
                break
        cap.release()
        cv2.destroyAllWindows()

    if added:
        db.save(db_path)
    print(f"Saved {added} new sample(s) for {args.user_id}; "
          f"{db.count(args.user_id)} in total. Database: {db_path}")
    return 0 if added else 1


if __name__ == "__main__":
    sys.exit(main())
