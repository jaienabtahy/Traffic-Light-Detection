"""Score the model.

    python -m walksignal.evaluate                       # 1,000 unseen generated scenes
    python -m walksignal.evaluate --photos real_photos  # your own photos

For photos, sort them into real_photos/walk, real_photos/dont_walk and
(optionally) real_photos/none. The score is how often the most confident
detection in a photo gives the right answer. Boxes are not checked.
"""
import argparse
import json
import os

import cv2
import numpy as np

from . import CLASSES
from .detect import DEFAULT_MODEL, IMAGES, Detector
from .metrics import average_precision, match, precision_recall
from .model import decode
from .synth import make_scene
from .train import TEST_SEED

SIZES = (("small", 0, 32), ("medium", 32, 80), ("large", 80, 1e9))


def synthetic(model, count, threshold):
    matches, truth = {c: [] for c in range(2)}, {c: 0 for c in range(2)}
    recall = {}
    empty = false_alarms = 0
    for start in range(0, count, 32):
        scenes = [make_scene(TEST_SEED + i) for i in range(start, min(start + 32, count))]
        preds = model(np.stack([s[0] for s in scenes]).astype(np.float32), training=False).numpy()
        for (_, boxes, classes, night), pred in zip(scenes, preds):
            dets = decode(pred, 0.05)
            sure = dets[dets[:, 4] >= threshold]
            if not len(boxes):
                empty += 1
                false_alarms += len(sure) > 0
            for c in range(2):
                m, n = match(dets, boxes, classes, c)
                matches[c] += m
                truth[c] += n
            for b, c in zip(boxes, classes):
                found = any(h for _, h in match(sure, b[None], np.array([c]), c)[0])
                height = b[3] - b[1]
                size = next(n for n, lo, hi in SIZES if lo <= height < hi)
                for key in (size, "night" if night else "day"):
                    recall.setdefault(key, []).append(found)
    out = {"scenes": count, "threshold": threshold}
    for c, name in enumerate(CLASSES):
        p, r = precision_recall(matches[c], truth[c], threshold)
        out[name] = {"signals": truth[c], "AP50": average_precision(matches[c], truth[c]), "precision": p, "recall": r}
    out["mAP50"] = float(np.mean([out[n]["AP50"] for n in CLASSES]))
    out["recall_by"] = {k: {"signals": len(v), "recall": float(np.mean(v))} for k, v in sorted(recall.items())}
    out["false_alarm_rate_on_empty_scenes"] = {"scenes": empty, "rate": false_alarms / max(empty, 1)}
    return out


def photos(detector, root):
    out = {}
    for i, name in enumerate((*CLASSES, "none")):
        folder = os.path.join(root, name)
        files = [f for f in sorted(os.listdir(folder)) if f.lower().endswith(IMAGES)] if os.path.isdir(folder) else []
        right = 0
        for f in files:
            img = cv2.imread(os.path.join(folder, f))
            if img is None:
                raise SystemExit(f"could not read {os.path.join(folder, f)}")
            d = detector(img)
            answer = 2 if not len(d) else int(d[d[:, 4].argmax(), 5])
            right += answer == i
            if answer != i:
                print(f"wrong: {name}/{f} -> {(*CLASSES, 'none')[answer]}")
        if files:
            out[name] = {"photos": len(files), "correct": right}
    if not out:
        raise SystemExit(f"no photos found in {root}/walk, {root}/dont_walk or {root}/none")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--scenes", type=int, default=1000)
    ap.add_argument("--min-score", type=float, default=0.5)
    ap.add_argument("--photos")
    ap.add_argument("--json", help="also save the scores here")
    a = ap.parse_args()
    d = Detector(a.model, a.min_score)
    result = photos(d, a.photos) if a.photos else synthetic(d.model, a.scenes, a.min_score)
    text = json.dumps(result, indent=2)
    print(text)
    if a.json:
        with open(a.json, "w") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
