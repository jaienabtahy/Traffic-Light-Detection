"""Synthetic street scenes with labeled pedestrian signals.

Everything is drawn in code (no photos, no third-party 3D models), so the
dataset can be regenerated and shared freely. `make_scene(seed)` is
deterministic: the same seed always gives the same image and labels.
"""
import cv2
import numpy as np

from . import INPUT_SIZE

ICON = 256  # icons are drawn once at this size, then scaled


def _capsule(img, p, q, r):
    cv2.line(img, tuple(int(v * ICON) for v in p), tuple(int(v * ICON) for v in q),
             255, max(1, int(2 * r * ICON)), cv2.LINE_AA)


def hand_mask():
    """Raised hand, palm facing the viewer."""
    m = np.zeros((ICON, ICON), np.uint8)
    for (x, top) in ((0.33, 0.20), (0.45, 0.11), (0.57, 0.13), (0.68, 0.23)):
        _capsule(m, (x, top), (x, 0.60), 0.047)
    _capsule(m, (0.86, 0.44), (0.66, 0.68), 0.048)  # thumb
    palm = np.array([[0.285, 0.50], [0.725, 0.50], [0.725, 0.70], [0.64, 0.82],
                     [0.64, 0.93], [0.37, 0.93], [0.37, 0.82], [0.285, 0.70]])
    cv2.fillPoly(m, [(palm * ICON).astype(np.int32)], 255, cv2.LINE_AA)
    return m


def man_mask():
    """Walking person in mid-stride."""
    m = np.zeros((ICON, ICON), np.uint8)
    cv2.circle(m, (int(0.54 * ICON), int(0.13 * ICON)), int(0.075 * ICON), 255, -1, cv2.LINE_AA)
    _capsule(m, (0.52, 0.29), (0.49, 0.54), 0.075)  # torso
    _capsule(m, (0.53, 0.27), (0.66, 0.42), 0.034)  # front arm
    _capsule(m, (0.66, 0.42), (0.78, 0.46), 0.032)
    _capsule(m, (0.48, 0.28), (0.35, 0.40), 0.034)  # back arm
    _capsule(m, (0.35, 0.40), (0.30, 0.53), 0.032)
    _capsule(m, (0.50, 0.55), (0.62, 0.72), 0.046)  # front leg
    _capsule(m, (0.62, 0.72), (0.68, 0.91), 0.040)
    _capsule(m, (0.48, 0.55), (0.42, 0.74), 0.046)  # back leg
    _capsule(m, (0.42, 0.74), (0.28, 0.90), 0.040)
    return m


_HAND, _MAN = hand_mask(), man_mask()


def _stylize(mask, rng):
    """Real signals are solid, LED-dotted, or outlined."""
    style = rng.random()
    if style < 0.4:
        return mask
    if style < 0.8:
        pitch = int(rng.integers(9, 17))
        dots = np.zeros_like(mask)
        r = max(2, int(pitch * rng.uniform(0.3, 0.46)))
        for y in range(pitch // 2, ICON, pitch):
            for x in range(pitch // 2, ICON, pitch):
                if mask[y, x] > 127:
                    cv2.circle(dots, (x, y), r, 255, -1, cv2.LINE_AA)
        return dots
    k = np.ones((3, 3), np.uint8)
    return cv2.subtract(mask, cv2.erode(mask, k, iterations=int(rng.integers(6, 10))))


def _text(img, text, org, scale, color, thickness):
    """Text on a float image (OpenCV only draws text on 8-bit ones)."""
    m = np.zeros(img.shape[:2], np.uint8)
    cv2.putText(m, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, 255, thickness, cv2.LINE_AA)
    m = m.astype(np.float32)[..., None] / 255
    img[:] = img * (1 - m) + np.array(color, np.float32) * m


def _jitter(color, amount, rng):
    return np.clip(np.array(color, float) + rng.uniform(-amount, amount, 3), 0, 255)


def draw_signal(state, rng):
    """Return (bgr, glow, alpha) for one signal head seen straight on.

    state: 0 walk, 1 don't walk, None for a signal that is switched off.
    """
    layout = rng.choice(["overlay", "side", "countdown"], p=[0.35, 0.3, 0.35])
    h = ICON
    w = {"overlay": ICON, "side": int(ICON * 1.45), "countdown": int(ICON * 1.75)}[layout]
    pad = int(rng.uniform(0.06, 0.16) * ICON)
    H, W = h + 2 * pad, w + 2 * pad
    housing = [(25, 25, 25), (40, 170, 215), (45, 60, 40), (95, 95, 95)][
        rng.choice(4, p=[0.45, 0.3, 0.1, 0.15])]
    img = np.full((H, W, 3), _jitter(housing, 18, rng), np.float32)
    face = rng.uniform(4, 42)
    cv2.rectangle(img, (pad, pad), (pad + w, pad + h), (face, face, face), -1)

    lit = np.zeros((H, W, 3), np.float32)

    def put(mask, x, y, size, color, on):
        m = cv2.resize(mask, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        view = (slice(y, y + size), slice(x, x + size))
        c = np.array(color, np.float32)
        if on:
            lit[view] = np.maximum(lit[view], m * c)
        else:  # unlit icon is still faintly visible
            img[view] = img[view] * (1 - m) + m * (img[view] + c * ghost)

    ghost = rng.uniform(0, 0.13)
    red = _jitter((30, 75, 250), 28, rng)
    white = _jitter((240, 245, 245), 14, rng)
    s = int(ICON * rng.uniform(0.86, 0.98))
    hand, man = _stylize(_HAND, rng), _stylize(_MAN, rng)
    if layout == "side":
        s = int(ICON * 0.74)
        y = pad + (h - s) // 2
        put(hand, pad + 2, y, s, red, state == 1)
        put(man, pad + w - s - 2, y, s, white, state == 0)
    else:
        y = pad + (h - s) // 2
        put(hand, pad, y, s, red, state == 1)
        put(man, pad, y, s, white, state == 0)
        if layout == "countdown" and state is not None and rng.random() < (0.55 if state else 0.25):
            text = f"{rng.integers(0, 40):02d}"
            _text(lit, text, (pad + ICON - 6, pad + int(h * 0.68)), 4.6, red, int(rng.integers(14, 26)))

    if rng.random() < 0.35:  # visor shading over the top of the face
        depth = int(rng.uniform(0.05, 0.22) * h)
        img[pad:pad + depth] *= 0.45
        lit[pad:pad + depth] *= 0.6
    return img, lit, np.full((H, W), 255, np.uint8)


# ---------------------------------------------------------------- backgrounds

def _rand_color(rng, lo=20, hi=230):
    return tuple(float(v) for v in rng.uniform(lo, hi, 3))


def _gray(rng, lo, hi, tint=12):
    v = rng.uniform(lo, hi)
    return tuple(float(np.clip(v + d, 0, 255)) for d in rng.uniform(-tint, tint, 3))


def _texture(img, rng, strength):
    n = img.shape[0]
    for cells in (8, 40, 160):
        noise = rng.normal(0, strength / 2, (cells, cells, 1)).astype(np.float32)
        img += cv2.resize(noise, (n, n), interpolation=cv2.INTER_LINEAR)[..., None]


def _traffic_light(img, rng, x, y, s):
    """Hard negative: an ordinary three-lamp traffic light."""
    cv2.rectangle(img, (x, y), (x + s, y + int(2.7 * s)), _gray(rng, 15, 50), -1)
    on = rng.integers(0, 3)
    for i, c in enumerate(((40, 50, 245), (40, 200, 250), (120, 240, 60))):
        c = c if i == on else tuple(v * 0.15 for v in c)
        cv2.circle(img, (x + s // 2, y + int((0.5 + 0.85 * i) * s)), max(1, int(s * 0.33)), c, -1, cv2.LINE_AA)


def _sign(img, rng, x, y, s):
    """Hard negative: street signs, some with white or red writing."""
    c = [(60, 120, 30), (30, 30, 200), (235, 235, 235), (40, 190, 240), (20, 20, 20), (150, 80, 30)][rng.integers(6)]
    kind = rng.integers(3)
    if kind == 0:
        cv2.rectangle(img, (x, y), (x + int(s * rng.uniform(0.8, 2.6)), y + s), c, -1)
    elif kind == 1:
        cv2.circle(img, (x + s // 2, y + s // 2), s // 2, c, -1, cv2.LINE_AA)
    else:
        a = np.arange(8) * np.pi / 4 + np.pi / 8
        pts = np.stack([x + s / 2 + np.cos(a) * s / 2, y + s / 2 + np.sin(a) * s / 2], 1)
        cv2.fillPoly(img, [pts.astype(np.int32)], c, cv2.LINE_AA)
    text = "".join(rng.choice(list("ABCDEFGHKLMNOPRSTW12345"), rng.integers(1, 5)))
    ink = (245, 245, 245) if sum(c) < 400 else _rand_color(rng, 0, 90)
    if rng.random() < 0.25:
        ink = (40, 60, 245)
    _text(img, text, (x + 2, y + int(s * 0.72)), s / 45, ink, max(1, s // 14))


def _street(img, rng, night):
    n = img.shape[0]
    horizon = int(n * rng.uniform(0.35, 0.72))
    if night:
        top, bottom = np.array(_gray(rng, 5, 35)), np.array(_gray(rng, 20, 70))
    else:
        top, bottom = np.array([rng.uniform(150, 245), rng.uniform(120, 215), rng.uniform(70, 200)]), np.array(_gray(rng, 170, 245))
    t = np.linspace(0, 1, n)[:, None, None]
    img[:] = top * (1 - t) + bottom * t

    x = -int(rng.integers(0, 40))
    while x < n:  # buildings with window grids
        w, top_y = int(rng.uniform(0.12, 0.42) * n), int(rng.uniform(-0.1, 0.8) * horizon)
        wall = np.array(_rand_color(rng, 50, 200)) * (0.25 if night else 1)
        cv2.rectangle(img, (x, top_y), (x + w, horizon + 4), tuple(wall), -1)
        step, ww = int(rng.integers(9, 30)), rng.uniform(0.35, 0.7)
        for wy in range(top_y + 4, horizon - 6, step):
            for wx in range(x + 4, x + w - 5, step):
                if night and rng.random() < 0.35:
                    c = (rng.uniform(80, 220), rng.uniform(160, 240), rng.uniform(190, 255))
                else:
                    c = tuple(wall * rng.uniform(0.4, 0.75))
                cv2.rectangle(img, (wx, wy), (wx + int(step * ww), wy + int(step * ww * 1.2)), c, -1)
        x += w

    road = _gray(rng, 25, 60) if night else _gray(rng, 70, 150)
    cv2.rectangle(img, (0, horizon), (n, n), road, -1)
    if rng.random() < 0.7:  # crosswalk
        paint, vx = _gray(rng, 90, 130) if night else _gray(rng, 185, 240), rng.uniform(0, n)
        y0 = horizon + (n - horizon) * rng.uniform(0.2, 0.5)
        y1, step = y0 + (n - y0) * rng.uniform(0.4, 1.0), rng.uniform(18, 50)
        for bx in np.arange(-2 * n, 3 * n, step):
            k = (y0 - horizon) / max(y1 - horizon, 1)
            quad = [[vx + (bx - vx) * k, y0], [vx + (bx + step * .5 - vx) * k, y0], [bx + step * .5, y1], [bx, y1]]
            cv2.fillPoly(img, [np.array(quad, np.int32)], paint, cv2.LINE_AA)
    for _ in range(rng.integers(0, 4)):  # trees
        cx, cy = rng.integers(0, n), int(horizon * rng.uniform(0.4, 1))
        for _ in range(25):
            g = np.array((rng.uniform(20, 70), rng.uniform(60, 150), rng.uniform(30, 110))) * (0.3 if night else 1)
            cv2.circle(img, (int(cx + rng.normal(0, 18)), int(cy + rng.normal(0, 18))), int(rng.integers(3, 13)), tuple(g), -1, cv2.LINE_AA)
    for _ in range(rng.integers(0, 4)):  # cars with lights
        w = int(rng.uniform(0.1, 0.35) * n)
        h, x, y = int(w * 0.35), int(rng.integers(-20, n)), int(horizon + rng.uniform(-0.02, 0.2) * n)
        body = np.array(_rand_color(rng)) * (0.35 if night else 1)
        cv2.rectangle(img, (x, y), (x + w, y + h), tuple(body), -1)
        cv2.rectangle(img, (x + w // 6, y - h // 2), (x + w * 5 // 6, y), tuple(body * 0.5), -1)
        lamp = (40, 40, 240) if rng.random() < 0.5 else (235, 245, 250)
        for lx in (x + w // 10, x + w * 9 // 10):
            cv2.circle(img, (lx, y + h // 3), max(2, h // 7), lamp, -1, cv2.LINE_AA)
        for wx in (x + w // 5, x + w * 4 // 5):
            cv2.circle(img, (wx, y + h), h // 4, (20, 20, 20), -1, cv2.LINE_AA)
    for _ in range(rng.integers(0, 5)):  # people
        x, y, s = int(rng.integers(0, n)), int(horizon + rng.uniform(0, 0.15) * n), int(rng.integers(8, 34))
        dim = 0.35 if night else 1.0
        cv2.ellipse(img, (x, y), (max(2, s // 4), s), 0, 0, 360, tuple(np.array(_rand_color(rng)) * dim), -1, cv2.LINE_AA)
        cv2.circle(img, (x, y - s), max(2, s // 4), tuple(np.array((110.0, 140.0, 190.0)) * dim), -1, cv2.LINE_AA)


def _abstract(img, rng):
    """Random shapes, so the model cannot rely on scenes looking like streets."""
    n = img.shape[0]
    img[:] = _rand_color(rng)
    for _ in range(rng.integers(10, 60)):
        p, q, c = rng.integers(0, n, 2), rng.integers(0, n, 2), _rand_color(rng, 0, 255)
        kind, r = rng.integers(4), int(rng.integers(2, 60))
        if kind == 0:
            cv2.rectangle(img, tuple(map(int, p)), tuple(map(int, q)), c, -1)
        elif kind == 1:
            cv2.circle(img, tuple(map(int, p)), r, c, -1, cv2.LINE_AA)
        elif kind == 2:
            cv2.line(img, tuple(map(int, p)), tuple(map(int, q)), c, int(rng.integers(1, 12)), cv2.LINE_AA)
        else:
            cv2.fillPoly(img, [rng.integers(0, n, (4, 2)).astype(np.int32)], c, cv2.LINE_AA)


def _place(img, state, rng, size, night, boxes):
    """Warp one signal into the scene. Returns its box, or None if it didn't fit."""
    n = img.shape[0]
    patch, lit, alpha = draw_signal(state, rng)
    H, W = alpha.shape
    # shrink first: warping straight from full size would alias
    k = min(1.0, 2.0 * size / H)
    patch, lit, alpha = (cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for a in (patch, lit, alpha))
    H, W = alpha.shape
    sh, sw = size, size * W / H * rng.uniform(0.6, 1.0)  # narrower = turned away
    a = np.deg2rad(rng.normal(0, 6))
    skew = rng.uniform(-0.12, 0.12)
    c = np.array([[-sw, -sh * (1 + skew)], [sw, -sh * (1 - skew)], [sw, sh * (1 - skew)], [-sw, sh * (1 + skew)]]) / 2
    c = c @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    bw, bh = np.ptp(c[:, 0]), np.ptp(c[:, 1])
    if bw >= n - 4 or bh >= n - 4:
        return None
    for _ in range(12):
        cx, cy = rng.uniform(bw / 2 + 1, n - bw / 2 - 1), rng.uniform(bh / 2 + 1, n - bh / 2 - 1)
        box = np.array([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2])
        if all(box[2] < b[0] or b[2] < box[0] or box[3] < b[1] or b[3] < box[1] for b in boxes):
            break
    else:
        return None
    if rng.random() < 0.7:  # pole
        px, pw = int(cx + rng.uniform(-0.7, 0.7) * bw), max(2, int(size * rng.uniform(0.08, 0.22)))
        cv2.line(img, (px, int(cy)), (px, n), _gray(rng, 25, 120), pw)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]), np.float32(c + [cx, cy]))
    warp = lambda a: cv2.warpPerspective(a, M, (n, n), flags=cv2.INTER_LINEAR)
    m = warp(alpha).astype(np.float32)[..., None] / 255
    ambient = rng.uniform(0.15, 0.5) if night else rng.uniform(0.6, 1.25)
    img[:] = img * (1 - m) + warp(patch) * ambient * m
    glow = warp(lit)
    power = rng.uniform(0.85, 1.4) if night else rng.uniform(0.5, 1.1)
    img[:] = np.maximum(img, glow * power)
    halo = rng.uniform(0.1, 0.7) if night else rng.uniform(0, 0.25)
    img += cv2.GaussianBlur(glow, (0, 0), max(0.8, size * 0.09)) * halo
    if rng.random() < 0.12:  # partly hidden by a branch or a passing pole
        ox = int(rng.uniform(box[0], box[2]))
        cv2.line(img, (ox, 0), (ox + int(rng.integers(-40, 40)), n), _gray(rng, 20, 90), max(1, int(bw * rng.uniform(0.05, 0.16))))
    return box


def _camera(img, rng, night):
    img = img * rng.uniform(0.65, 1.3) + rng.uniform(-18, 18)
    img *= rng.uniform(0.88, 1.12, 3)  # white balance
    if rng.random() < 0.5:
        img = cv2.GaussianBlur(img, (0, 0), rng.uniform(0.3, 1.3))
    if rng.random() < 0.15:  # hand shake
        k = int(rng.integers(3, 6))
        kernel = np.eye(k) if rng.random() < 0.5 else np.eye(1, k, k // 2).repeat(k, 0)
        img = cv2.filter2D(img, -1, kernel / kernel.sum())
    img = img + rng.normal(0, rng.uniform(1, 16 if night else 7), img.shape)
    img = np.clip(img, 0, 255).astype(np.uint8)
    if rng.random() < 0.6:
        img = cv2.imdecode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(35, 95))])[1], 1)
    return img


def make_scene(seed, size=INPUT_SIZE):
    """Return (bgr uint8 image, boxes [N,4] as x1 y1 x2 y2, classes [N], is_night)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    night = bool(rng.random() < 0.35)
    if rng.random() < 0.8:
        _street(img, rng, night)
    else:
        _abstract(img, rng)
    _texture(img, rng, rng.uniform(4, 26))
    for _ in range(rng.integers(0, 4)):
        s = int(rng.integers(7, 42))
        (_traffic_light if rng.random() < 0.55 else _sign)(img, rng, int(rng.integers(0, size - s)), int(rng.integers(0, size - s)), s)

    boxes, classes, taken = [], [], []
    for _ in range(rng.choice(4, p=[0.15, 0.55, 0.22, 0.08])):
        off = rng.random() < 0.08  # switched off: drawn, but not a detection
        state = None if off else int(rng.integers(0, 2))
        box = _place(img, state, rng, float(np.exp(rng.uniform(np.log(14), np.log(170)))), night, taken)
        if box is None:
            continue
        taken.append(box)
        if not off:
            boxes.append(box)
            classes.append(state)
    img = _camera(img, rng, night)
    return (img, np.array(boxes, np.float32).reshape(-1, 4), np.array(classes, np.int64), night)
