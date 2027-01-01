"""Bonestell Descent: the node map drawn as a painted vista (placeholder look, picked 2026-12-31).

A Chesley Bonestell-style sky in the Art Bible palette: cold teal, nebula wash,
dry-brush texture, a rim-lit planet at the start of the route and the black hole
at the end. Combat nodes are dark moonlets with an amber hostile light, holes are
lensing rings around nothing (white and black drawn the same), and rest points are
pale stations with a ring. Routes are curved arcs.

The backdrop is generated in code from a fixed seed, so it is the same every run,
and cached by size; a painted image from the art pipeline can replace it later.
Pure draw: nothing here reads game state.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

# Art Bible palette (docs/art/ART_BIBLE.md, "Color script and palette")
VOID = (10, 15, 17)
SKY_TOP = (12, 26, 28)
SKY_MID = (18, 32, 31)
NEBULA = (47, 90, 80)
RIM = (92, 143, 184)
STAR = (216, 228, 230)
STEEL = (94, 107, 117)
STEEL_HI = (154, 168, 178)
EXO = (35, 40, 45)
AMBER = (224, 144, 42)
FOLD_EDGE = (79, 209, 224)
FOLD_CORE = (191, 246, 255)

BACKDROP_SEED = 1962
_SKY_MID_AT = 0.55             # fraction of the height where the sky reaches SKY_MID
_WASH_SCALE = 16               # nebula painted at 1/16 size, then smoothed up
_WASH_BLOBS = 60
_STAR_COUNT = 340
_BRUSH_STROKES = 420
_BRUSH_ANGLE = -0.35           # radians: strokes lean up and to the right
_PLANET_CENTRE = (-140, 980)   # off-screen, so only the limb shows bottom-left
_PLANET_R = 540
_PLATE_ALPHA = 150
_PLATE_PAD = 14
_VIGNETTE_ALPHA = 150

NODE_R = 10
_SPRITE = 64                   # node sprites are drawn on a 64×64 canvas, centred
_GLOW_ALPHA = 90
_ARC_SEGMENTS = 14
_ARC_BULGE = 0.18              # sideways bow of a route arc, as a fraction of its length
_DASH_ON, _DASH_OFF = 2, 1     # dashed arcs: segments drawn, segments skipped

# Brightness per node state, as sprite alpha.
STATE_ALPHA = {"choice": 255, "ahead": 215, "visited": 190, "future": 120, "closed": 60}


def backdrop(width: int, height: int, plate: tuple[int, int, int, int]) -> pygame.Surface:
    """The painted sky for the node map, with a dark plate behind the build column."""
    return _backdrop(width, height, tuple(plate))


@lru_cache(maxsize=2)
def _backdrop(width: int, height: int, plate: tuple[int, int, int, int]) -> pygame.Surface:
    """Build and cache the backdrop; the same inputs always give the same painting."""
    rng = random.Random(BACKDROP_SEED)
    surf = pygame.Surface((width, height))
    _paint_sky(surf)
    _paint_wash(surf, rng)
    _paint_stars(surf, rng)
    _paint_brush(surf, rng)
    _paint_planet(surf)
    _paint_vignette(surf)
    _paint_plate(surf, pygame.Rect(plate))
    return surf


def _paint_sky(surf: pygame.Surface) -> None:
    """Vertical gradient: teal at the top, deepening to void at the bottom."""
    w, h = surf.get_size()
    for y in range(h):
        t = y / max(1, h - 1)
        if t < _SKY_MID_AT:
            color = _mix(SKY_TOP, SKY_MID, t / _SKY_MID_AT)
        else:
            color = _mix(SKY_MID, VOID, (t - _SKY_MID_AT) / (1 - _SKY_MID_AT))
        pygame.draw.line(surf, color, (0, y), (w, y))


def _paint_wash(surf: pygame.Surface, rng: random.Random) -> None:
    """Soft nebula clouds: blobs painted small, then smooth-scaled up so the edges blur."""
    w, h = surf.get_size()
    small = pygame.Surface((w // _WASH_SCALE, h // _WASH_SCALE), pygame.SRCALPHA)
    sw, sh = small.get_size()
    for i in range(_WASH_BLOBS):
        color = RIM if i % 5 == 0 else NEBULA
        x = int(sw * (0.25 + 0.75 * rng.random()))
        y = int(sh * 0.7 * rng.random())
        r = max(1, int(sh * (0.05 + 0.14 * rng.random())))
        pygame.draw.circle(small, (*color, rng.randint(8, 20)), (x, y), r)
    surf.blit(pygame.transform.smoothscale(small, (w, h)), (0, 0))


def _paint_stars(surf: pygame.Surface, rng: random.Random) -> None:
    """Star specks, mostly faint, a few bright (Bible: star white for the brightest only)."""
    w, h = surf.get_size()
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    for _ in range(_STAR_COUNT):
        r = 2 if rng.random() > 0.96 else 1
        alpha = int(40 + 190 * rng.random() ** 2)
        pygame.draw.circle(layer, (*STAR, alpha), (rng.randrange(w), rng.randrange(h)), r)
    surf.blit(layer, (0, 0))


def _paint_brush(surf: pygame.Surface, rng: random.Random) -> None:
    """Dry-brush texture: short directional strokes at low alpha (Bible: visible brushwork)."""
    w, h = surf.get_size()
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(_BRUSH_STROKES):
        color = STEEL if i % 4 == 0 else NEBULA
        x, y = rng.randrange(w), rng.randrange(h)
        length = 10 + 40 * rng.random()
        angle = _BRUSH_ANGLE + (rng.random() - 0.5) * 0.3
        end = (x + math.cos(angle) * length, y + math.sin(angle) * length)
        pygame.draw.line(layer, (*color, rng.randint(6, 22)), (x, y), end, rng.randint(2, 5))
    surf.blit(layer, (0, 0))


def _paint_planet(surf: pygame.Surface) -> None:
    """The world the run starts from: a dark disc with a rim-lit limb, bottom-left."""
    pygame.draw.circle(surf, (13, 19, 21), _PLANET_CENTRE, _PLANET_R)
    box = pygame.Rect(0, 0, 2 * _PLANET_R, 2 * _PLANET_R)
    box.center = _PLANET_CENTRE
    pygame.draw.arc(surf, RIM, box, math.radians(35), math.radians(80), 3)
    halo = box.inflate(18, 18)
    pygame.draw.arc(surf, _mix(RIM, VOID, 0.75), halo, math.radians(35), math.radians(80), 8)


def _paint_vignette(surf: pygame.Surface) -> None:
    """Darken the corners, painted small and smoothed up like the nebula."""
    w, h = surf.get_size()
    small = pygame.Surface((32, 24), pygame.SRCALPHA)
    for y in range(24):
        for x in range(32):
            d = math.hypot((x - 15.5) / 16, (y - 11.5) / 12)
            small.set_at((x, y), (0, 0, 0, int(_VIGNETTE_ALPHA * max(0.0, d - 0.6) / 0.6)))
    surf.blit(pygame.transform.smoothscale(small, (w, h)), (0, 0))


def _paint_plate(surf: pygame.Surface, rect: pygame.Rect) -> None:
    """A translucent dark plate behind the build column so its text reads over the sky."""
    plate = pygame.Surface(rect.inflate(2 * _PLATE_PAD, 2 * _PLATE_PAD).size, pygame.SRCALPHA)
    pygame.draw.rect(plate, (*VOID, _PLATE_ALPHA), plate.get_rect(), border_radius=6)
    pygame.draw.rect(plate, (*RIM, 60), plate.get_rect(), 1, border_radius=6)
    surf.blit(plate, (rect.x - _PLATE_PAD, rect.y - _PLATE_PAD))


def node_sprite(kind: str, state: str) -> pygame.Surface:
    """A node drawn Bonestell-style, at the brightness for its state."""
    return _node_sprite(kind, state)


@lru_cache(maxsize=32)
def _node_sprite(kind: str, state: str) -> pygame.Surface:
    """Build and cache one node sprite."""
    surf = pygame.Surface((_SPRITE, _SPRITE), pygame.SRCALPHA)
    c = _SPRITE // 2
    if kind == "hole":
        _glow(surf, FOLD_EDGE, int(NODE_R * 2.2))
        pygame.draw.circle(surf, (0, 0, 0), (c, c), NODE_R)
        pygame.draw.circle(surf, FOLD_CORE, (c, c), NODE_R + 1, 2)
    else:
        lit = kind == "rest"
        pygame.draw.circle(surf, STEEL if lit else EXO, (c, c), NODE_R)
        pygame.draw.circle(surf, STEEL_HI if lit else STEEL, (c + 3, c - 3), NODE_R - 4)
        box = pygame.Rect(c - NODE_R, c - NODE_R, 2 * NODE_R, 2 * NODE_R)
        pygame.draw.arc(surf, RIM, box, math.radians(10), math.radians(110), 2)
        if kind == "combat":
            _glow(surf, AMBER, NODE_R, offset=(-3, 2))
            pygame.draw.circle(surf, AMBER, (c - 3, c + 2), 3)
        else:
            ring = pygame.Rect(0, 0, int(NODE_R * 3.6), NODE_R)
            ring.center = (c, c)
            pygame.draw.ellipse(surf, STAR, ring, 1)
    surf.set_alpha(STATE_ALPHA[state])
    return surf


def _glow(surf: pygame.Surface, color: tuple[int, int, int], radius: int,
          offset: tuple[int, int] = (0, 0)) -> None:
    """A soft round glow: rings of rising alpha, drawn outside in."""
    c = _SPRITE // 2
    centre = (c + offset[0], c + offset[1])
    layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        alpha = int(_GLOW_ALPHA * (1 - r / radius) ** 1.5)
        pygame.draw.circle(layer, (*color, alpha), centre, r)
    surf.blit(layer, (0, 0))


def blit_node(screen: pygame.Surface, kind: str, state: str, x: int, y: int) -> None:
    """Draw one node centred on (x, y)."""
    screen.blit(node_sprite(kind, state), (x - _SPRITE // 2, y - _SPRITE // 2))


def arc_points(start: tuple[int, int], end: tuple[int, int]) -> list[tuple[int, int]]:
    """A route arc from start to end, bowed to the right like a trajectory."""
    (x1, y1), (x2, y2) = start, end
    length = math.hypot(x2 - x1, y2 - y1)
    if length == 0:
        return [start, end]
    nx, ny = -(y2 - y1) / length, (x2 - x1) / length
    cx = (x1 + x2) / 2 + nx * length * _ARC_BULGE
    cy = (y1 + y2) / 2 + ny * length * _ARC_BULGE
    points = []
    for i in range(_ARC_SEGMENTS + 1):
        t = i / _ARC_SEGMENTS
        u = 1 - t
        points.append((int(u * u * x1 + 2 * u * t * cx + t * t * x2),
                       int(u * u * y1 + 2 * u * t * cy + t * t * y2)))
    return points


def draw_arc(screen: pygame.Surface, start: tuple[int, int], end: tuple[int, int],
             color: tuple[int, int, int], width: int, dashed: bool) -> None:
    """Draw a route arc, solid or dashed."""
    points = arc_points(start, end)
    if not dashed:
        pygame.draw.lines(screen, color, False, points, width)
        return
    period = _DASH_ON + _DASH_OFF
    for i in range(len(points) - 1):
        if i % period < _DASH_ON:
            pygame.draw.line(screen, color, points[i], points[i + 1], width)


def draw_singularity(screen: pygame.Surface, x: int, y: int, radius: int) -> None:
    """The black hole: a tilted accretion disk in Fold cyan around a black core."""
    layer = pygame.Surface((radius * 8, radius * 8), pygame.SRCALPHA)
    c = radius * 4
    for i in range(4):
        w = int(radius * (3.6 + i * 0.6))
        disk = pygame.Rect(0, 0, w, max(2, w // 4))
        disk.center = (c, c)
        color = FOLD_CORE if i % 2 else FOLD_EDGE
        pygame.draw.ellipse(layer, (*color, 70 - i * 14), disk, max(1, radius // 6))
    screen.blit(layer, (x - c, y - c))
    pygame.draw.circle(screen, (0, 0, 0), (x, y), radius)
    pygame.draw.circle(screen, FOLD_CORE, (x, y), radius + 1, 2)


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    """Blend two colours; t=0 gives a, t=1 gives b."""
    t = max(0.0, min(1.0, t))
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))
