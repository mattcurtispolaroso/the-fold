"""Bonestell Descent: the node map's painted look (direction 01, picked by Matt 2026-12-31).

Rebuilt for the 1920×1080 frame (HD frame, 2026-12-31) from the design mockup
(docs/art/node-map-directions/, direction 01), whose numbers are on a 1600×900
canvas and are scaled here by the frame width. A painted sky with a nebula wash,
stars, dry brushwork and the planet the run leaves from; moons for combat (amber
hostile light), lensing holes, ringed stations for rests; route arcs that lift
like trajectories; the black hole with a tilted Fold-cyan accretion disk.

Art Bible palette only; amber marks threat (combat) and nothing else; white and
black holes look identical. Paint primitives live in paint.py.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

from src.rendering import paint

VOID = (10, 15, 17)
SKY_TOP = (12, 26, 28)
TEAL = (18, 32, 31)
NEBULA = (47, 90, 80)
RIM = (92, 143, 184)
STAR = (216, 228, 230)
STEEL = (94, 107, 117)
STEEL_HI = (154, 168, 178)
EXO = (35, 40, 45)
AMBER = (224, 144, 42)
FOLD_EDGE = (79, 209, 224)
FOLD_CORE = (191, 246, 255)
PLANET = (13, 19, 21)

MOCKUP_WIDTH = 1600            # the design mockup's canvas; its numbers are scaled by width / this
BACKDROP_SEED = 1962
_GRAIN_ALPHA = 9
_PLATE_ALPHA = 165
_PLATE_PAD = 24
_PLATE_RADIUS = 10
_VIGNETTE = (0.35, 0.95, 0.6)  # inner, outer (fractions of height), strength

NODE_R = 20                    # node radius in frame pixels
_SPRITE = 6 * NODE_R           # node sprite canvas (room for glows and the station ring)
_SS = 4                        # supersampling for sprites and the black hole
ARC_LIFT = 46                  # route arcs rise this far above the straight line at their middle

# Brightness per node state, as sprite alpha (mockup: dead .22, future .62, past .7, current 1).
STATE_ALPHA = {"choice": 255, "ahead": 215, "visited": 180, "future": 158, "closed": 56}


def backdrop(width: int, height: int, plate: tuple[int, int, int, int] | None = None) -> pygame.Surface:
    """The painted sky, optionally with a dark plate behind a text column (the future build screen)."""
    return _backdrop(width, height, None if plate is None else tuple(plate))


@lru_cache(maxsize=4)
def _backdrop(width: int, height: int, plate: tuple[int, int, int, int] | None) -> pygame.Surface:
    """Build and cache the backdrop; the same inputs always give the same painting."""
    k = width / MOCKUP_WIDTH
    rng = random.Random(BACKDROP_SEED)
    surf = paint.vertical_gradient((width, height), [(0.0, SKY_TOP), (0.55, TEAL), (1.0, VOID)])
    _paint_wash(surf, rng, k)
    _paint_stars(surf, rng, k)
    paint.brush_strokes(surf, rng, surf.get_rect(), NEBULA, int(160 * k * k), 0.05, -0.35, k)
    _paint_planet(surf, k)
    paint.brush_strokes(surf, rng, pygame.Rect(0, int(650 * k), int(520 * k), int(250 * k)),
                        STEEL, int(60 * k), 0.05, -0.2, k)
    inner, outer, strength = _VIGNETTE
    surf.blit(paint.vignette((width, height), inner, outer, strength), (0, 0))
    surf.blit(paint.grain((width, height), BACKDROP_SEED, _GRAIN_ALPHA, cell=2), (0, 0))
    if plate is not None:
        _paint_plate(surf, pygame.Rect(plate))
    return surf


def _paint_wash(surf: pygame.Surface, rng: random.Random, k: float) -> None:
    """Soft nebula clouds: overlapping glows around two centres (mockup: wash())."""
    for (x, y, rad, color, alpha, count) in ((1150, 260, 420, NEBULA, 0.22, 9), (500, 180, 300, RIM, 0.07, 5)):
        for _ in range(count):
            gx = (x + (rng.random() - 0.5) * rad * 1.4) * k
            gy = (y + (rng.random() - 0.5) * rad * 0.8) * k
            paint.blit_glow(surf, gx, gy, rad * (0.35 + rng.random() * 0.6) * k, color,
                            alpha * (0.4 + rng.random() * 0.6))


def _paint_stars(surf: pygame.Surface, rng: random.Random, k: float) -> None:
    """Star specks, mostly faint, a few bright (Bible: star white for the brightest only)."""
    w, h = surf.get_size()
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    for _ in range(int(420 * k * k)):
        x, y = rng.random() * w, rng.random() * h
        r = (rng.random() ** 4 * 2.4 + 0.5) * k
        pygame.draw.circle(layer, (*STAR, int(255 * (0.15 + rng.random() * 0.7))), (x, y), max(1.0, r))
    surf.blit(layer, (0, 0))


def _paint_planet(surf: pygame.Surface, k: float) -> None:
    """The world the run leaves from: a dark disc bottom-left, faintly lit, with a rim-lit limb."""
    cx, cy, r = -260 * k, 1320 * k, 860 * k
    pygame.draw.circle(surf, PLANET, (cx, cy), r)
    shine = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    paint.blit_glow(shine, 200 * k, 700 * k, r * 0.9, RIM, 0.16)
    mask = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    mask.fill((255, 255, 255, 0))
    pygame.draw.circle(mask, (255, 255, 255, 255), (cx, cy), r)
    shine.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)   # keep the shine on the planet
    surf.blit(shine, (0, 0))
    box = pygame.Rect(0, 0, int(2 * r), int(2 * r))
    box.center = (int(cx), int(cy))
    pygame.draw.arc(surf, _mix(RIM, VOID, 0.82), box.inflate(int(24 * k), int(24 * k)), 0.55, 1.25, int(18 * k))
    pygame.draw.arc(surf, _mix(RIM, VOID, 0.3), box, 0.55, 1.25, max(2, int(3 * k)))


def _paint_plate(surf: pygame.Surface, rect: pygame.Rect) -> None:
    """A translucent dark plate behind the build column so its text reads over the sky."""
    outer = rect.inflate(2 * _PLATE_PAD, 2 * _PLATE_PAD)
    plate = pygame.Surface(outer.size, pygame.SRCALPHA)
    pygame.draw.rect(plate, (*VOID, _PLATE_ALPHA), plate.get_rect(), border_radius=_PLATE_RADIUS)
    pygame.draw.rect(plate, (*RIM, 70), plate.get_rect(), 2, border_radius=_PLATE_RADIUS)
    surf.blit(plate, outer.topleft)


def node_sprite(kind: str, state: str) -> pygame.Surface:
    """A node drawn Bonestell-style, at the brightness for its state."""
    return _node_sprite(kind, state)


@lru_cache(maxsize=32)
def _node_sprite(kind: str, state: str) -> pygame.Surface:
    """Build and cache one node sprite, drawn big and shrunk for smooth edges."""
    surf = paint.supersampled((_SPRITE, _SPRITE), _SS, lambda big, f: _draw_node(big, kind, f))
    surf.set_alpha(STATE_ALPHA[state])
    return surf


def _draw_node(big: pygame.Surface, kind: str, f: int) -> None:
    """One node on a canvas `f`× the sprite size (mockup: d01 nodes)."""
    c, s = _SPRITE * f / 2, NODE_R * f
    if kind == "hole":
        paint.blit_glow(big, c, c, s * 2.6, FOLD_EDGE, 0.16)
        pygame.draw.circle(big, (0, 0, 0, 255), (c, c), s)
        pygame.draw.circle(big, (*FOLD_CORE, 205), (c, c), s * 1.08, int(2.4 * f))
        return
    rest = kind == "rest"
    ball = paint.sphere(int(s), STEEL_HI if rest else STEEL, STEEL if rest else EXO, (0.4, -0.4))
    big.blit(ball, (int(c - s), int(c - s)))
    box = pygame.Rect(0, 0, int(2 * s), int(2 * s))
    box.center = (int(c), int(c))
    pygame.draw.arc(big, (*RIM, 205), box, 0.2, 1.9, int(2.4 * f))
    if rest:
        paint.rotated_ellipse(big, (*STAR, 180), (c, c), s * 1.8, s * 0.45, 0.3, int(1.8 * f))
    else:
        paint.blit_glow(big, c - s * 0.3, c + s * 0.2, s * 0.62, AMBER, 0.85)


def blit_node(screen: pygame.Surface, kind: str, state: str, x: int, y: int) -> None:
    """Draw one node centred on (x, y)."""
    screen.blit(node_sprite(kind, state), (x - _SPRITE // 2, y - _SPRITE // 2))


def arc_points(start: tuple[int, int], end: tuple[int, int], lift: float = ARC_LIFT,
               segments: int = 24) -> list[tuple[int, int]]:
    """A route arc from start to end that rises above the straight line, like a trajectory."""
    if start == end:
        return [start, end]
    (x1, y1), (x2, y2) = start, end
    control = ((x1 + x2) / 2, (y1 + y2) / 2 - lift)
    pts = paint.quad_points(start, control, end, segments)
    return [(int(round(x)), int(round(y))) for x, y in pts]


def draw_arc(surf: pygame.Surface, start: tuple[int, int], end: tuple[int, int],
             color: paint.RGBA, width: int, dash: tuple[float, float] | None) -> None:
    """Draw a route arc, solid (dash=None) or dashed (on, off lengths)."""
    paint.dashed_polyline(surf, arc_points(start, end), color, width, dash)


def singularity_sprite(radius: int) -> pygame.Surface:
    """The black hole, cached per size: glow, tilted accretion rings, black core, lensing rim."""
    return _singularity_sprite(radius)


@lru_cache(maxsize=4)
def _singularity_sprite(radius: int) -> pygame.Surface:
    """Build the black hole on a canvas 8 radii across (mockup: singularity())."""
    size = 8 * radius
    return paint.supersampled((size, size), _SS, lambda big, f: _draw_singularity(big, radius * f))


def _draw_singularity(big: pygame.Surface, rad: float) -> None:
    """Draw the black hole centred on the canvas, `rad` in canvas pixels."""
    c = big.get_width() / 2
    paint.blit_glow(big, c, c, rad * 4, FOLD_EDGE, 0.10)
    for i in range(5):
        rx = rad * (1.9 + i * 0.32)
        color = FOLD_CORE if i % 2 else FOLD_EDGE
        paint.rotated_ellipse(big, (*color, int(255 * (0.18 - i * 0.025))), (c, c), rx, rx * 0.28, 0.12,
                              max(1, int(rad * (0.22 - i * 0.03))))
    pygame.draw.circle(big, (0, 0, 0, 255), (c, c), rad)
    pygame.draw.circle(big, (*FOLD_CORE, 217), (c, c), rad * 1.04, max(2, int(rad * 0.06)))
    box = pygame.Rect(0, 0, int(2.3 * rad), int(2.3 * rad))
    box.center = (int(c), int(c))
    pygame.draw.arc(big, (*FOLD_EDGE, 90), box, math.pi * 0.05, math.pi * 0.95, max(1, int(rad * 0.18)))


def draw_singularity(screen: pygame.Surface, x: int, y: int, radius: int) -> None:
    """Draw the black hole centred on (x, y)."""
    sprite = singularity_sprite(radius)
    screen.blit(sprite, sprite.get_rect(center=(x, y)))


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    """Blend two colours; t=0 gives a, t=1 gives b."""
    t = max(0.0, min(1.0, t))
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))
