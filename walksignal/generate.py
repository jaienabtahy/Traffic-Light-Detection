"""Export generated scenes as JPEGs plus COCO-format labels.

    python -m walksignal.generate --count 1000 --out dataset
"""
import argparse
import json
import os

import cv2

from . import CLASSES, INPUT_SIZE
from .synth import make_scene


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--count", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="dataset")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "images"), exist_ok=True)
    images, notes = [], []
    for i in range(a.count):
        img, boxes, classes, _ = make_scene(a.seed + i)
        name = f"{a.seed + i:07d}.jpg"
        cv2.imwrite(os.path.join(a.out, "images", name), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        images.append({"id": i, "file_name": name, "width": INPUT_SIZE, "height": INPUT_SIZE})
        for (x1, y1, x2, y2), c in zip(boxes.tolist(), classes.tolist()):
            w, h = x2 - x1, y2 - y1
            notes.append({"id": len(notes) + 1, "image_id": i, "category_id": c + 1,
                          "bbox": [round(v, 2) for v in (x1, y1, w, h)], "area": round(w * h, 2), "iscrowd": 0})
    with open(os.path.join(a.out, "annotations.json"), "w") as f:
        json.dump({"images": images, "annotations": notes,
                   "categories": [{"id": i + 1, "name": n} for i, n in enumerate(CLASSES)]}, f)
    print(f"{a.count} images, {len(notes)} signals -> {a.out}")


if __name__ == "__main__":
    main()
