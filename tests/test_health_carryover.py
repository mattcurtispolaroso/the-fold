"""Integrity carries over between rooms (decision 12, Matt 2026-12-30).

Chrono refills each room; integrity does not. A new run and a death respawn
restore integrity to max. Black holes take 1 but never drop below the floor.
"""
from __future__ import annotations

import os
import unittest

import constants as C
from main import _apply_hole_consequences
from src.data.run_state import RunState
from src.entities.player import Player
from src.systems.events import EventBus, GameEvent
from src.systems.items import load_item_registry
from src.systems.world import StepEvents, World

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVEL_1 = os.path.join(ROOT, "levels", "level_01.json")
LEVEL_2 = os.path.join(ROOT, "levels", "level_02.json")


class _Log:
    """Silent logger for the item registry loader."""

    def log_event(self, *_: object, **__: object) -> None:
        """Discard."""

    def log_warning(self, *_: object, **__: object) -> None:
        """Discard."""


_REGISTRY = load_item_registry(ROOT, _Log())


def _world() -> World:
    """A world in a fresh run, standing in level 1."""
    w = World(_REGISTRY, EventBus())
    w.new_run(seed=1)
    w.load_level(LEVEL_1)
    return w


class TestIntegrityCarriesOver(unittest.TestCase):
    """Room loads keep integrity; chrono still refills."""

    def test_room_load_keeps_integrity(self) -> None:
        w = _world()
        w.player.anchor_integrity = 2
        w.load_level(LEVEL_2)
        self.assertEqual(w.player.anchor_integrity, 2)

    def test_room_load_refills_chrono(self) -> None:
        w = _world()
        w.player.chrono_reserve = 5.0
        w.load_level(LEVEL_2)
        self.assertAlmostEqual(w.player.chrono_reserve, C.CHRONO_RESERVE_MAX)

    def test_room_load_never_starts_below_floor(self) -> None:
        w = _world()
        w.player.anchor_integrity = 0
        w.load_level(LEVEL_2)
        self.assertEqual(w.player.anchor_integrity, C.INTEGRITY_FLOOR_BETWEEN_ROOMS)

    def test_new_run_restores_max(self) -> None:
        w = _world()
        w.player.anchor_integrity = 1
        w.new_run(seed=2)
        w.load_level(LEVEL_1)
        self.assertEqual(w.player.anchor_integrity, C.ANCHOR_INTEGRITY_MAX)

    def test_death_respawn_restores_max(self) -> None:
        w = _world()
        w.player.anchor_integrity = 0
        w._on_death(StepEvents(died="enemy"))
        self.assertEqual(w.player.anchor_integrity, C.ANCHOR_INTEGRITY_MAX)


class TestHoleIntegrity(unittest.TestCase):
    """White holes heal to max; black holes take 1 but never below the floor."""

    def test_black_hole_stops_at_floor(self) -> None:
        rs, p = RunState.new_run(seed=1), Player(px=0.0, py=0.0)
        p.anchor_integrity = C.INTEGRITY_FLOOR_BETWEEN_ROOMS
        lost = _apply_hole_consequences(rs, p, is_white=False)
        self.assertEqual(p.anchor_integrity, C.INTEGRITY_FLOOR_BETWEEN_ROOMS)
        self.assertEqual(lost, 0)

    def test_black_hole_reports_one_lost(self) -> None:
        rs, p = RunState.new_run(seed=1), Player(px=0.0, py=0.0)
        self.assertEqual(_apply_hole_consequences(rs, p, is_white=False), 1)

    def test_white_hole_heal_survives_next_room(self) -> None:
        w = _world()
        w.player.anchor_integrity = 1
        _apply_hole_consequences(w.run_state, w.player, is_white=True)
        w.load_level(LEVEL_2)
        self.assertEqual(w.player.anchor_integrity, C.ANCHOR_INTEGRITY_MAX)

    def test_black_hole_damage_survives_next_room(self) -> None:
        w = _world()
        _apply_hole_consequences(w.run_state, w.player, is_white=False)
        w.load_level(LEVEL_2)
        self.assertEqual(w.player.anchor_integrity, C.ANCHOR_INTEGRITY_MAX - 1)


class TestInformationParadoxAtFloor(unittest.TestCase):
    """Information Paradox restores what a black hole took, and no more."""

    def _world_with_paradox(self) -> World:
        from src.data.items import OwnedItem
        w = _world()
        w.item_manager.sync_owned([OwnedItem(id="closed_timelike_curve", rank=1),
                                   OwnedItem(id="event_horizon", rank=1)])
        return w

    def _resolve_black_hole(self, w: World) -> None:
        lost = _apply_hole_consequences(w.run_state, w.player, is_white=False)
        w.bus.emit(GameEvent.HOLE_RESOLVED, is_white=False, integrity_lost=lost)

    def test_undoes_the_loss(self) -> None:
        w = self._world_with_paradox()
        self._resolve_black_hole(w)
        self.assertEqual(w.player.anchor_integrity, C.ANCHOR_INTEGRITY_MAX)

    def test_no_heal_when_floor_stopped_the_loss(self) -> None:
        w = self._world_with_paradox()
        w.player.anchor_integrity = C.INTEGRITY_FLOOR_BETWEEN_ROOMS
        self._resolve_black_hole(w)
        self.assertEqual(w.player.anchor_integrity, C.INTEGRITY_FLOOR_BETWEEN_ROOMS)


if __name__ == "__main__":
    unittest.main()
