"""Find pedestrian signals in a photo, video, or webcam.

    python -m walksignal.detect photo.jpg
    python -m walksignal.detect clip.mp4 --out result.mp4
    python -m walksignal.detect 0                  # webcam
"""
import argparse
import os

import cv2
import numpy as np

from . import INPUT_SIZE, LABELS
from .model import decode, nms

DEFAULT_MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "walksignal.keras")
COLORS = ((90, 220, 60), (50, 60, 240))
IMAGES = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def windows(w, h, tiles):
    """Square crops to run: the whole frame, then (if asked) overlapping close-ups."""
    out = [(0, 0, max(w, h))]
    if tiles > 1:
        side = int(np.ceil(max(w, h) / tiles * 1.25))
        for y in _starts(h, side):
            for x in _starts(w, side):
                out.append((x, y, side))
    return out


def _starts(length, side):
    if length <= side:
        return [0]
    n = int(np.ceil((length - side) / (side * 0.75))) + 1
    return [int(v) for v in np.linspace(0, length - side, n)]


class Detector:
    def __init__(self, model=DEFAULT_MODEL, min_score=0.5, tiles=2):
        import tensorflow as tf
        self.model = tf.keras.models.load_model(model, compile=False)
        self.min_score, self.tiles = min_score, tiles

    def __call__(self, bgr):
        """Return rows of x1 y1 x2 y2 score class, in pixels of the input image."""
        h, w = bgr.shape[:2]
        wins, batch = windows(w, h, self.tiles), []
        for x, y, side in wins:
            crop = bgr[y:y + side, x:x + side]
            k = INPUT_SIZE / side
            small = cv2.resize(crop, (max(1, round(crop.shape[1] * k)), max(1, round(crop.shape[0] * k))),
                               interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
            canvas = np.full((INPUT_SIZE, INPUT_SIZE, 3), 114, np.float32)
            canvas[:small.shape[0], :small.shape[1]] = small
            batch.append(canvas)
        rows = []
        for (x, y, side), pred in zip(wins, self.model(np.stack(batch), training=False).numpy()):
            d = decode(pred, self.min_score)
            d[:, :4] = d[:, :4] * side / INPUT_SIZE + (x, y, x, y)
            rows.append(d)
        d = nms(np.concatenate(rows))
        d[:, [0, 2]] = d[:, [0, 2]].clip(0, w)
        d[:, [1, 3]] = d[:, [1, 3]].clip(0, h)
        return d


def draw(bgr, dets):
    out = bgr.copy()
    t = max(1, round(max(bgr.shape[:2]) / 500))
    for x1, y1, x2, y2, score, c in dets:
        p, q, color = (int(x1), int(y1)), (int(x2), int(y2)), COLORS[int(c)]
        cv2.rectangle(out, p, q, color, t + 1)
        text = f"{LABELS[int(c)]} {score:.0%}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.45 * t, t)
        top = p[1] - th - 8 if p[1] > th + 8 else q[1]
        left = max(0, min(p[0], out.shape[1] - tw - 6))
        cv2.rectangle(out, (left, top), (left + tw + 6, top + th + 8), color, -1)
        cv2.putText(out, text, (left + 3, top + th + 3), cv2.FONT_HERSHEY_SIMPLEX, 0.45 * t, (255, 255, 255), t, cv2.LINE_AA)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="image, video file, stream URL, or webcam number")
    ap.add_argument("--out", help="where to save the result (default: <name>_detected)")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--min-score", type=float, default=0.5)
    ap.add_argument("--tiles", type=int, default=2, help="1 = faster; 3+ finds smaller, farther signals")
    a = ap.parse_args()
    detector = Detector(a.model, a.min_score, a.tiles)
    base, ext = os.path.splitext(a.source)

    if ext.lower() in IMAGES:
        img = cv2.imread(a.source)
        if img is None:
            ap.error(f"could not read {a.source}")
        dets = detector(img)
        for x1, y1, x2, y2, s, c in dets:
            print(f"{LABELS[int(c)]:<10} {s:.2f}  box=({x1:.0f}, {y1:.0f}, {x2:.0f}, {y2:.0f})")
        if not len(dets):
            print("no pedestrian signal found")
        out = a.out or base + "_detected" + ext
        if not cv2.imwrite(out, draw(img, dets)):
            ap.error(f"could not write {out}")
        print("saved", out)
        return

    live = a.source.isdigit()
    cap = cv2.VideoCapture(int(a.source) if live else a.source)
    if not cap.isOpened():
        ap.error(f"could not open {a.source}")
    out = a.out or (None if live or "://" in a.source else base + "_detected.mp4")
    writer, frames = None, 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = draw(frame, detector(frame))
            frames += 1
            if out:
                if writer is None:
                    size = (frame.shape[1], frame.shape[0])
                    writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), cap.get(cv2.CAP_PROP_FPS) or 30, size)
                writer.write(frame)
            else:
                cv2.imshow("walk signal (q to quit)", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        if writer:
            writer.release()
    print(f"{frames} frames" + (f", saved {out}" if out else ""))


if __name__ == "__main__":
    main()
