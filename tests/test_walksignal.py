import numpy as np
import pytest

from walksignal import CLASSES, INPUT_SIZE
from walksignal.detect import windows
from walksignal.metrics import average_precision, match, precision_recall
from walksignal.model import GRID, decode, encode, iou, nms
from walksignal.synth import draw_signal, make_scene


def test_same_seed_gives_same_scene():
    a, b = make_scene(42), make_scene(42)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2])
    assert not np.array_equal(a[0], make_scene(43)[0])


def test_labels_are_valid():
    seen = set()
    for seed in range(150):
        img, boxes, classes, _ = make_scene(seed)
        assert img.shape == (INPUT_SIZE, INPUT_SIZE, 3) and img.dtype == np.uint8
        assert len(boxes) == len(classes)
        assert (boxes >= 0).all() and (boxes <= INPUT_SIZE).all()
        assert (boxes[:, 2] > boxes[:, 0]).all() and (boxes[:, 3] > boxes[:, 1]).all()
        seen |= set(classes.tolist())
    assert seen == {0, 1}


@pytest.mark.parametrize("state", [0, 1])
def test_signal_colors(state):
    for seed in range(20):
        _, lit, _ = draw_signal(state, np.random.default_rng(seed))
        b, _, r = lit.reshape(-1, 3)[lit.reshape(-1, 3).max(1) > 150].mean(0)
        if state == 1:
            assert r > 2 * b  # red hand
        else:
            assert r > 100  # white figure, possibly with a red countdown beside it


def test_switched_off_signal_emits_no_light():
    assert draw_signal(None, np.random.default_rng(0))[1].max() == 0


def test_encode_then_decode_returns_the_same_boxes():
    for seed in range(60):
        _, boxes, classes, _ = make_scene(seed)
        found = decode(encode(boxes, classes)[..., :-1], 0.99)
        assert len(found) == len(boxes)
        for b, c in zip(boxes, classes):
            j = iou(b, found).argmax()
            assert iou(b, found)[j] > 0.98 and found[j, 5] == c


def test_iou_and_nms():
    a = np.array([0, 0, 10, 10.0])
    assert iou(a, np.array([[0, 0, 10, 10], [5, 0, 15, 10], [20, 20, 30, 30.0]])) == pytest.approx([1, 1 / 3, 0])
    d = np.array([[0, 0, 10, 10, .6, 0], [1, 0, 11, 10, .9, 1], [50, 50, 60, 60, .5, 0]])
    assert nms(d)[:, 4] == pytest.approx([.9, .5])  # overlapping WALK/DON'T WALK: keep the surer one
    assert nms(np.zeros((0, 6))).shape == (0, 6)


def test_scoring():
    truth, classes = np.array([[0, 0, 10, 10], [50, 50, 60, 60.0]]), np.array([0, 0])
    dets = np.array([[0, 0, 10, 10, .9, 0], [0, 0, 10, 10, .8, 0], [50, 50, 60, 60, .7, 1]])
    m, n = match(dets, truth, classes, 0)
    assert n == 2 and [h for _, h in m] == [True, False]  # a duplicate counts as a mistake
    assert precision_recall(m, n, 0.5) == (0.5, 0.5)
    assert average_precision(m, n) == pytest.approx(0.5)
    assert average_precision([(.9, True), (.8, True)], 2) == pytest.approx(1)


@pytest.mark.parametrize("w,h,tiles", [(1920, 1080, 2), (1080, 1920, 3), (320, 320, 1), (4032, 3024, 4), (100, 900, 2)])
def test_windows_cover_the_whole_frame(w, h, tiles):
    covered = np.zeros((h, w), bool)
    wins = windows(w, h, tiles)
    for x, y, side in wins[1:] or wins:
        covered[y:y + side, x:x + side] = True
    assert covered.all()


def test_two_classes():
    assert CLASSES == ("walk", "dont_walk") and GRID == 40
