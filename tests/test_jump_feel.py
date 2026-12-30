"""Jump feel (movement session, 2026-12-30): peak gravity while jump is held, buffered hops."""
from __future__ import annotations

import os
import unittest
from unittest import mock

import constants as C
from src.physics import GRAVITY_DOWN, GRAVITY_LEFT, GRAVITY_RIGHT, GRAVITY_UP, apply_gravity, gravity_speed
from src.physics import gravity as gravity_module
from src.systems.events import EventBus
from src.systems.input_frame import InputBuffer, InputFrame
from src.systems.world import World
from tests.test_spawn_grounding import _REGISTRY, ROOT

ALL_GRAVITIES = (GRAVITY_DOWN, GRAVITY_UP, GRAVITY_LEFT, GRAVITY_RIGHT)


def _world(room: str = "level_07") -> World:
    """A world with no enemies, player at rest on the floor."""
    w = World(_REGISTRY, EventBus())
    w.new_run(1)
    w.load_level(os.path.join(ROOT, "levels", f"{room}.json"))
    w.enemies.clear()
    return w


def _jump(w: World, hold_steps: int) -> tuple[float, int]:
    """Jump from rest holding the key for `hold_steps`; returns (height px, air steps)."""
    start, top, steps = w.player.py, w.player.py, 0
    w.step(InputFrame(jump_held=True, jump_pressed=True))
    while not w.player.on_ground:
        steps += 1
        w.step(InputFrame(jump_held=steps < hold_steps, jump_released=steps == hold_steps))
        top = min(top, w.player.py)
    return start - top, steps


class TestPeakGravity(unittest.TestCase):
    """The peak multiplier depends on whether jump is held, in every orientation."""

    def _pull(self, gravity: tuple[int, int], speed: float, held: bool) -> float:
        """Speed gained along gravity in one step, starting at `speed` along gravity."""
        vx, vy = gravity[0] * speed, gravity[1] * speed
        out = apply_gravity(vx, vy, gravity, on_ground=False, jump_held=held)
        return gravity_speed(*out, gravity) - speed

    def test_held_and_released_multipliers_in_all_orientations(self) -> None:
        """Near the peak: held uses one multiplier, released the other. Away from it: neither."""
        with mock.patch.multiple(gravity_module, PEAK_GRAVITY_MULT=0.5, PEAK_GRAVITY_MULT_RELEASED=1.0):
            for g in ALL_GRAVITIES:
                with self.subTest(gravity=g):
                    for near in (-1.0, 0.0, 1.0):
                        self.assertAlmostEqual(self._pull(g, near, True), 0.5 * C.GRAVITY_STRENGTH)
                        self.assertAlmostEqual(self._pull(g, near, False), C.GRAVITY_STRENGTH)
                    self.assertAlmostEqual(self._pull(g, -6.0, True), C.GRAVITY_STRENGTH)
                    self.assertAlmostEqual(self._pull(g, 6.0, True), C.GRAVITY_STRENGTH)

    def test_holding_jump_floats_longer_through_the_world(self) -> None:
        """The held flag reaches gravity through World.step."""
        with mock.patch.multiple(gravity_module, PEAK_GRAVITY_MULT=0.5, PEAK_GRAVITY_MULT_RELEASED=0.5):
            light = _jump(_world(), 999)[1]
        with mock.patch.multiple(gravity_module, PEAK_GRAVITY_MULT=0.5, PEAK_GRAVITY_MULT_RELEASED=2.5):
            self.assertEqual(_jump(_world(), 999)[1], light)

    def test_holding_jump_without_jumping_does_not_float(self) -> None:
        """Walking off a ledge with the key down is a fall, not a jump."""
        with mock.patch.multiple(gravity_module, PEAK_GRAVITY_MULT=0.5, PEAK_GRAVITY_MULT_RELEASED=1.0):
            w = _world()
            w.player.py -= 200
            w.player.on_ground = False
            w.step(InputFrame(jump_held=True))
            self.assertAlmostEqual(w.player.vy, C.GRAVITY_STRENGTH, places=5)


class TestBufferedJump(unittest.TestCase):
    """A jump pressed just before landing."""

    def _buffered(self, still_held: bool) -> float:
        """Height of a jump buffered shortly before landing."""
        w = _world()
        floor = w.player.py
        w.player.py -= 30
        w.player.on_ground, w.player.coyote_timer = False, 0.0
        while floor - w.player.py > 12:
            w.step(InputFrame())
        w.step(InputFrame(jump_held=True, jump_pressed=True))
        w.step(InputFrame(jump_held=still_held, jump_released=not still_held))
        top = floor
        for _ in range(120):
            w.step(InputFrame(jump_held=still_held))
            top = min(top, w.player.py)
        return floor - top

    def test_tap_gives_a_short_hop_and_hold_a_full_jump(self) -> None:
        """Releasing before landing used to give a full jump."""
        tap, hold = self._buffered(False), self._buffered(True)
        self.assertGreater(tap, 10)
        self.assertLess(tap, hold * 0.4)

    def test_input_buffer_reports_held_jump(self) -> None:
        """set_held carries the jump key into every frame until it changes."""
        buf = InputBuffer()
        buf.set_held(0, 0, jump=True)
        self.assertTrue(buf.take().jump_held)
        self.assertTrue(buf.take().jump_held)
        buf.set_held(0, 0)
        self.assertFalse(buf.take().jump_held)


if __name__ == "__main__":
    unittest.main()
