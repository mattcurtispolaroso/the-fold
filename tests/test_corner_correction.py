"""Jump corner correction: small head clips slide the player around the corner."""
from __future__ import annotations

import random
import unittest

import pygame

import constants as C
from src.physics import (
    GRAVITY_DOWN, GRAVITY_LEFT, GRAVITY_RIGHT, GRAVITY_UP, get_player_physics_size, resolve_collisions,
)

ALL_GRAVITIES = (GRAVITY_DOWN, GRAVITY_UP, GRAVITY_LEFT, GRAVITY_RIGHT)
CX, CY = 1000, 1000
RISE = 10.0


def _scene(gravity: tuple[int, int], side: int, overlap: int) -> list[pygame.Rect]:
    """A block just above the head (against gravity), overlapping `overlap` px on `side`."""
    w, h = get_player_physics_size(gravity)
    size = 200
    if gravity[1]:                                   # floor / ceiling: head is up / down the screen
        x = CX + w // 2 - overlap if side > 0 else CX - w // 2 + overlap - size
        y = CY - h // 2 - 4 - size if gravity[1] > 0 else CY + h // 2 + 4
    else:                                            # walls: head is left / right on the screen
        y = CY + h // 2 - overlap if side > 0 else CY - h // 2 + overlap - size
        x = CX - w // 2 - 4 - size if gravity[0] > 0 else CX + w // 2 + 4
    return [pygame.Rect(x, y, size, size)]


def _rise(gravity: tuple[int, int], rects: list[pygame.Rect], speed: float = RISE) -> tuple[float, float, float]:
    """One collision step against gravity: (sideways move, progress against gravity, speed left)."""
    w, h = get_player_physics_size(gravity)
    px, py, vx, vy, _ = resolve_collisions(CX, CY, -gravity[0] * speed, -gravity[1] * speed, w, h, rects, gravity)
    body = pygame.Rect(px - w / 2, py - h / 2, w, h)
    assert body.collidelist(rects) < 0, "ended inside geometry"
    if gravity[1]:
        return px - CX, (CY - py) * gravity[1], -vy * gravity[1]
    return py - CY, (CX - px) * gravity[0], -vx * gravity[0]


class TestCornerCorrection(unittest.TestCase):
    """Both sides, every orientation."""

    def test_small_clip_slides_around_and_keeps_rising(self) -> None:
        """The slide is exactly the overlap, away from the block; speed is kept."""
        for g in ALL_GRAVITIES:
            for side in (-1, 1):
                for overlap in (1, C.CORNER_CORRECTION_PX):
                    with self.subTest(gravity=g, side=side, overlap=overlap):
                        moved, progress, speed = _rise(g, _scene(g, side, overlap))
                        self.assertEqual(moved, -side * overlap)
                        self.assertEqual((progress, speed), (RISE, RISE))

    def test_bigger_overlap_bonks(self) -> None:
        """One pixel past the limit: no slide, the head stops at the block."""
        for g in ALL_GRAVITIES:
            for side in (-1, 1):
                with self.subTest(gravity=g, side=side):
                    moved, progress, speed = _rise(g, _scene(g, side, C.CORNER_CORRECTION_PX + 1))
                    self.assertEqual((moved, progress, speed), (0, 4, 0))

    def test_never_slides_into_a_wall_or_platform(self) -> None:
        """No room on the far side: bonk instead."""
        for g in ALL_GRAVITIES:
            w, h = get_player_physics_size(g)
            rects = _scene(g, 1, 8)
            blocker = pygame.Rect(CX - w // 2 - 40, CY - 300, 37, 600) if g[1] else \
                pygame.Rect(CX - 300, CY - h // 2 - 40, 600, 37)    # 3 px gap: less than the 8 needed
            with self.subTest(gravity=g):
                moved, progress, _ = _rise(g, rects + [blocker])
                self.assertEqual((moved, progress), (0, 4))

    def test_gap_between_two_blocks_is_not_forced(self) -> None:
        """Clipping blocks on both sides can't be solved by one slide."""
        for g in ALL_GRAVITIES:
            with self.subTest(gravity=g):
                moved, progress, _ = _rise(g, _scene(g, 1, 6) + _scene(g, -1, 6))
                self.assertEqual((moved, progress), (0, 4))

    def test_falling_never_slides(self) -> None:
        """Landing on the edge of a ledge must not push the player off it."""
        w, h = get_player_physics_size(GRAVITY_DOWN)
        ledge = [pygame.Rect(CX + w // 2 - 5, CY + h // 2 + 4, 200, 40)]
        px, py, _, _, grounded = resolve_collisions(CX, CY, 0, 10, w, h, ledge, GRAVITY_DOWN)
        self.assertEqual((px, py, grounded), (CX, CY + 4, True))

    def test_random_scenes_never_end_inside_geometry(self) -> None:
        """Fuzz: clutter around the head, fast and slow, all orientations."""
        rng = random.Random(7)
        for _ in range(4000):
            g = rng.choice(ALL_GRAVITIES)
            w, h = get_player_physics_size(g)
            body = pygame.Rect(CX - w // 2, CY - h // 2, w, h)
            rects = [pygame.Rect(CX + rng.randint(-200, 200), CY + rng.randint(-200, 200),
                                 rng.randint(5, 150), rng.randint(5, 150)) for _ in range(5)]
            _rise(g, [r for r in rects if not r.colliderect(body)], speed=rng.uniform(1, 40))


if __name__ == "__main__":
    unittest.main()
