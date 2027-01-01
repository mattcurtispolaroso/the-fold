"""Time-immune platforms: movers Time Dilation can't freeze, their marker, and the Two Clocks room."""
from __future__ import annotations

import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
from src.levels.level_data import LevelData, MovingPlatformDef, PlatformDef
from src.levels.level_renderer import LevelRenderer, MovingPlatform, immune_stripes
from src.physics import feel_presets
from tests.test_room_solutions import TWO_CLOCKS_FLOOR, Pilot, RoomDone, RoomFailed, _anomaly_07

_PLAYER_W, _PLAYER_H = C.PLAYER_PHYSICS_WIDTH_NORMAL, C.PLAYER_PHYSICS_HEIGHT_NORMAL


def _mover(immune: bool, axis: str = "x") -> MovingPlatformDef:
    """A 100×20 platform sweeping 100..300 along `axis`."""
    return MovingPlatformDef(x=100, y=100, w=100, h=20, axis=axis, min_val=100, max_val=300,
                             speed=2, time_immune=immune)


def _level(*movers: MovingPlatformDef, floor: bool = False) -> LevelRenderer:
    """A level holding the given movers, optionally with a static floor at y=300."""
    data = LevelData.fallback()
    data.static_platforms = [PlatformDef(x=0, y=300, w=800, h=40)] if floor else []
    data.moving_platforms = list(movers)
    level = LevelRenderer()
    level.load_from_data(data)
    return level


class TestFlag(unittest.TestCase):
    """The JSON flag defaults off and round-trips."""

    def test_default_is_off_and_not_written(self) -> None:
        d = _mover(False).to_dict()
        self.assertNotIn("time_immune", d)
        self.assertFalse(MovingPlatformDef.from_dict(d).time_immune)

    def test_round_trip(self) -> None:
        self.assertTrue(MovingPlatformDef.from_dict(_mover(True).to_dict()).time_immune)


class TestBehaviour(unittest.TestCase):
    """Frozen time stops plain movers only; riders stay with immune ones."""

    def test_immune_keeps_moving_while_frozen(self) -> None:
        plain, immune = MovingPlatform(_mover(False)), MovingPlatform(_mover(True))
        for _ in range(10):
            plain.update(C.TIME_DILATION_FACTOR)
            immune.update(C.TIME_DILATION_FACTOR)
        self.assertEqual(plain.rect.x, 100)
        self.assertEqual(immune.rect.x, 120)

    def test_immune_ignores_slow_time_too(self) -> None:
        mp = MovingPlatform(_mover(True))
        self.assertEqual(mp.effective_time_scale(0.25), 1.0)
        self.assertEqual(MovingPlatform(_mover(False)).effective_time_scale(0.25), 0.25)

    def test_rider_carried_by_immune_platform_while_frozen(self) -> None:
        level = _level(_mover(True))
        level.update(0.0)
        standing_y = 100 - _PLAYER_H / 2
        self.assertEqual(level.riding_velocity(150, standing_y, _PLAYER_W, _PLAYER_H, (0, 1), 0.0), (2.0, 0.0))

    def test_rider_not_carried_by_frozen_plain_platform(self) -> None:
        level = _level(_mover(False))
        level.update(0.0)
        standing_y = 100 - _PLAYER_H / 2
        self.assertEqual(level.riding_velocity(150, standing_y, _PLAYER_W, _PLAYER_H, (0, 1), 0.0), (0.0, 0.0))


class TestSinkingIntoTheFloor(unittest.TestCase):
    """A mover sliding down into the floor doesn't drag a player standing on that floor.

    Found building Two Clocks: the ride pulled the player 1px into the floor and
    validation ejected them outside the level, which counted as a fall.
    """

    def _door(self) -> MovingPlatformDef:
        """A door whose top is flush with the floor (y=300) and sinking."""
        return MovingPlatformDef(x=100, y=300, w=40, h=100, axis="y", min_val=200, max_val=400, speed=1)

    def test_no_drag_when_floor_holds_the_player(self) -> None:
        level = _level(self._door(), floor=True)
        level.update(1.0)
        self.assertEqual(level.riding_velocity(130, 300 - _PLAYER_H / 2, _PLAYER_W, _PLAYER_H, (0, 1)), (0.0, 0.0))

    def test_still_follows_a_descending_lift_in_midair(self) -> None:
        level = _level(self._door(), floor=False)
        level.update(1.0)
        self.assertEqual(level.riding_velocity(120, 300 - _PLAYER_H / 2, _PLAYER_W, _PLAYER_H, (0, 1)), (0.0, 1.0))


class TestMarker(unittest.TestCase):
    """Immune movers look different from plain ones, in a way that survives rotation."""

    def test_stripes_stay_inside_and_cross_the_short_side(self) -> None:
        for w, h in ((100, 20), (20, 100), (40, 110)):
            bars = immune_stripes(0, 0, w, h)
            self.assertGreater(len(bars), 1, (w, h))
            for x, y, bw, bh in bars:
                self.assertTrue(pygame.Rect(0, 0, w, h).contains(pygame.Rect(x, y, bw, bh)))
                self.assertEqual(min(bw, bh), C.TIME_IMMUNE_STRIPE_WIDTH)
                self.assertEqual(max(bw, bh), min(w, h))

    def test_software_draw_tells_them_apart(self) -> None:
        plain_def, immune_def = _mover(False), _mover(True)
        immune_def.y = 200
        level = _level(plain_def, immune_def)
        surf = pygame.Surface((400, 300))
        level.draw(surf)
        plain_colours = {tuple(surf.get_at((x, 110)))[:3] for x in range(100, 200)}
        immune_colours = {tuple(surf.get_at((x, 210)))[:3] for x in range(100, 200)}
        self.assertEqual(plain_colours, {(50, 200, 200)})
        self.assertEqual(immune_colours, {C.TIME_IMMUNE_PLATFORM_COLOR, C.TIME_IMMUNE_STRIPE_COLOR})


class TestTwoClocks(unittest.TestCase):
    """anomaly_07: the room only works because the striped door ignores the freeze."""

    _PASSABLE_TOP = 380 + 92   # wall bottom + a 92 px gap: 4 px under the player's 96, so even a jump can't pass
    _MIN_WALK_STEPS = 90       # at least 1.5 s to walk through after the earliest sensible freeze

    def test_doors_are_never_open_together(self) -> None:
        pilot = Pilot("anomaly_07")
        plain, striped = pilot.w.level.moving_platforms
        for _ in range(1000):
            pilot.w.level.update(1.0)
            self.assertFalse(plain.rect.y >= self._PASSABLE_TOP and striped.rect.y >= self._PASSABLE_TOP)

    def test_walking_through_without_dilation_fails(self) -> None:
        pilot = Pilot("anomaly_07")
        with self.assertRaises(RoomFailed):
            pilot.run_to_goal(1)

    def test_solution_needs_the_immune_door(self) -> None:
        """If the striped door froze like the plain one, the intended solution stops working."""
        pilot = Pilot("anomaly_07")
        pilot.w.level.moving_platforms[1].time_immune = False
        with self.assertRaises(RoomFailed):
            _anomaly_07(pilot)

    def test_early_and_late_freezes_both_work_on_any_preset(self) -> None:
        """Human timing, not frame-perfect: first or last walkable moment, with a reaction delay."""
        self.addCleanup(feel_presets.set_active, feel_presets.active().name)
        for preset in feel_presets.PRESETS:
            feel_presets.set_active(preset)
            for late in (False, True):
                pilot = Pilot("anomaly_07")
                with self.subTest(preset=preset, late=late), self.assertRaises(RoomDone):
                    _anomaly_07(pilot, late)
                self.assertEqual(pilot.lost, 0, (preset, late))

    def test_generous_window_after_the_earliest_freeze(self) -> None:
        """Matt couldn't beat the first version: it left well under a second to walk through."""
        pilot = Pilot("anomaly_07")
        plain, striped = pilot.w.level.moving_platforms
        pilot.freeze_when(lambda: plain.delta[1] > 0 and plain.rect.y >= TWO_CLOCKS_FLOOR)
        freeze_left = round(C.TIME_DILATION_DURATION * C.FPS)
        while striped.rect.y < TWO_CLOCKS_FLOOR:
            pilot.step()
            freeze_left -= 1
        self.assertGreaterEqual(freeze_left, self._MIN_WALK_STEPS)


if __name__ == "__main__":
    unittest.main()
