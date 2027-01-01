"""Bonestell Descent node map look: the painted backdrop, node sprites and the Art Bible rules."""
from __future__ import annotations

import os
import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.rendering import bonestell
from src.rendering.build_panel import NodeMapInfo
from src.rendering.loader import load_font
from src.rendering.star_chart import draw_node_map, warm_node_map
from src.systems.events import EventBus
from src.systems.world import World

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PLATE = (1200, 130, 680, 890)   # any text column: the backdrop can paint a plate behind it


class _Log:
    """Silent logger."""

    def log_event(self, *_: object, **__: object) -> None:
        """Discard."""

    def log_warning(self, *_: object, **__: object) -> None:
        """Discard."""


def _is_warm(rgb: tuple[int, ...]) -> bool:
    """True for amber-like pixels: clearly more red than blue (the Bible's threat colour)."""
    r, g, b = rgb[:3]
    return r > 120 and r - b > 60


def _visible_pixels(surf: pygame.Surface) -> list[tuple[int, ...]]:
    """Every pixel of a sprite that isn't fully transparent."""
    w, h = surf.get_size()
    return [tuple(surf.get_at((x, y))) for y in range(h) for x in range(w) if surf.get_at((x, y))[3] > 0]


class TestBackdrop(unittest.TestCase):
    """The painted sky is fixed, cached, sized to the screen and dark enough to read over."""

    def test_size_and_cache(self) -> None:
        a = bonestell.backdrop(C.SCREEN_WIDTH, C.SCREEN_HEIGHT)
        self.assertEqual(a.get_size(), (C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        self.assertIs(a, bonestell.backdrop(C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        self.assertIsNot(a, bonestell.backdrop(C.SCREEN_WIDTH, C.SCREEN_HEIGHT, _PLATE))  # plate is its own painting

    def test_same_painting_every_time(self) -> None:
        bonestell._backdrop.cache_clear()
        a = pygame.image.tostring(bonestell.backdrop(320, 240, (160, 40, 140, 160)), "RGB")
        bonestell._backdrop.cache_clear()
        b = pygame.image.tostring(bonestell.backdrop(320, 240, (160, 40, 140, 160)), "RGB")
        self.assertEqual(a, b)

    def test_sky_stays_in_the_background_value_band(self) -> None:
        """Bible value bands: backgrounds sit at 5–20% brightness, so the average stays low."""
        surf = bonestell.backdrop(C.SCREEN_WIDTH, C.SCREEN_HEIGHT)
        total, n = 0, 0
        for y in range(0, C.SCREEN_HEIGHT, 10):
            for x in range(0, C.SCREEN_WIDTH, 10):
                r, g, b = tuple(surf.get_at((x, y)))[:3]
                total += (r + g + b) / 3
                n += 1
        self.assertLess(total / n / 255, 0.2)

    def test_no_warm_colour_in_the_sky(self) -> None:
        surf = bonestell.backdrop(C.SCREEN_WIDTH, C.SCREEN_HEIGHT)
        for y in range(0, C.SCREEN_HEIGHT, 7):
            for x in range(0, C.SCREEN_WIDTH, 7):
                self.assertFalse(_is_warm(tuple(surf.get_at((x, y)))), (x, y))


class TestNodes(unittest.TestCase):
    """Each kind looks different; amber only marks combat; brightness follows state."""

    def test_kinds_look_different(self) -> None:
        looks = {pygame.image.tostring(bonestell.node_sprite(k, "choice"), "RGBA")
                 for k in ("combat", "hole", "rest")}
        self.assertEqual(len(looks), 3)

    def test_amber_only_on_combat(self) -> None:
        self.assertTrue(any(_is_warm(p) for p in _visible_pixels(bonestell.node_sprite("combat", "choice"))))
        for kind in ("hole", "rest"):
            self.assertFalse(any(_is_warm(p) for p in _visible_pixels(bonestell.node_sprite(kind, "choice"))), kind)

    def test_brightness_order(self) -> None:
        order = ["choice", "ahead", "visited", "future", "closed"]
        alphas = [bonestell.STATE_ALPHA[s] for s in order]
        self.assertEqual(alphas, sorted(alphas, reverse=True))

    def test_warm_up_covers_every_sprite(self) -> None:
        warm_node_map(C.SCREEN_WIDTH, C.SCREEN_HEIGHT)
        for kind in ("combat", "hole", "rest"):
            for state in bonestell.STATE_ALPHA:
                self.assertIsNotNone(bonestell.node_sprite(kind, state))


class TestArcs(unittest.TestCase):
    """Route arcs start and end on their nodes and actually bow."""

    def test_endpoints(self) -> None:
        pts = bonestell.arc_points((10, 200), (40, 100))
        self.assertEqual(pts[0], (10, 200))
        self.assertEqual(pts[-1], (40, 100))

    def test_lifts_like_a_trajectory(self) -> None:
        """A level arc rises above the straight line at its middle (mockup: quadratic lift)."""
        pts = bonestell.arc_points((100, 300), (400, 300))
        self.assertLess(min(y for _, y in pts), 300 - 10)

    def test_zero_length_is_safe(self) -> None:
        self.assertEqual(len(bonestell.arc_points((5, 5), (5, 5))), 2)


class TestHoleSecrecy(unittest.TestCase):
    """The screen looks exactly the same whether a hole is white or black."""

    def test_white_and_black_holes_draw_identically(self) -> None:
        registry = main.load_item_registry(ROOT, _Log())
        world = World(registry, EventBus())
        world.load_level(main.LEVELS[0], announce=False)
        world.new_run(11)
        rs = world.run_state
        font, small = load_font(ROOT), load_font(ROOT, C.SMALL_FONT_SIZE)
        info = NodeMapInfo(integrity=3, chrono=C.CHRONO_RESERVE_MAX, dilation_cost=25.0,
                           rotation_cost=C.GRAVITY_ROTATION_COST, rest_heal=C.ANCHOR_INTEGRITY_MAX)
        shots = []
        for white in (True, False):
            for layer in rs.run_map.layers:
                for node in layer:
                    node.is_white = white
            surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
            draw_node_map(surf, font, small, rs, C.SCREEN_WIDTH, C.SCREEN_HEIGHT, 1, info)
            shots.append(pygame.image.tostring(surf, "RGB"))
        self.assertEqual(shots[0], shots[1])


if __name__ == "__main__":
    unittest.main()
