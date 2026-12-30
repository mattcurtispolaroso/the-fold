"""Jump feel (movement session, 2026-12-30): peak gravity while jump is held, buffered hops."""
from __future__ import annotations

import dataclasses
import os
import unittest
from unittest import mock

import constants as C
from src.physics import GRAVITY_DOWN, GRAVITY_LEFT, GRAVITY_RIGHT, GRAVITY_UP, apply_gravity, gravity_speed
from src.physics import feel_presets
from src.systems.events import EventBus
from src.systems.input_frame import InputBuffer, InputFrame
from src.systems.world import World
from tests.test_spawn_grounding import _REGISTRY, ROOT

ALL_GRAVITIES = (GRAVITY_DOWN, GRAVITY_UP, GRAVITY_LEFT, GRAVITY_RIGHT)


def _peak(held: float, released: float) -> object:
    """Patch the active feel's peak multipliers."""
    feel = dataclasses.replace(feel_presets.active(), peak_mult_held=held, peak_mult_released=released)
    return mock.patch.object(feel_presets, "_active", feel)


def _world(room: str = "level_07") -> World:
    """A world with no enemies, player at rest on the floor."""
    w = World(_REGISTRY, EventBus())
    w.new_run(1)
    w.load_level(os.path.join(ROOT, "levels", f"{room}.json"))
    w.enemies.clear()
    w.step(InputFrame())   # settle: a jump on the very first step is buffered, not immediate
    return w


def _jump(w: World, hold_steps: int) -> tuple[float, int]:
    """Jump from rest holding the key for `hold_steps`; returns (height px, air steps)."""
    start, top, steps = w.player.py, w.player.py, 0
    w.step(InputFrame(jump_held=True, jump_pressed=True))
    while not w.player.on_ground:
        steps += 1
        w.step(InputFrame(jump_held=steps < hold_steps, jump_released=steps == hold_steps))
        top = min(top, w.player.py)
    if steps < 10:
        raise AssertionError("the jump never left the ground")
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
        with _peak(held=0.5, released=1.0):
            for g in ALL_GRAVITIES:
                with self.subTest(gravity=g):
                    for near in (-1.0, 0.0, 1.0):
                        self.assertAlmostEqual(self._pull(g, near, True), 0.5 * C.GRAVITY_STRENGTH)
                        self.assertAlmostEqual(self._pull(g, near, False), C.GRAVITY_STRENGTH)
                    self.assertAlmostEqual(self._pull(g, -6.0, True), C.GRAVITY_STRENGTH)
                    self.assertAlmostEqual(self._pull(g, 6.0, True), C.GRAVITY_STRENGTH)

    def test_holding_jump_floats_longer_through_the_world(self) -> None:
        """The held flag reaches gravity through World.step."""
        with _peak(held=0.5, released=0.5):
            light = _jump(_world(), 999)[1]
        with _peak(held=0.5, released=2.5):
            self.assertEqual(_jump(_world(), 999)[1], light)

    def test_holding_jump_without_jumping_does_not_float(self) -> None:
        """Walking off a ledge with the key down is a fall, not a jump."""
        with _peak(held=0.5, released=1.0):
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


class TestPresets(unittest.TestCase):
    """The switchable presets (F4)."""

    def tearDown(self) -> None:
        """Never leak a preset into other tests."""
        feel_presets.set_active(C.DEFAULT_JUMP_PRESET)

    def test_today_is_the_default_and_matches_the_constants(self) -> None:
        """The comparison preset is exactly the feel before this session."""
        today = feel_presets.active()
        self.assertEqual(today.name, "Today")
        self.assertEqual((today.gravity, today.jump_speed, today.move_speed, today.hard_land_velocity),
                         (C.GRAVITY_STRENGTH, C.JUMP_SPEED, C.MAX_MOVE_SPEED, C.HARD_LAND_VELOCITY))

    def test_cycle_visits_all_and_wraps(self) -> None:
        """Four presses come back to the start."""
        names = [feel_presets.cycle().name for _ in range(4)]
        self.assertEqual(names, ["Gentle", "Middle", "Snappy", "Today"])

    def test_same_jump_height_less_air_time(self) -> None:
        """Heights stay within 5% of today's; air time steps down as specified."""
        height, _ = _jump(_world("level_02"), 999)
        for name, seconds in (("Today", 1.65), ("Gentle", 1.3), ("Middle", 1.1), ("Snappy", 0.9)):
            with self.subTest(preset=name):
                feel_presets.set_active(name)
                h, steps = _jump(_world("level_02"), 999)
                self.assertAlmostEqual(h, height, delta=height * 0.05)
                self.assertAlmostEqual(steps / 60, seconds, delta=0.05)

    def _drop(self, height: float) -> bool:
        """True if a drop from `height` px is a hard landing."""
        w = _world("level_02")
        w.player.py -= height
        w.player.on_ground, w.player.coyote_timer = False, 0.0
        while True:
            ev = w.step(InputFrame())
            if ev.landed or ev.hard_landed:
                return ev.hard_landed

    def test_hard_landing_threshold_tracks_the_preset(self) -> None:
        """A normal jump never hurts; damage starts at about a 620 px drop everywhere."""
        for name in feel_presets.PRESETS:
            with self.subTest(preset=name):
                feel_presets.set_active(name)
                self.assertFalse(self._drop(300))
                self.assertFalse(self._drop(570))
                self.assertTrue(self._drop(670))

    def test_release_early_gives_a_lower_jump(self) -> None:
        """Variable jump height survives in every preset."""
        for name in feel_presets.PRESETS:
            with self.subTest(preset=name):
                feel_presets.set_active(name)
                self.assertLess(_jump(_world("level_02"), 5)[0], _jump(_world("level_02"), 999)[0] * 0.6)

    def test_a_run_never_changes_the_preset(self) -> None:
        """Rooms, deaths and new runs keep whatever was chosen."""
        feel_presets.set_active("Middle")
        w = _world()
        w.respawn()
        w.new_run(2)
        w.load_level(os.path.join(ROOT, "levels", "anomaly_03.json"), anomaly=True)
        self.assertEqual(feel_presets.active().name, "Middle")

    def test_f4_only_works_with_the_debug_overlay_open(self) -> None:
        """F4 is a development key."""
        import pygame

        import main
        pres, flow = mock.Mock(), main.Flow(state=main.GameState.PLAYING)
        args = (mock.Mock(), pres, flow, InputBuffer(), None, None)
        main._on_playing_key(pygame.K_F4, *args)
        self.assertEqual(feel_presets.active().name, "Today")
        flow.debug_draw = True
        main._on_playing_key(pygame.K_F4, *args)
        self.assertEqual(feel_presets.active().name, "Gentle")


if __name__ == "__main__":
    unittest.main()
