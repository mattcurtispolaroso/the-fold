"""Anomaly room picker — returns a seeded level path for hole encounters."""
from __future__ import annotations

import os
import random

_BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_LEVEL_DIR = os.path.join(_BASE, "levels")

ANOMALY_LEVELS: list[str] = [
    os.path.join(_LEVEL_DIR, "anomaly_01.json"),
    os.path.join(_LEVEL_DIR, "anomaly_02.json"),
    os.path.join(_LEVEL_DIR, "anomaly_03.json"),
    os.path.join(_LEVEL_DIR, "anomaly_04.json"),
    os.path.join(_LEVEL_DIR, "anomaly_05.json"),
    os.path.join(_LEVEL_DIR, "anomaly_06.json"),
    os.path.join(_LEVEL_DIR, "anomaly_07.json"),
]

# Keeps the room order independent of RunState.new_run, which seeds its own RNG with run_seed.
_ROOM_ORDER_SALT = 0x5F01D


def pick_anomaly_room(run_seed: int, hole_slot: int) -> str:
    """Return a path to an anomaly room JSON for the run's `hole_slot`-th hole (0-based).

    The seed shuffles all rooms once and each hole the route enters takes the
    next one, so a run never repeats a room until every room has been used.
    """
    order = random.Random(run_seed ^ _ROOM_ORDER_SALT).sample(ANOMALY_LEVELS, len(ANOMALY_LEVELS))
    return order[hole_slot % len(order)]
