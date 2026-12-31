"""Rest points on the star chart (G1): restore integrity, less near the singularity.

CLAUDE.md "Proximity to Singularity": near the singularity, rest heals less.
Rests never restore fold stability or chrono (chrono refills every room anyway).
"""
from __future__ import annotations

from constants import ANCHOR_INTEGRITY_MAX, REST_FULL_HEAL_MAX_PRESSURE, REST_LATE_HEAL


def rest_heal_amount(pressure: float) -> int:
    """Integrity a rest restores at this singularity pressure: full early, a little late."""
    return ANCHOR_INTEGRITY_MAX if pressure < REST_FULL_HEAL_MAX_PRESSURE else REST_LATE_HEAL


def apply_rest(player: object, pressure: float) -> int:
    """Heal the player at a rest point. Returns the integrity actually gained."""
    before = player.anchor_integrity
    player.anchor_integrity = min(ANCHOR_INTEGRITY_MAX, before + rest_heal_amount(pressure))
    return player.anchor_integrity - before
