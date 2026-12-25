import re

import numpy as np
import pytest

from walksignal.glasses import FIND, FORGET_SECONDS, KEYS, WAIT, Coach, load_scenarios, overlay

RED, WALK, WEAK_WALK = [[0, 0, 9, 9, .6, 1]], [[0, 0, 9, 9, .9, 0]], [[0, 0, 9, 9, .6, 0]]


def watch(coach, dets, start, frames=10):
    for i in range(frames):
        coach.see(dets, start + i / 10)
    return start + frames / 10


def at_last_card():
    c = Coach()
    c.next()
    t = watch(c, WALK, 0)
    for _ in range(4):
        c.next()
    assert c.cards[c.i]["id"] == "grownup"
    return c, t


def test_no_card_says_go_or_safe():
    banned = re.compile(r"\b(go|safe|safely|clear|all clear|cross now|walk now|start walking|you can|ok|okay)\b", re.I)
    words = [WAIT, FIND]
    for s in load_scenarios().values():
        for card in s["cards"]:
            words += [card["question"], card["instruction"], card["tile"]]
    assert len(words) > 40
    assert [w for w in words if banned.search(w)] == []


def test_every_card_is_complete():
    s = load_scenarios()
    assert tuple(s) == KEYS
    for scenario in s.values():
        ids = [c["id"] for c in scenario["cards"]]
        assert len(set(ids)) == len(ids)
        assert all(c[k] for c in scenario["cards"] for k in ("picture", "question", "instruction", "tile"))


def test_red_hand_cannot_be_skipped():
    c = Coach()
    c.next()
    watch(c, RED, 0)
    c.next()
    assert c.text == WAIT


@pytest.mark.parametrize("dets", [[], WEAK_WALK])
def test_unsure_means_stop(dets):
    c = Coach()
    c.next()
    watch(c, dets, 0)
    c.next()
    assert c.text == FIND


def test_red_beats_walk_when_both_are_seen():
    c = Coach()
    c.next()
    watch(c, RED + WALK, 0)
    assert c.text == WAIT


def test_red_hand_during_the_checks_starts_over():
    c, t = at_last_card()
    watch(c, RED, t, 3)
    assert c.text == WAIT


def test_can_look_away_briefly_but_not_for_long():
    c, t = at_last_card()
    watch(c, [], t, 20)
    assert c.cards[c.i]["id"] == "grownup"
    c.see([], t + FORGET_SECONDS + 1)
    assert c.text == FIND


def test_display_is_blank_once_the_crossing_starts():
    c, t = at_last_card()
    c.next()
    assert c.text is None
    watch(c, RED, t)  # flashing hand in the middle of the road
    assert c.text is None


def test_card_is_drawn_and_blank_is_not():
    frame = np.full((480, 640, 3), 90, np.uint8)
    top = slice(0, 200)
    assert not np.array_equal(overlay(frame, "Look left. Is a car moving?")[top], frame[top])
    assert np.array_equal(overlay(frame, None)[top], frame[top])
