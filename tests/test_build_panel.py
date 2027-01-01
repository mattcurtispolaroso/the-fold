"""Build data and wrapping shared by the star chart and the pause screen; the screens show true costs."""
from __future__ import annotations

import os
import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.rendering.build_panel import NodeMapInfo, item_entries, wrap_runs
from src.rendering.loader import load_font
from src.rendering.star_chart import draw_node_map
from src.systems.events import EventBus
from src.systems.spacetime import dilation_cost
from src.systems.world import World

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCREENS_DIR = os.path.join(ROOT, "docs", "playtest", "screens")
_FONT = load_font(ROOT)
_SMALL = load_font(ROOT, C.SMALL_FONT_SIZE)


class _Log:
    """Silent logger."""

    def log_event(self, *_: object, **__: object) -> None:
        """Discard."""

    def log_warning(self, *_: object, **__: object) -> None:
        """Discard."""


_REGISTRY = main.load_item_registry(ROOT, _Log())


def _world(item_count: int) -> World:
    """A fresh run owning the first `item_count` items (modifiers first, longest descriptions)."""
    w = World(_REGISTRY, EventBus())
    w.new_run(9)
    items = sorted(_REGISTRY.all_items(), key=lambda d: (d.tier != "modifier", -len(d.description)))
    w.run_state.owned_items = [{"id": d.id, "rank": 3} for d in items[:item_count]]
    return w


_WRAP_WIDTH = 560     # about a pause-screen plate's text width


class TestBuildData(unittest.TestCase):
    """Owned items come back in pick order with ranks; wrapping caps lines with an ellipsis."""

    def test_nine_items_split_with_ranks(self) -> None:
        mods, arts = item_entries(_world(9).run_state, _REGISTRY)
        self.assertEqual((len(mods), len(arts)), (C.MODIFIER_CAP, 3))
        self.assertTrue(all(m.rank == 3 for m in mods))
        self.assertTrue(all(a.rank is None for a in arts))

    def test_wrapped_lines_fit_and_cap_at_two(self) -> None:
        for d in _REGISTRY.all_items():
            lines = wrap_runs(_SMALL, [(d.description, (0, 0, 0))], _WRAP_WIDTH, 2)
            self.assertLessEqual(len(lines), 2)
            for line in lines:
                self.assertLessEqual(_SMALL.size(" ".join(w for w, _ in line))[0], _WRAP_WIDTH)

    def test_cut_text_ends_in_ellipsis(self) -> None:
        long = [("word " * 200, (0, 0, 0))]
        lines = wrap_runs(_SMALL, long, 200, 2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1][-1][0].endswith("…"))

    def test_save_node_map_screenshot(self) -> None:
        """docs/playtest/screens/node_map.png."""
        os.makedirs(SCREENS_DIR, exist_ok=True)
        w = _world(3)
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        draw_node_map(surf, _FONT, _SMALL, w.run_state, C.SCREEN_WIDTH, C.SCREEN_HEIGHT,
                      w.run_state.choices()[1], main._node_map_info(w))
        pygame.image.save(surf, os.path.join(SCREENS_DIR, "node_map.png"))
        self.assertTrue(os.path.isfile(os.path.join(SCREENS_DIR, "node_map.png")))


class TestTrueValues(unittest.TestCase):
    """The screen shows what the next room will actually use (the brief's two traps)."""

    def test_dilation_cost_matches_what_the_room_charges(self) -> None:
        w = _world(0)
        rs = w.run_state
        for _ in range(5):
            rs.choose(rs.choices()[0])
            rs.advance_node()
        shown = main._node_map_info(w).dilation_cost
        w.load_level(main.LEVELS[0], announce=False)
        w.step(main.InputBuffer().take())
        self.assertAlmostEqual(shown, w.time_dilation.cost)
        self.assertAlmostEqual(shown, dilation_cost(rs.singularity_pressure))

    def test_chrono_shows_the_refill_and_integrity_the_carry(self) -> None:
        w = _world(0)
        w.player.chrono_reserve = 3.0
        w.player.anchor_integrity = 2
        info = main._node_map_info(w)
        self.assertEqual(info.chrono, C.CHRONO_RESERVE_MAX)
        self.assertEqual(info.integrity, 2)

    def test_info_is_a_plain_dataclass(self) -> None:
        info = NodeMapInfo(3, 100.0, 25.0, 10.0, 3)
        self.assertEqual(info.rest_heal, 3)


if __name__ == "__main__":
    unittest.main()
