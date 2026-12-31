"""Room turn: rotate the room on screen so gravity always points down (prototype, V key).

Presentation only. Physics, levels and enemies stay in world space; renderers
turn finished screen positions about the screen centre just before drawing. The
background and HUD are never turned, so the room reads as moving in space.

Screen convention: x right, y down; a positive angle turns the picture clockwise.
"""
from __future__ import annotations

import math

import constants as C

Vec = tuple[float, float]


def angle_for(gravity: tuple[int, int]) -> float:
    """Angle that puts this gravity direction at the bottom of the screen."""
    return math.atan2(gravity[0], gravity[1])


def turn(x: float, y: float, cos_sin: Vec) -> Vec:
    """Rotate a vector by (cos, sin)."""
    c, s = cos_sin
    return x * c - y * s, x * s + y * c


class RoomView:
    """The room's current angle on screen, easing toward the latest gravity direction."""

    def __init__(self, enabled: bool = C.ROOM_TURNS_DEFAULT) -> None:
        """Start level, or permanently level when disabled."""
        self.enabled = enabled
        self.gravity: tuple[int, int] = (0, 1)
        self.angle = 0.0
        self._start = 0.0
        self._target = 0.0
        self._age = C.ROOM_TURN_DURATION

    def set_enabled(self, enabled: bool) -> None:
        """Switch modes; the view jumps straight to the right angle."""
        self.enabled = enabled
        self.snap(self.gravity)

    def snap(self, gravity: tuple[int, int]) -> None:
        """Face this gravity immediately (level load, respawn, mode switch)."""
        self.gravity = gravity
        self.angle = self._start = self._target = angle_for(gravity) if self.enabled else 0.0
        self._age = C.ROOM_TURN_DURATION

    def turn_to(self, gravity: tuple[int, int], instant: bool = False) -> None:
        """Ease to a new gravity the short way round, from wherever the view is now."""
        self.gravity = gravity
        if instant or not self.enabled:
            self.snap(gravity)
            return
        gap = math.remainder(angle_for(gravity) - self.angle, math.tau)
        if gap <= -math.pi + 1e-6:
            gap = math.pi   # half turns always go the same way as R
        self._start, self._target, self._age = self.angle, self.angle + gap, 0.0

    def update(self, dt: float) -> None:
        """Advance the turn: fast start, soft stop."""
        if self._age >= C.ROOM_TURN_DURATION:
            return
        self._age = min(C.ROOM_TURN_DURATION, self._age + dt)
        left = 1.0 - self._age / C.ROOM_TURN_DURATION
        self.angle = self._start + (self._target - self._start) * (1.0 - left ** 3)

    @property
    def cos_sin(self) -> Vec:
        """(cos, sin) of the current angle; exactly (1, 0) when level."""
        return (1.0, 0.0) if self.angle == 0.0 else (math.cos(self.angle), math.sin(self.angle))

    def point(self, x: float, y: float, size: tuple[int, int]) -> Vec:
        """Turn a screen point about the screen centre."""
        cx, cy = size[0] / 2.0, size[1] / 2.0
        dx, dy = turn(x - cx, y - cy, self.cos_sin)
        return cx + dx, cy + dy

    def world_axes(self, screen_x: int) -> tuple[int, int]:
        """World (move_x, move_y) for a left/right press, using the final angle, not mid-turn."""
        c, s = math.cos(angle_for(self.gravity)), math.sin(angle_for(self.gravity))
        return round(screen_x * c), round(-screen_x * s)
