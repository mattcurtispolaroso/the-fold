"""The build panel (off the node map since 2026-12-31; a future screen) fits a full build and shows true costs."""
from __future__ import annotations

import os
import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.rendering import build_panel
from src.rendering import bonestell
from src.rendering.build_panel import PANEL_RECT, NodeMapInfo, draw_build_panel, item_entries, wrap_runs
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


def _draw(w: World) -> tuple[pygame.Surface, int]:
    """The build panel on the painted sky (a preview of the future build screen) and its bottom edge."""
    surf = bonestell.backdrop(C.SCREEN_WIDTH, C.SCREEN_HEIGHT, tuple(PANEL_RECT)).copy()
    bottom = draw_build_panel(surf, _FONT, _SMALL, w.run_state, _REGISTRY, main._node_map_info(w), PANEL_RECT)
    return surf, bottom


class TestFit(unittest.TestCase):
    """Empty, 3-item and full (9-item) builds draw inside the screen."""

    def test_nine_items_fit(self) -> None:
        w = _world(9)
        mods, arts = item_entries(w.run_state, _REGISTRY)
        self.assertEqual((len(mods), len(arts)), (C.MODIFIER_CAP, 3))
        _, bottom = _draw(w)
        self.assertLessEqual(bottom, C.SCREEN_HEIGHT)

    def test_empty_and_three_items_draw(self) -> None:
        for n in (0, 3):
            _, bottom = _draw(_world(n))
            self.assertLessEqual(bottom, C.SCREEN_HEIGHT)

    def test_wrapped_lines_fit_the_column_and_cap_at_two(self) -> None:
        for d in _REGISTRY.all_items():
            lines = wrap_runs(_SMALL, [(d.name + " R3", (0, 0, 0)), ("—", (0, 0, 0)),
                                       (d.description, (0, 0, 0))],
                              PANEL_RECT.width, build_panel.ITEM_MAX_LINES)
            self.assertLessEqual(len(lines), build_panel.ITEM_MAX_LINES)
            for line in lines:
                self.assertLessEqual(_SMALL.size(" ".join(w for w, _ in line))[0], PANEL_RECT.width)

    def test_cut_text_ends_in_ellipsis(self) -> None:
        long = [("word " * 200, (0, 0, 0))]
        lines = wrap_runs(_SMALL, long, 200, 2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1][-1][0].endswith("…"))

    def test_save_review_screenshots(self) -> None:
        """docs/playtest/screens: the node map, and the build panel with 0, 3 and 9 items."""
        os.makedirs(SCREENS_DIR, exist_ok=True)
        for n in (0, 3, 9):
            surf, _ = _draw(_world(n))
            pygame.image.save(surf, os.path.join(SCREENS_DIR, f"build_panel_{n}_items.png"))
        w = _world(3)
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        draw_node_map(surf, _FONT, _SMALL, w.run_state, C.SCREEN_WIDTH, C.SCREEN_HEIGHT,
                      w.run_state.choices()[1], main._node_map_info(w))
        pygame.image.save(surf, os.path.join(SCREENS_DIR, "node_map.png"))
        for name in ("node_map.png", "build_panel_9_items.png"):
            self.assertTrue(os.path.isfile(os.path.join(SCREENS_DIR, name)))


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
