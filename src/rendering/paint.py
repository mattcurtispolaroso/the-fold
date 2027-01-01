"""Painting primitives for menu art: soft glows, gradients, shaded spheres, supersampled shapes, dashed curves.

Used by the node map's Bonestell look (bonestell.py). pygame's own shapes have hard,
jagged edges and no blur; these helpers build soft light with numpy and smooth edges
by drawing big and shrinking (supersampling). Everything is deterministic.
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable

import numpy as np
import pygame

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]


def _alpha_surface(alpha: np.ndarray, color: RGB) -> pygame.Surface:
    """A surface of one colour whose per-pixel alpha comes from a [height, width] array of 0-255."""
    h, w = alpha.shape
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((*color, 0))
    pixels = pygame.surfarray.pixels_alpha(surf)
    pixels[:] = np.clip(alpha, 0, 255).astype(np.uint8).T     # surfarray is indexed [x, y]
    del pixels
    return surf


def radial_glow(radius: float, color: RGB, alpha: float) -> pygame.Surface:
    """A round glow 2·radius across: `alpha` (0–1) at the centre, fading linearly to nothing at the edge."""
    size = max(2, int(2 * radius))
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.hypot(xx + 0.5 - size / 2, yy + 0.5 - size / 2) / (size / 2)
    return _alpha_surface(np.clip(1.0 - d, 0.0, 1.0) * alpha * 255, color)


def blit_glow(target: pygame.Surface, x: float, y: float, radius: float, color: RGB, alpha: float) -> None:
    """Paint a soft glow centred on (x, y)."""
    glow = radial_glow(radius, color, alpha)
    target.blit(glow, (int(x - glow.get_width() / 2), int(y - glow.get_height() / 2)))


def vertical_gradient(size: tuple[int, int], stops: list[tuple[float, RGB]]) -> pygame.Surface:
    """An opaque top-to-bottom gradient through (position 0–1, colour) stops."""
    w, h = size
    t = np.linspace(0.0, 1.0, h)
    arr = np.zeros((w, h, 3), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.interp(t, [s for s, _ in stops], [col[c] for _, col in stops])[None, :]
    return pygame.surfarray.make_surface(arr)


def vignette(size: tuple[int, int], inner: float, outer: float, alpha: float) -> pygame.Surface:
    """Black corners: transparent inside `inner`·height from the centre, `alpha` (0–1) beyond `outer`·height."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - w / 2, yy - h / 2) / h
    return _alpha_surface(np.clip((d - inner) / (outer - inner), 0.0, 1.0) * alpha * 255, (0, 0, 0))


def grain(size: tuple[int, int], seed: int, alpha: int, cell: int = 4) -> pygame.Surface:
    """Film grain: grey specks on half the cells, `cell` pixels square, at `alpha` (0–255)."""
    w, h = size
    rng = np.random.default_rng(seed)
    gw, gh = max(1, w // cell), max(1, h // cell)
    grey = rng.integers(0, 256, (gh, gw))
    mask = (rng.random((gh, gw)) < 0.5) * alpha
    small = pygame.Surface((gw, gh), pygame.SRCALPHA)
    rgb = pygame.surfarray.pixels3d(small)
    rgb[:] = np.repeat(grey.T[:, :, None], 3, axis=2)
    del rgb
    a = pygame.surfarray.pixels_alpha(small)
    a[:] = mask.T
    del a
    return pygame.transform.scale(small, (w, h))


def sphere(radius: int, light: RGB, dark: RGB, highlight: tuple[float, float]) -> pygame.Surface:
    """A shaded ball 2·radius across, lit from `highlight` (offset from the centre, in radii)."""
    size = 2 * radius
    yy, xx = np.mgrid[0:size, 0:size]
    cx = cy = radius
    hx, hy = cx + highlight[0] * radius, cy + highlight[1] * radius
    t = np.clip(np.hypot(xx - hx, yy - hy) / (1.4 * radius), 0.0, 1.0)
    inside = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy) <= radius
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    rgb = pygame.surfarray.pixels3d(surf)
    for c in range(3):
        rgb[:, :, c] = (light[c] + (dark[c] - light[c]) * t).T.astype(np.uint8)
    del rgb
    a = pygame.surfarray.pixels_alpha(surf)
    a[:] = (inside * 255).astype(np.uint8).T
    del a
    return surf


def supersampled(size: tuple[int, int], factor: int,
                 draw: Callable[[pygame.Surface, int], None]) -> pygame.Surface:
    """Call draw(big_surface, factor) on a canvas `factor`× larger, then shrink it: smooth edges."""
    big = pygame.Surface((size[0] * factor, size[1] * factor), pygame.SRCALPHA)
    draw(big, factor)
    return pygame.transform.smoothscale(big, size)


def quad_points(start: tuple[float, float], control: tuple[float, float], end: tuple[float, float],
                segments: int) -> list[tuple[float, float]]:
    """Points along a quadratic Bézier curve, both ends included."""
    (x1, y1), (cx, cy), (x2, y2) = start, control, end
    pts = []
    for i in range(segments + 1):
        t = i / segments
        u = 1 - t
        pts.append((u * u * x1 + 2 * u * t * cx + t * t * x2, u * u * y1 + 2 * u * t * cy + t * t * y2))
    return pts


def dashed_polyline(surf: pygame.Surface, pts: list[tuple[float, float]], color: RGBA, width: int,
                    dash: tuple[float, float] | None) -> None:
    """Stroke a polyline; `dash` is (on, off) lengths along the curve, or None for solid."""
    if dash is None:
        pygame.draw.lines(surf, color, False, pts, width)
        return
    on, off = dash
    period, walked = on + off, 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        seg = math.hypot(x2 - x1, y2 - y1)
        s = 0.0
        while s < seg:
            phase = (walked + s) % period
            step = min(seg - s, (on - phase) if phase < on else (period - phase))
            if phase < on:
                a, b = s / seg, (s + step) / seg
                pygame.draw.line(surf, color, (x1 + (x2 - x1) * a, y1 + (y2 - y1) * a),
                                 (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b), width)
            s += max(step, 1e-3)
        walked += seg


def rotated_ellipse(surf: pygame.Surface, color: RGBA, centre: tuple[float, float], rx: float, ry: float,
                    angle: float, width: int) -> None:
    """Stroke an ellipse turned `angle` radians (positive = counter-clockwise on screen)."""
    pad = width + 2
    temp = pygame.Surface((int(2 * rx) + 2 * pad, int(2 * ry) + 2 * pad), pygame.SRCALPHA)
    pygame.draw.ellipse(temp, color, (pad, pad, int(2 * rx), int(2 * ry)), width)
    turned = pygame.transform.rotate(temp, math.degrees(angle))
    surf.blit(turned, turned.get_rect(center=(int(centre[0]), int(centre[1]))))


def brush_strokes(surf: pygame.Surface, rng: random.Random, area: pygame.Rect, color: RGB, count: int,
                  alpha: float, angle: float, scale: float) -> None:
    """Dry-brush texture: short strokes leaning at `angle`, each at a random fraction of `alpha` (0–1)."""
    layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    for _ in range(count):
        x, y = area.x + rng.random() * area.w, area.y + rng.random() * area.h
        length = (18 + rng.random() * 70) * scale
        a = angle + (rng.random() - 0.5) * 0.3
        pygame.draw.line(layer, (*color, int(255 * alpha * rng.random())), (x, y),
                         (x + math.cos(a) * length, y + math.sin(a) * length), max(1, int((2 + rng.random() * 7) * scale)))
    surf.blit(layer, (0, 0))
