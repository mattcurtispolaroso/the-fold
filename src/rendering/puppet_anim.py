"""Puppet animation: data-driven clips of keyframed joint angles (player).

Clips live in assets/data/animations/player_puppet.json. Each clip is either a
single "pose" or a looping list of "keys" ({"t": seconds, "pose": {...}}) over a
"duration". Sampling eases between keys; switching clips cross-fades over
PUPPET_BLEND_TIME. On-ground clips are grounded: the figure is shifted so the
lowest foot stays on the floor whatever the knees are doing.

Tuning an animation is editing numbers in the JSON — no new art.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

import pygame

import constants as C
from src.physics.feel_presets import active as active_feel
from src.rendering.puppet import PartQuad, Rig, ScreenPlacement, darkened, draw_software

Pose = dict[str, float]

# Animation state name (PlayerState.name.lower()) → clip name
STATE_CLIPS: dict[str, str] = {
    "idle": "idle", "walk": "walk", "jump_rising": "jump_rising",
    "jump_peak": "jump_peak", "jump_falling": "jump_falling", "land": "land",
}
WALK_MIN_RATE: float = 0.35   # walk cycle never plays slower than this fraction of full speed


def smoothstep(t: float) -> float:
    """Ease-in-out 0→1."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def blend(a: Pose, b: Pose, t: float) -> Pose:
    """Interpolate two poses joint by joint (missing joints count as 0)."""
    return {k: a.get(k, 0.0) + (b.get(k, 0.0) - a.get(k, 0.0)) * t for k in set(a) | set(b)}


@dataclass
class Clip:
    """A looping keyframed clip, or a held single pose (one key)."""

    keys: list[tuple[float, Pose]]
    duration: float = 1.0
    grounded: bool = True

    @classmethod
    def from_dict(cls, d: dict) -> Clip:
        """Parse one clip from the animation JSON."""
        if "pose" in d:
            return cls([(0.0, d["pose"])], 1.0, d.get("grounded", True))
        keys = sorted((float(k["t"]), k["pose"]) for k in d["keys"])
        return cls(keys, float(d["duration"]), d.get("grounded", True))

    def sample(self, t: float) -> Pose:
        """Pose at time t (wrapped into the loop), eased between neighbouring keys."""
        if len(self.keys) == 1:
            return dict(self.keys[0][1])
        t %= self.duration
        keys = self.keys + [(self.duration, self.keys[0][1])]  # wrap back to the first key
        for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                return blend(p0, p1, smoothstep((t - t0) / max(t1 - t0, 1e-6)))
        return dict(self.keys[-1][1])


def load_clips(path: str) -> dict[str, Clip]:
    """Load every clip from the animation JSON."""
    with open(path) as f:
        data = json.load(f)
    return {name: Clip.from_dict(d) for name, d in data["clips"].items()}


@dataclass
class PuppetAnimator:
    """Plays clips on a rig and produces screen quads each frame."""

    rig: Rig
    clips: dict[str, Clip]
    clip_name: str = "idle"
    time: float = 0.0
    pose: Pose = field(default_factory=dict)
    _from: Pose = field(default_factory=dict)
    _blend: float = 1.0
    _dark: dict[str, pygame.Surface] = field(default_factory=dict)

    @classmethod
    def load(cls, sprite_dir: str, anim_path: str) -> PuppetAnimator | None:
        """Load the rig in `sprite_dir`/RIG_DIR and the clips, or None if there is no rig."""
        rig = Rig.load(os.path.join(sprite_dir, C.RIG_DIR))
        if rig is None or not os.path.isfile(anim_path):
            return None
        anim = cls(rig, load_clips(anim_path))
        anim._dark = darkened({n: p.image for n, p in rig.parts.items()}, rig.far_tint)
        anim.pose = anim.current_target()
        return anim

    def current_target(self) -> Pose:
        """The active clip's pose right now, grounded if the clip is an on-ground one."""
        clip = self.clips[self.clip_name]
        pose = clip.sample(self.time)
        if clip.grounded:
            pose["bob"] = pose.get("bob", 0.0) + self.rig.ground_offset(pose)
        return pose

    def update(self, dt: float, state_name: str, lateral_speed: float = 0.0) -> None:
        """Advance the clip for this animation state; cross-fade when the state changes."""
        name = STATE_CLIPS.get(state_name, "idle")
        if name != self.clip_name and name in self.clips:
            self._from, self._blend = dict(self.pose), 0.0
            self.clip_name, self.time = name, 0.0
        rate = 1.0
        if self.clip_name == "walk":
            rate = max(WALK_MIN_RATE, min(abs(lateral_speed) / active_feel().move_speed, 1.0))
        self.time += dt * rate
        self._blend = min(1.0, self._blend + dt / C.PUPPET_BLEND_TIME)
        self.pose = blend(self._from, self.current_target(), smoothstep(self._blend))

    def layout(self, placement: ScreenPlacement) -> list[PartQuad]:
        """Current pose as screen quads (for the GPU path)."""
        return self.rig.layout(self.pose, placement)

    def draw(self, surface: pygame.Surface, placement: ScreenPlacement) -> None:
        """Software path: draw the puppet."""
        draw_software(surface, self.rig, self.layout(placement), self._dark)

    def atlas_frames(self) -> dict[str, pygame.Surface]:
        """Part images to pack into the GPU atlas, named rig_<part>."""
        return {f"rig_{n}": p.image for n, p in self.rig.parts.items()}
