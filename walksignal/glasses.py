"""Preview of the prompt cards as AR glasses might show them.

    python -m walksignal.glasses --demo              # makes glasses_demo.mp4, no camera needed
    python -m walksignal.glasses 0                   # webcam
    python -m walksignal.glasses clip.mp4            # saves clip_glasses.mp4

Webcam keys (for the grown-up): space = next card, 1/2/3 = crossing / noise / line, q = quit.

DEMO ONLY. Not for use at real streets. The cards ask and remind. They never
say that it is safe or that a child should go.
"""
import argparse
import json
import os
from collections import deque

import cv2
import numpy as np

from .detect import DEFAULT_MODEL, Detector

SCENARIOS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "coach", "scenarios.js")
KEYS = ("crossing", "noise", "line")

WAIT = "Wait. The hand is red."
FIND = "Stop. Find the signal."
RED_SCORE = 0.5      # a possible red hand is taken seriously...
WALK_SCORE = 0.8     # ...a walking person has to be much surer
FORGET_SECONDS = 8   # how long to look away before finding the signal again


def load_scenarios(path=SCENARIOS_FILE):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return json.loads(text[text.index("SCENARIOS =") + len("SCENARIOS ="):].strip().rstrip(";"))


class Coach:
    """Decides which card to show. `see()` takes detections, `next()` is the grown-up's tap."""

    def __init__(self, scenario="crossing", style="question"):
        self.scenarios, self.style = load_scenarios(), style
        self.start(scenario)

    def start(self, scenario):
        self.name, self.cards, self.i = scenario, self.scenarios[scenario]["cards"], 0
        self.finished = False
        self.frames, self.signal, self.walk_seen_at = deque(maxlen=10), None, None

    def see(self, dets, now):
        """dets: rows of x1 y1 x2 y2 score class. now: seconds."""
        red = any(d[5] == 1 and d[4] >= RED_SCORE for d in dets)
        walk = not red and any(d[5] == 0 and d[4] >= WALK_SCORE for d in dets)
        self.frames.append("red" if red else "walk" if walk else None)
        recent = list(self.frames)
        if recent[-5:].count("red") >= 3:
            self.signal = "red"
        elif recent.count("walk") >= 8:
            self.signal, self.walk_seen_at = "walk", now
        else:
            self.signal = None
        # After a red hand, or too long without seeing the signal, check it again.
        # Not once the crossing has started: see `text`.
        if self.name == "crossing" and self.i > 1 and not self.finished:
            if self.signal == "red" or now - self.walk_seen_at > FORGET_SECONDS:
                self.i = 1

    def next(self):
        if self.finished:
            return
        if self.name == "crossing" and self.i == 1 and self.signal != "walk":
            return  # can't move past the signal while it's red or unseen
        if self.i == len(self.cards) - 1:
            self.finished = True
        else:
            self.i += 1

    @property
    def text(self):
        """The words to show, or None for an empty display.

        Once the grown-up taps past the last card, the display goes blank. In NYC
        the red hand starts flashing while people are still crossing, and telling a
        child to stop in the middle of the road would be dangerous.
        """
        if self.finished:
            return None
        if self.name == "crossing" and self.i == 1:
            if self.signal == "red":
                return WAIT
            if self.signal != "walk":
                return FIND
        return self.cards[self.i][self.style]


def _wrap(text, scale, thick, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and cv2.getTextSize(trial, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)[0][0] > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def overlay(frame, text):
    """Draw a see-through card near the top of the view."""
    out = frame.copy()
    h, w = out.shape[:2]
    k = min(w, h) / 480
    small = max(1, round(k))
    if text:
        scale, thick, pad = 0.95 * k, max(1, round(2 * k)), int(18 * k)
        lines = _wrap(text, scale, thick, int(w * 0.8) - 2 * pad)
        row = int(36 * k)
        cw = max(cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)[0][0] for t in lines) + 2 * pad
        ch = row * len(lines) + 2 * pad - int(8 * k)
        x, y = (w - cw) // 2, int(20 * k)
        panel = out[y:y + ch, x:x + cw]
        panel[:] = cv2.addWeighted(panel, 0.25, np.full_like(panel, (51, 56, 22)), 0.75, 0)
        edge = (47, 73, 216) if text in (WAIT, FIND) else (223, 228, 214)
        cv2.rectangle(out, (x, y), (x + cw, y + ch), edge, max(2, round(3 * k)), cv2.LINE_AA)
        for i, t in enumerate(lines):
            cv2.putText(out, t, (x + pad, y + pad + int(20 * k) + i * row), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), thick, cv2.LINE_AA)
    note = "Demo only. Not for real streets."
    strip = out[h - int(32 * k):]
    strip[:] = (strip * 0.35).astype(np.uint8)
    cv2.putText(out, note, (int(10 * k), h - int(12 * k)), cv2.FONT_HERSHEY_SIMPLEX, 0.5 * k, (255, 255, 255), small, cv2.LINE_AA)
    return out


def demo_frames(fps=10, seconds=26):
    """A generated street corner: red hand for 8 seconds, then the walking person."""
    from .synth import _street, draw_signal
    n = 640
    street = np.zeros((n, n, 3), np.float32)
    _street(street, np.random.default_rng(12), night=False)
    cv2.line(street, (430, 330), (430, n), (70, 80, 75), 14)
    views = []
    for state in (1, 0):
        patch, lit, _ = draw_signal(state, np.random.default_rng(5))
        head = np.maximum(patch, lit)
        width = 150
        head = cv2.resize(head, (width, round(width * head.shape[0] / head.shape[1])), interpolation=cv2.INTER_AREA)
        view = street.copy()
        y, x = 240, 430 - width // 2
        view[y:y + head.shape[0], x:x + width] = head
        views.append(np.clip(view, 0, 255).astype(np.uint8))
    rng = np.random.default_rng(0)
    for i in range(fps * seconds):
        sway = np.float32([[1, 0, 5 * np.sin(i / 9)], [0, 1, 3 * np.sin(i / 6)]])
        img = cv2.warpAffine(views[i >= 8 * fps], sway, (n, n), borderMode=cv2.BORDER_REPLICATE)
        yield np.clip(img + rng.normal(0, 3, img.shape), 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", nargs="?", help="webcam number or video file")
    ap.add_argument("--demo", action="store_true", help="use a generated street corner")
    ap.add_argument("--scenario", choices=KEYS, default="crossing")
    ap.add_argument("--style", choices=("question", "instruction"), default="question")
    ap.add_argument("--out", help="where to save the video")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--every", type=float, default=2.5, help="seconds per card when saving a video")
    a = ap.parse_args()
    if a.demo == (a.source is not None):
        ap.error("give a webcam number or video file, or --demo")
    live = not a.demo and a.source.isdigit()
    cap = None
    if a.demo:
        fps, frames = 10, demo_frames()
    else:
        cap = cv2.VideoCapture(int(a.source) if live else a.source)
        if not cap.isOpened():
            ap.error(f"could not open {a.source}")
        fps, frames = cap.get(cv2.CAP_PROP_FPS) or 30, iter(lambda: cap.read()[1], None)

    detector, coach = Detector(a.model, RED_SCORE), Coach(a.scenario, a.style)
    out = None if live else a.out or ("glasses_demo.mp4" if a.demo else os.path.splitext(a.source)[0] + "_glasses.mp4")
    writer, shown, since = None, None, 0.0
    try:
        for i, frame in enumerate(frames):
            now = cv2.getTickCount() / cv2.getTickFrequency() if live else i / fps
            if coach.name == "crossing":
                coach.see(detector(frame), now)
            if not live:  # nobody is there to tap, so move on by itself
                if coach.text != shown:
                    shown, since = coach.text, now
                elif now - since >= a.every:
                    coach.next()
            view = overlay(frame, coach.text)
            if live:
                cv2.imshow("Glasses preview (q to quit)", view)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord(" "):
                    coach.next()
                if key in (ord("1"), ord("2"), ord("3")):
                    coach.start(KEYS[key - ord("1")])
            else:
                if writer is None:
                    writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), fps, (view.shape[1], view.shape[0]))
                writer.write(view)
    except KeyboardInterrupt:
        pass
    finally:
        if cap is not None:
            cap.release()
        if writer:
            writer.release()
    if out:
        print("saved", out)


if __name__ == "__main__":
    main()
