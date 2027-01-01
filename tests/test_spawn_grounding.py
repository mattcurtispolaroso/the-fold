"""Spawn grounding (Matt, 2026-11-07): every level starts the player resting on the
surface its starting gravity points at — never mid-air, never inside geometry.

Also the regression for anomaly_03 ("The Overhang"): it started with UP gravity
and no ceiling, so the player fell out of the level and died on every respawn.
It now has a ceiling, and a scripted run proves the room is solvable.
"""
from __future__ import annotations

import glob
import os
import unittest

import pygame

from src.physics import check_ground_adjacent, get_player_physics_size
from src.physics.validation import ground_along_gravity, overlaps_any
from src.systems.events import EventBus
from src.systems.input_frame import InputFrame
from src.systems.items import load_item_registry
from src.systems.world import World

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALL_LEVELS = sorted(glob.glob(os.path.join(ROOT, "levels", "*.json")))
IDLE_STEPS = 120  # two seconds at 60 Hz


class _Log:
    """Silent logger for the item registry loader."""

    def __getattr__(self, _name: str):
        return lambda *a, **k: None


_REGISTRY = load_item_registry(ROOT, _Log())


def _world(path: str) -> World:
    """A fresh world with `path` loaded."""
    w = World(_REGISTRY, EventBus())
    w.new_run(1)
    w.load_level(path)
    return w


class TestGroundAlongGravity(unittest.TestCase):
    """The grounding search in each gravity direction."""

    floor = [pygame.Rect(0, 500, 800, 40), pygame.Rect(0, 0, 800, 40),
             pygame.Rect(0, 0, 40, 600), pygame.Rect(760, 0, 40, 600)]

    def test_down_up_left_right(self) -> None:
        """Rests flush on the first surface in each direction."""
        self.assertEqual(ground_along_gravity(400, 300, 64, 96, (0, 1), self.floor), (400, 452))
        self.assertEqual(ground_along_gravity(400, 300, 64, 96, (0, -1), self.floor), (400, 88))
        self.assertEqual(ground_along_gravity(400, 300, 96, 64, (1, 0), self.floor), (712, 300))
        self.assertEqual(ground_along_gravity(400, 300, 96, 64, (-1, 0), self.floor), (88, 300))

    def test_sunk_spawn_is_lifted(self) -> None:
        """A spawn 18px inside the floor (levels 05-08) is lifted onto it."""
        self.assertEqual(ground_along_gravity(100, 470, 64, 96, (0, 1), self.floor), (100, 452))

    def test_no_surface_returns_none(self) -> None:
        """Nothing in the gravity direction → None (a level data bug)."""
        self.assertIsNone(ground_along_gravity(400, 300, 64, 96, (0, -1), [self.floor[0]]))


class TestEveryLevelSpawnsGrounded(unittest.TestCase):
    """Level validation for all levels and anomaly rooms."""

    def test_every_spawn_has_a_surface_in_gravity_direction(self) -> None:
        """Fails loudly on data like the old anomaly_03 (no ceiling under UP gravity)."""
        for path in ALL_LEVELS:
            w = _world(path)
            g = tuple(w.level.gravity_start)
            pw, ph = get_player_physics_size(g)
            self.assertIsNotNone(
                ground_along_gravity(*w.level.spawn, pw, ph, g, w.level.all_platform_rects()),
                os.path.basename(path))

    def test_spawn_data_needs_no_correction(self) -> None:
        """The JSON spawn is clear of all geometry on its own (levels 05-08 were 18px sunk)."""
        for path in ALL_LEVELS:
            w = _world(path)
            pw, ph = get_player_physics_size(tuple(w.level.gravity_start))
            self.assertFalse(overlaps_any(*w.level.spawn, pw, ph, w.level.all_platform_rects()),
                             os.path.basename(path))

    def test_player_starts_resting_on_that_surface(self) -> None:
        """After loading, the player touches the surface, inside no geometry."""
        for path in ALL_LEVELS:
            w = _world(path)
            p = w.player
            rects = w.level.collision_rects()
            self.assertTrue(check_ground_adjacent(p.px, p.py, p.player_w, p.player_h, rects,
                                                  p.gravity_dir), os.path.basename(path))
            self.assertFalse(overlaps_any(p.px, p.py, p.player_w, p.player_h, rects))

    def test_idle_player_survives_the_first_two_seconds(self) -> None:
        """No level kills a player who does nothing (the old anomaly_03 death loop)."""
        for path in ALL_LEVELS:
            w = _world(path)
            for _ in range(IDLE_STEPS):
                ev = w.step(InputFrame())
                self.assertIsNone(ev.died, f"{os.path.basename(path)}: died idle ({ev.died})")


class TestOverhangIsSolvable(unittest.TestCase):
    """anomaly_03 keeps UP gravity (Matt chose option b) and can be completed."""

    def test_scripted_solution_reaches_goal(self) -> None:
        """Walk the ceiling over the pillar, double-tap R (up → left → down), walk to the goal.

        Rotation only turns counter-clockwise, so reaching DOWN from UP passes
        through LEFT; the second press must come as soon as the 0.4s cooldown
        allows, before the sideways fall carries the player off the level.
        """
        w = _world(os.path.join(ROOT, "levels", "anomaly_03.json"))
        p = w.player
        self.assertEqual(p.gravity_dir, (0, -1))
        steps = 0

        def step(frame: InputFrame):
            nonlocal steps
            steps += 1
            ev = w.step(frame)
            self.assertIsNone(ev.died, f"died at step {steps} ({p.px:.0f},{p.py:.0f}): {ev.died}")
            return ev

        while p.px < 940:                          # along the ceiling, over the pillar
            step(InputFrame(move_x=1))
        step(InputFrame(rotate_pressed=True))      # up → left
        while w.rotation_cooldown > 0:
            step(InputFrame())
        step(InputFrame(rotate_pressed=True))      # left → down
        self.assertEqual(p.gravity_dir, (0, 1))
        for _ in range(300):                       # land, then walk right to the goal
            if step(InputFrame(move_x=1 if p.on_ground else 0)).goal:
                return
        self.fail(f"goal not reached; ended at ({p.px:.0f}, {p.py:.0f}) gravity {p.gravity_dir}")


class TestCrushDamage(unittest.TestCase):
    """Decision 9 (Matt, 2026-11-07): being crushed costs 1 integrity, like a fall."""

    def test_validation_flags_crush_only_when_no_room(self) -> None:
        """No room → crushed; a simple eject or a NaN fix is not a crush."""
        from src.physics.validation import validate_player
        solid = [pygame.Rect(0, 0, 1000, 1000)]
        self.assertTrue(validate_player(500, 500, 0, 0, 64, 96, solid, (-200, -200), 96).crushed)
        floor = [pygame.Rect(0, 500, 800, 40)]
        self.assertFalse(validate_player(100, 470, 0, 0, 64, 96, floor, (0, 0), 96).crushed)
        self.assertFalse(validate_player(float("nan"), 0, 0, 0, 64, 96, floor, (0, 0), 96).crushed)

    def test_crush_costs_one_integrity_and_returns_to_safety(self) -> None:
        """A crush takes 1 integrity; at zero it is a death with cause 'crushed'."""
        from src.systems import world_phases
        from src.systems.world import StepEvents
        w = _world(ALL_LEVELS[0])
        start = w.player.anchor_integrity
        ev = StepEvents(crushed=True)
        world_phases.hazards(w, ev)
        self.assertEqual(w.player.anchor_integrity, start - 1)
        self.assertIsNone(ev.died)
        w.player.anchor_integrity = 1
        ev = StepEvents(crushed=True)
        world_phases.hazards(w, ev)
        self.assertEqual(ev.died, "crushed")
