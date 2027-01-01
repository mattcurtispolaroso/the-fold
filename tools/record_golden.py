"""Record every room's scripted solve run (position per step) for the world ×2 refactor check.

Run once before a world-scale change: python tools/record_golden.py tests/data/golden_x1.json
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tests.conftest  # noqa: F401,E402
from tests import test_room_solutions as rs  # noqa: E402


def record(room: str) -> list[list[float]]:
    """Positions [px, py] after every step of the room's script."""
    pilot = rs.Pilot(room)
    trail: list[list[float]] = []
    original = pilot.step

    def step(*args: object, **kwargs: object) -> None:
        try:
            original(*args, **kwargs)
        finally:
            trail.append([round(pilot.p.px, 4), round(pilot.p.py, 4)])
    pilot.step = step
    try:
        rs.SCRIPTS[room](pilot)
    except rs.RoomDone:
        return trail
    raise SystemExit(f"{room}: script did not reach the goal")


ENEMY_STEPS = 600


def record_enemies(room: str) -> list[list[float]]:
    """Every enemy's [px, py] after each of ENEMY_STEPS idle steps (player standing at spawn)."""
    from src.systems.events import EventBus
    from src.systems.input_frame import InputFrame
    from src.systems.world import World
    w = World(rs._REGISTRY, EventBus())
    w.new_run(1)
    w.load_level(os.path.join(rs.ROOT, "levels", f"{room}.json"))
    w.player.anchor_integrity = 99          # enemy contact mustn't end the recording
    trail: list[list[float]] = []
    for _ in range(ENEMY_STEPS):
        w.step(InputFrame())
        trail.append([round(v, 4) for e in w.enemies for v in (e.px, e.py)])
    return trail


def main() -> None:
    """Record all rooms to the path given on the command line."""
    out = {room: record(room) for room in rs.SCRIPTS}
    out.update({f"enemies:{room}": record_enemies(room) for room in rs.SCRIPTS if room.startswith("level_")})
    with open(sys.argv[1], "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print({room: len(t) for room, t in out.items()})


if __name__ == "__main__":
    main()
