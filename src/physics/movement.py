"""Player movement physics — acceleration, jumping, jump cut.

All functions read gravity direction from parameters, not hardcoded axes.
"""
from __future__ import annotations

from constants import JUMP_CUT_MULTIPLIER
from src.physics import feel_presets
from src.physics.gravity import GravityDir, gravity_is_vertical, gravity_speed


def apply_lateral_movement(
    vx: float, vy: float,
    move_input: int,
    gravity_dir: GravityDir,
    on_ground: bool,
) -> tuple[float, float]:
    """Apply acceleration or deceleration along the lateral axis.

    move_input: -1, 0, or 1 along the lateral axis.
    Returns updated (vx, vy).
    """
    feel = feel_presets.active()
    accel = feel.accel if on_ground else feel.air_accel
    decel = feel.decel if on_ground else feel.air_decel
    grav_vert = gravity_is_vertical(gravity_dir)

    if grav_vert:
        vx = _accel_decel(vx, move_input, accel, decel, feel.move_speed)
    else:
        vy = _accel_decel(vy, move_input, accel, decel, feel.move_speed)
    return vx, vy


def _accel_decel(
    vel: float, move_input: int, accel: float, decel: float, max_speed: float,
) -> float:
    """Apply acceleration or deceleration to a single axis velocity."""
    if move_input != 0:
        vel += move_input * accel
        vel = max(-max_speed, min(max_speed, vel))
    else:
        if abs(vel) < decel:
            vel = 0.0
        else:
            vel -= decel if vel > 0 else -decel
    return vel


def apply_jump_impulse(
    vx: float, vy: float,
    gravity_dir: GravityDir,
) -> tuple[float, float]:
    """Apply jump velocity opposite to gravity direction."""
    speed = feel_presets.active().jump_speed
    vx -= gravity_dir[0] * speed
    vy -= gravity_dir[1] * speed
    return vx, vy


def apply_jump_cut(
    vx: float, vy: float,
    gravity_dir: GravityDir,
) -> tuple[float, float]:
    """Cut velocity for variable jump height on early key release.

    Only cuts if player is still moving against gravity.
    Returns updated (vx, vy).
    """
    going_up = gravity_speed(vx, vy, gravity_dir) < 0
    if not going_up:
        return vx, vy

    if gravity_is_vertical(gravity_dir):
        vy *= JUMP_CUT_MULTIPLIER
    else:
        vx *= JUMP_CUT_MULTIPLIER
    return vx, vy
