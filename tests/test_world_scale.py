"""World ×2 refactor (2026-12-31): the game plays the same after every world size and speed doubled.

tests/data/golden_x1.json holds every room's scripted solve run and every combat room's
enemy patrol, recorded before the change (tools/record_golden.py). Today's runs must match
those recordings doubled.

Not bit-exact, by design: pygame rectangles round positions down to whole units, and
int(2a) isn't always 2·int(a). That moves an edge by at most half an old unit, which can
start a platform ride or reach a walk target one step earlier or later. So: every room still
solves within MAX_STEP_DRIFT steps, positions stay within MAX_POSITION_DRIFT units (under one
step of running), and enemy patrols (no rounding in their paths) match exactly.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

import tests.conftest  # noqa: F401

import constants as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import record_golden  # noqa: E402

GOLDEN = os.path.join(ROOT, "tests", "data", "golden_x1.json")
MAX_STEP_DRIFT = 2
MAX_POSITION_DRIFT = 16.0      # world units; one step at full run speed is ~11
ENEMY_TOLERANCE = 0.01


def _worst_drift(old: list[list[float]], new: list[list[float]]) -> float:
    """Largest |new − WORLD_SCALE·old| over the steps both runs share."""
    return max((abs(b - C.WORLD_SCALE * a) for o, n in zip(old, new) for a, b in zip(o, n)), default=0.0)


class TestWorldScale(unittest.TestCase):
    """Every recorded run replays at double scale."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the recordings once."""
        with open(GOLDEN) as f:
            cls.golden = json.load(f)

    def test_every_room_solves_the_same_way(self) -> None:
        for room, old in self.golden.items():
            if room.startswith("enemies:"):
                continue
            with self.subTest(room=room):
                new = record_golden.record(room)
                self.assertLessEqual(abs(len(new) - len(old)), MAX_STEP_DRIFT)
                self.assertLessEqual(_worst_drift(old, new), MAX_POSITION_DRIFT)

    def test_enemy_patrols_match_exactly(self) -> None:
        for key, old in self.golden.items():
            if not key.startswith("enemies:"):
                continue
            with self.subTest(room=key):
                new = record_golden.record_enemies(key.split(":", 1)[1])
                self.assertEqual(len(new), len(old))
                self.assertLessEqual(_worst_drift(old, new), ENEMY_TOLERANCE)


if __name__ == "__main__":
    unittest.main()
