"""A small single-shot detector: one center heatmap per class, plus a box."""
import numpy as np

from . import CLASSES, INPUT_SIZE, STRIDE

GRID = INPUT_SIZE // STRIDE


def build_model():
    import tensorflow as tf
    L = tf.keras.layers

    def conv(x, ch, stride=1, k=3):
        x = L.Conv2D(ch, k, stride, "same", use_bias=False)(x)
        return L.ReLU()(L.BatchNormalization(momentum=0.95)(x))

    inp = L.Input((INPUT_SIZE, INPUT_SIZE, 3), name="image")  # BGR, 0-255
    x = L.Rescaling(1 / 127.5, -1)(inp)
    x = conv(x, 16, 2)
    x = conv(x, 32, 2)
    p3 = conv(conv(x, 64, 2), 64)
    p4 = conv(conv(p3, 96, 2), 96)
    p5 = conv(conv(p4, 128, 2), 128)
    x = conv(L.Concatenate()([L.UpSampling2D()(p5), p4]), 96)
    x = conv(L.Concatenate()([L.UpSampling2D()(x), p3]), 64)
    x = conv(x, 64)
    bias = tf.keras.initializers.Constant(-4.0)  # start by predicting "nothing here"
    heat = L.Conv2D(len(CLASSES), 1, activation="sigmoid", bias_initializer=bias)(x)
    box = L.Conv2D(4, 1)(x)
    return tf.keras.Model(inp, L.Concatenate(name="heat_box", dtype="float32")([heat, box]))


def encode(boxes, classes):
    """Boxes -> training target [GRID, GRID, classes + 4 box values + 1 mask]."""
    k = len(CLASSES)
    t = np.zeros((GRID, GRID, k + 5), np.float32)
    ys, xs = np.mgrid[:GRID, :GRID]
    for (x1, y1, x2, y2), c in zip(boxes, classes):
        cx, cy = (x1 + x2) / 2 / STRIDE, (y1 + y2) / 2 / STRIDE
        w, h = (x2 - x1) / STRIDE, (y2 - y1) / STRIDE
        i, j = min(int(cx), GRID - 1), min(int(cy), GRID - 1)
        sigma = max(0.5, min(w, h) / 8)
        spot = np.exp(-((xs - i) ** 2 + (ys - j) ** 2) / (2 * sigma ** 2))
        t[..., c] = np.maximum(t[..., c], spot)
        t[j, i, k:] = (cx - i, cy - j, np.log(w), np.log(h), 1)
    return t


def loss_fn(y_true, y_pred):
    """CenterNet focal loss on the heatmap + L1 on the box at each center."""
    import tensorflow as tf
    k = len(CLASSES)
    t, p = y_true[..., :k], tf.clip_by_value(y_pred[..., :k], 1e-4, 1 - 1e-4)
    is_center = tf.cast(t >= 0.999, tf.float32)
    pos = is_center * (1 - p) ** 2 * tf.math.log(p)
    neg = (1 - is_center) * (1 - t) ** 4 * p ** 2 * tf.math.log(1 - p)
    mask = y_true[..., -1:]
    n = tf.reduce_sum(mask) + 1
    l1 = tf.reduce_sum(tf.abs(y_true[..., k:k + 4] - y_pred[..., k:]) * mask)
    return -(tf.reduce_sum(pos) + tf.reduce_sum(neg)) / n + 0.5 * l1 / n


def iou(box, boxes):
    x1, y1 = np.maximum(box[0], boxes[:, 0]), np.maximum(box[1], boxes[:, 1])
    x2, y2 = np.minimum(box[2], boxes[:, 2]), np.minimum(box[3], boxes[:, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = (box[2] - box[0]) * (box[3] - box[1])
    return inter / (area + (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1]) - inter + 1e-9)


def nms(dets, threshold=0.45):
    """Keep the best of overlapping detections. Rows: x1 y1 x2 y2 score class.

    Runs across classes: one signal head can't be both WALK and DON'T WALK.
    """
    dets = dets[np.argsort(-dets[:, 4])]
    keep = []
    while len(dets):
        keep.append(dets[0])
        dets = dets[1:][iou(dets[0], dets[1:]) < threshold]
    return np.array(keep, np.float32).reshape(-1, 6)


def decode(pred, min_score=0.3):
    """One model output [GRID, GRID, classes + 4] -> rows x1 y1 x2 y2 score class."""
    k = len(CLASSES)
    heat = pred[..., :k]
    best = heat.max(-1)
    padded = np.pad(best, 1)
    peak = np.max([padded[1 + dy:1 + dy + GRID, 1 + dx:1 + dx + GRID]
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)
    js, is_ = np.where((best >= min_score) & (best >= peak))
    rows = []
    for j, i in zip(js, is_):
        dx, dy, lw, lh = pred[j, i, k:]
        cx, cy = (i + dx) * STRIDE, (j + dy) * STRIDE
        w, h = np.exp(np.clip([lw, lh], -3, np.log(GRID * 1.2))) * STRIDE
        rows.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, best[j, i], heat[j, i].argmax()))
    return nms(np.array(rows, np.float32).reshape(-1, 6))
