"""The player's movement tuning, read by everything that moves the player.

Matt compared several presets in game and locked Glide on 2026-12-31; its
numbers are now the plain constants in constants.py, and the J switch is gone.
This module stays as the one seam that reads them (and that tests patch to
try other values), so movement code never imports the raw constants directly.
"""
from __future__ import annotations

from dataclasses import dataclass

from constants import (
    ACCEL, AIR_ACCEL, AIR_DECEL, DECEL, GRAVITY_STRENGTH, HARD_LAND_VELOCITY, JUMP_SPEED,
    MAX_MOVE_SPEED, PEAK_GRAVITY_MULT, PEAK_GRAVITY_MULT_RELEASED,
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


_active: JumpPreset = JumpPreset(name="Glide")


def active() -> JumpPreset:
    """The movement tuning in use."""
    return _active
