"""The active jump/run tuning, switchable while playing (movement session, 2026-12-30).

A development tool: Matt compares presets in game (F4 with the F3 overlay open)
and picks one. A preset only changes when someone presses the key, never by
itself, so the Physics Rule in CLAUDE.md holds. Once one is chosen, its values
move into the plain constants and this module goes away.

Everything that moves the player reads active() instead of the raw constants.
"""
from __future__ import annotations

from dataclasses import dataclass

from constants import (
    ACCEL, AIR_ACCEL, AIR_DECEL, DECEL, DEFAULT_JUMP_PRESET, GRAVITY_STRENGTH, HARD_LAND_VELOCITY,
    JUMP_PRESETS, JUMP_SPEED, MAX_MOVE_SPEED, PEAK_GRAVITY_MULT, PEAK_GRAVITY_MULT_RELEASED,
)


@dataclass(frozen=True)
class JumpPreset:
    """One complete set of player movement numbers (px and physics steps)."""

    name: str
    gravity: float = GRAVITY_STRENGTH
    jump_speed: float = JUMP_SPEED
    move_speed: float = MAX_MOVE_SPEED
    accel: float = ACCEL
    decel: float = DECEL
    air_accel: float = AIR_ACCEL
    air_decel: float = AIR_DECEL
    peak_mult_held: float = PEAK_GRAVITY_MULT
    peak_mult_released: float = PEAK_GRAVITY_MULT_RELEASED
    hard_land_velocity: float = HARD_LAND_VELOCITY


PRESETS: dict[str, JumpPreset] = {name: JumpPreset(name=name, **values)
                                  for name, values in JUMP_PRESETS.items()}
_active: JumpPreset = PRESETS[DEFAULT_JUMP_PRESET]


def active() -> JumpPreset:
    """The preset in use right now."""
    return _active


def set_active(name: str) -> JumpPreset:
    """Switch to a preset by name."""
    global _active
    _active = PRESETS[name]
    return _active


def cycle() -> JumpPreset:
    """Switch to the next preset, wrapping round."""
    names = list(PRESETS)
    return set_active(names[(names.index(_active.name) + 1) % len(names)])
