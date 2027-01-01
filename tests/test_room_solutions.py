"""Scripted solutions: every room can be finished through the real World.step.

Scripts steer by position and state (walk to x, jump to a platform, rotate until
gravity points right), never by frame counts, so they survive a retune of the
jump. Enemies are removed, because these prove the layout works, not the fight.
Hard landings still cost integrity; a script may lose some but must never die.

The same scripts are rerun under every jump preset (see SUMMARY.md, 2026-12-30).
"""
from __future__ import annotations

import os
import unittest
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

import pygame

from constants import AIR_DECEL, DECEL
from src.physics import GRAVITY_DOWN, GRAVITY_RIGHT, GRAVITY_UP, GravityDir, gravity_is_vertical
from src.physics import feel_presets
from src.systems.events import EventBus
from src.systems.input_frame import InputFrame
from src.systems.world import World
from tests.test_spawn_grounding import _REGISTRY, ROOT

MAX_STEPS = 60 * 60          # one minute of play per room
ARRIVE_PX = 6.0              # close enough to a walk target


class RoomFailed(Exception):
    """The script could not finish the room."""


class RoomDone(Exception):
    """The goal was reached."""


@dataclass
class RoomResult:
    """Outcome of running one room's script."""

    solved: bool
    steps: int
    integrity_lost: int
    reason: str = ""


class Pilot:
    """Plays a room with simple, state-driven moves."""

    def __init__(self, room: str) -> None:
        """Load the room as the game does, minus its enemies."""
        self.w = World(_REGISTRY, EventBus())
        self.w.new_run(1)
        self.w.load_level(os.path.join(ROOT, "levels", f"{room}.json"), anomaly="anomaly" in room)
        self.w.enemies.clear()
        self.p = self.w.player
        self.steps = 0
        self.lost = 0

    # --- One step ---

    def step(self, move: int = 0, jump: bool = False, release: bool = False,
             rotate: bool = False, dilate: bool = False) -> None:
        """Advance one physics step; `move` is along the current lateral axis."""
        before = self.p.anchor_integrity
        held = not release and (jump or self.p.jumping)   # keep the key down for a full jump
        ev = self.w.step(InputFrame(move_x=move, move_y=move, jump_held=held, jump_pressed=jump,
                                    jump_released=release,
                                    rotate_pressed=rotate, dilate_pressed=dilate))
        self.steps += 1
        if ev.died:
            raise RoomFailed(f"died ({ev.died}) at ({self.p.px:.0f}, {self.p.py:.0f})")
        self.lost += max(0, before - self.p.anchor_integrity)
        if ev.goal:
            raise RoomDone
        if self.steps >= MAX_STEPS:
            raise RoomFailed(f"stuck at ({self.p.px:.0f}, {self.p.py:.0f}) gravity {self.p.gravity_dir}")

    @property
    def lateral(self) -> float:
        """Position along the axis the player walks on: x on floor/ceiling, y on walls."""
        return self.p.px if gravity_is_vertical(self.p.gravity_dir) else self.p.py

    def _toward(self, target: float) -> int:
        """-1, 0 or +1 toward a lateral target, letting go early enough to coast to a stop."""
        gap = target - self.lateral
        if abs(gap) <= ARRIVE_PX:
            return 0
        speed = self.p.vx if gravity_is_vertical(self.p.gravity_dir) else self.p.vy
        braking = speed * speed / (2 * (DECEL if self.p.on_ground else AIR_DECEL))
        if speed * gap > 0 and braking >= abs(gap):
            return 0
        return 1 if gap > 0 else -1

    # --- Moves ---

    def walk_to(self, target: float) -> None:
        """Walk (or drift, if airborne) to `target`."""
        while abs(target - self.lateral) > ARRIVE_PX:
            self.step(self._toward(target))

    def drift_to_goal(self, target: float) -> None:
        """Hold a lateral position while falling, until the goal."""
        while True:
            self.step(self._toward(target))

    def settle(self) -> None:
        """Do nothing until standing on something."""
        self.step()
        while not self.p.on_ground:
            self.step()

    def jump_to(self, target: float) -> None:
        """Full jump, steering toward `target`, until landed."""
        self.step(self._toward(target), jump=True)
        while not self.p.on_ground:
            self.step(self._toward(target))

    def climb_to(self, target: float, ledge_top: float) -> None:
        """Jump straight up beside a ledge (normal gravity), then steer onto it once above it."""
        self.step(0, jump=True)
        while not self.p.on_ground:
            above = self.p.py + self.p.player_h / 2 <= ledge_top
            self.step(self._toward(target) if above else 0)

    def rotate_to(self, gravity: GravityDir) -> None:
        """Press R whenever it is available until gravity points the given way."""
        while self.p.gravity_dir != gravity:
            self.step(rotate=self.w.rotation_cooldown <= 0)

    def freeze_when(self, ready: Callable[[], bool]) -> None:
        """Wait for `ready`, then use Time Dilation."""
        while not ready():
            self.step()
        self.step(dilate=True)

    def run_to_goal(self, move: int) -> None:
        """Hold a direction until the goal."""
        while True:
            self.step(move)


# --- One script per room ---------------------------------------------------------

def _level_01(p: Pilot) -> None:
    """Turn sideways to fit under the dividing wall, then climb back to the goal ledge."""
    p.walk_to(420)
    p.rotate_to(GRAVITY_RIGHT)
    p.settle()                       # through the gap, onto the far wall
    p.rotate_to(GRAVITY_DOWN)
    p.settle()
    p.walk_to(618)
    p.climb_to(720, ledge_top=620)   # the goal ledge
    p.run_to_goal(1)


def _level_02(p: Pilot) -> None:
    """Flip onto the ceiling and walk over the void."""
    p.rotate_to(GRAVITY_UP)
    p.settle()
    p.run_to_goal(1)


def _level_03(p: Pilot) -> None:
    """Cross on the ceiling, drop to the right wall, walk down it."""
    p.rotate_to(GRAVITY_UP)
    p.settle()
    p.walk_to(2060)                  # the zone turns gravity right on the way
    p.settle()
    p.run_to_goal(1)


def _level_04(p: Pilot) -> None:
    """Upper route: freeze the moving platform and use it as a stepping stone."""
    mover = p.w.level.moving_platforms[1]
    p.walk_to(60)
    p.jump_to(190)                   # ledge at y=680
    p.walk_to(225)
    p.freeze_when(lambda: mover.rect.x <= 450)
    p.jump_to(mover.rect.centerx)
    p.jump_to(740)                   # ledge at y=500
    p.run_to_goal(1)


def _level_05(p: Pilot) -> None:
    """Walk into the inverted zone, fall to the ceiling, hop the step."""
    while p.p.gravity_dir == GRAVITY_DOWN:
        p.step(1)
    p.walk_to(690)
    p.settle()
    p.walk_to(940)
    p.jump_to(1100)
    p.run_to_goal(1)


def _level_06(p: Pilot) -> None:
    """Fall sideways across the void to the far wall, then walk up it."""
    p.rotate_to(GRAVITY_RIGHT)
    p.settle()
    p.run_to_goal(-1)


def _level_07(p: Pilot) -> None:
    """Run the floor (the challenge is the enemies)."""
    p.run_to_goal(1)


def _level_08(p: Pilot) -> None:
    """Fall sideways under the wall, flip up, enter the inverted chamber, jump to the goal."""
    p.walk_to(400)
    p.rotate_to(GRAVITY_RIGHT)
    p.settle()                       # far wall, below the slab
    p.rotate_to(GRAVITY_UP)
    p.settle()                       # underside of the slab
    p.walk_to(840)                   # off its left end, up into the chamber
    p.settle()
    p.walk_to(1715)
    p.jump_to(1715)


def _anomaly_01(p: Pilot) -> None:
    """Too tall for the crawlway standing up: go through sideways."""
    p.rotate_to(GRAVITY_RIGHT)
    p.run_to_goal(0)


def _anomaly_02(p: Pilot) -> None:
    """Walk up the block's face and fall past it."""
    p.drift_to_goal(140)


def _anomaly_03(p: Pilot) -> None:
    """Walk the ceiling over the pillar, double-tap R to flip down, walk to the goal."""
    p.walk_to(740)                   # well past the pillar: the first turn drifts back left
    p.rotate_to(GRAVITY_DOWN)
    p.settle()
    p.run_to_goal(1)


def _anomaly_04(p: Pilot) -> None:
    """Drop through the gap between the barriers."""
    p.walk_to(300)
    p.run_to_goal(1)


def _anomaly_05(p: Pilot) -> None:
    """Jump the edge; the zone carries you up to the ceiling."""
    p.walk_to(350)
    p.step(1, jump=True)
    p.run_to_goal(1)


def _anomaly_06(p: Pilot) -> None:
    """Jump the edge; the zone pulls you to the wall. Walk up it."""
    p.walk_to(350)
    p.step(1, jump=True)
    while p.p.gravity_dir == GRAVITY_DOWN:
        p.step(1)
    p.settle()
    p.run_to_goal(-1 if p.p.py > 200 else 1)


TWO_CLOCKS_FLOOR = 480       # a door is walkable once its top sinks to the floor line
HUMAN_REACTION_STEPS = 20    # ~0.33 s to notice a door opened (Two Clocks was unbeatable by hand at 0)


def _anomaly_07(p: Pilot, late: bool = False) -> None:
    """Freeze the plain door open; the striped door ignores the freeze, so wait for it to open.

    Played like a person: freeze at the first (or, with `late`, the last) moment the
    plain door is walkable, and react a beat after the striped door opens.
    """
    plain, striped = p.w.level.moving_platforms
    p.walk_to(230)                                       # just short of the double door
    if late:
        p.freeze_when(lambda: plain.delta[1] < 0 and plain.rect.y <= TWO_CLOCKS_FLOOR + 1)
    else:
        p.freeze_when(lambda: plain.delta[1] > 0 and plain.rect.y >= TWO_CLOCKS_FLOOR)
    while striped.rect.y < TWO_CLOCKS_FLOOR:
        p.step()                                         # striped door keeps cycling: wait for it
    for _ in range(HUMAN_REACTION_STEPS):
        p.step()
    p.run_to_goal(1)


SCRIPTS: dict[str, Callable[[Pilot], None]] = {
    "level_01": _level_01, "level_02": _level_02, "level_03": _level_03, "level_04": _level_04,
    "level_05": _level_05, "level_06": _level_06, "level_07": _level_07,
    "level_08": _level_08,
    "anomaly_01": _anomaly_01, "anomaly_02": _anomaly_02, "anomaly_03": _anomaly_03,
    "anomaly_04": _anomaly_04, "anomaly_05": _anomaly_05, "anomaly_06": _anomaly_06,
    "anomaly_07": _anomaly_07,
}


def run_room(room: str) -> RoomResult:
    """Run a room's script under whatever physics is currently active."""
    pilot = Pilot(room)
    try:
        SCRIPTS[room](pilot)
        reason = "script ended before the goal"
    except RoomDone:
        return RoomResult(True, pilot.steps, pilot.lost)
    except RoomFailed as exc:
        reason = str(exc)
    return RoomResult(False, pilot.steps, pilot.lost, reason)


def goal_is_connected(room: str, box: int = 10, grid: int = 10) -> bool:
    """True if a tiny box could drift from spawn to goal, ignoring gravity and moving platforms.

    Far more generous than real movement: False means the room is walled off.
    """
    level = Pilot(room).w.level
    walls = [pygame.Rect(p.x, p.y, p.w, p.h) for p in level.level_data.static_platforms]
    start = tuple(int(c // grid * grid) for c in level.spawn)
    queue, seen = deque([start]), {start}
    while queue:
        x, y = queue.popleft()
        if level.goal_rect.collidepoint(x, y):
            return True
        for nxt in ((x + grid, y), (x - grid, y), (x, y + grid), (x, y - grid)):
            inside = 0 <= nxt[0] <= level.level_width and 0 <= nxt[1] <= level.level_height
            body = pygame.Rect(nxt[0] - box // 2, nxt[1] - box // 2, box, box)
            if nxt not in seen and inside and body.collidelist(walls) < 0:
                seen.add(nxt)
                queue.append(nxt)
    return False


class TestRoomSolutions(unittest.TestCase):
    """Every room is finishable on the default physics."""

    def test_scripted_solutions_reach_the_goal(self) -> None:
        """No script may die or get stuck."""
        for room in SCRIPTS:
            with self.subTest(room=room):
                result = run_room(room)
                self.assertTrue(result.solved, result.reason)

    def test_scripted_solutions_work_under_every_preset(self) -> None:
        """A retuned jump must not break a room."""
        self.addCleanup(feel_presets.set_active, feel_presets.active().name)
        for preset in feel_presets.PRESETS:
            feel_presets.set_active(preset)
            for room in SCRIPTS:
                with self.subTest(preset=preset, room=room):
                    result = run_room(room)
                    self.assertTrue(result.solved, result.reason)

    def test_goals_are_not_walled_off(self) -> None:
        """Spawn and goal share the same open space (level_08 was sealed until 2026-12-30)."""
        for room in SCRIPTS:
            with self.subTest(room=room):
                self.assertTrue(goal_is_connected(room))


if __name__ == "__main__":
    unittest.main()
