"""Detection scoring."""
import numpy as np

from .model import iou


def match(dets, boxes, classes, cls, iou_threshold=0.5):
    """Greedily match one image's detections of `cls`. Returns [(score, correct)], n_truth."""
    truth = boxes[classes == cls]
    used, out = set(), []
    mine = dets[dets[:, 5] == cls]
    for d in mine[np.argsort(-mine[:, 4])]:
        hit = False
        if len(truth):
            overlaps = iou(d, truth)
            for j in np.argsort(-overlaps):
                if overlaps[j] < iou_threshold:
                    break
                if j not in used:
                    used.add(j)
                    hit = True
                    break
        out.append((float(d[4]), hit))
    return out, len(truth)


def average_precision(matches, n_truth):
    """Area under the precision-recall curve (all-points interpolation)."""
    if n_truth == 0:
        return float("nan")
    if not matches:
        return 0.0
    hits = np.array([h for _, h in sorted(matches, key=lambda m: -m[0])], float)
    tp = np.cumsum(hits)
    recall, precision = tp / n_truth, tp / np.arange(1, len(hits) + 1)
    precision = np.maximum.accumulate(precision[::-1])[::-1]
    return float(np.sum(np.diff(np.concatenate([[0], recall])) * precision))


def precision_recall(matches, n_truth, threshold):
    kept = [h for s, h in matches if s >= threshold]
    tp = sum(kept)
    return tp / max(len(kept), 1), tp / max(n_truth, 1)
