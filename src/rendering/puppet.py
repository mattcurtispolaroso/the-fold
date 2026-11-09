"""Cut-out puppet rig: forward kinematics from one base image (player animation).

The rig is cut from a single side-view image by tools/rig_import.py. Geometry is
kept in that base image's pixel coordinates, where every part already sits in its
rest position — so a part's transform is just "rotate about my pivot, then apply
my parent's transform". The result is mapped to the screen (facing flip,
squash/stretch, gravity rotation, scale to game size) and returned as one quad
per part, so both renderers draw the same thing.

Angle convention (pose dict, degrees): positive = counter-clockwise on screen,
which swings a hanging limb FORWARD (toward the facing direction); the torso
leans forward with a negative angle. Far limbs reuse the near-limb art, drawn
behind the body and tinted darker.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass

import pygame

import constants as C

Affine = tuple[float, float, float, float, float, float]   # x' = a x + b y + c ; y' = d x + e y + f
Point = tuple[float, float]
IDENTITY: Affine = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
GRAVITY_ANGLE: dict[tuple[int, int], float] = {(0, 1): 0.0, (0, -1): 180.0, (-1, 0): -90.0, (1, 0): 90.0}
LIMB_JOINTS: dict[str, tuple[str, ...]] = {
    "near_arm": ("near_shoulder", "near_elbow"),
    "far_arm": ("far_shoulder", "far_elbow"),
    "near_leg": ("near_hip", "near_knee", "near_ankle"),
    "far_leg": ("far_hip", "far_knee", "far_ankle"),
}


def rotation_about(cx: float, cy: float, deg: float) -> Affine:
    """Counter-clockwise (on screen, y down) rotation by `deg` about (cx, cy)."""
    a = math.radians(deg)
    cos_a, sin_a = math.cos(a), math.sin(a)
    # x' = cx + (x-cx)cos + (y-cy)sin ; y' = cy - (x-cx)sin + (y-cy)cos
    return (cos_a, sin_a, cx - cx * cos_a - cy * sin_a,
            -sin_a, cos_a, cy + cx * sin_a - cy * cos_a)


def compose(outer: Affine, inner: Affine) -> Affine:
    """Affine that applies `inner` first, then `outer`."""
    a1, b1, c1, d1, e1, f1 = outer
    a2, b2, c2, d2, e2, f2 = inner
    return (a1 * a2 + b1 * d2, a1 * b2 + b1 * e2, a1 * c2 + b1 * f2 + c1,
            d1 * a2 + e1 * d2, d1 * b2 + e1 * e2, d1 * c2 + e1 * f2 + f1)


def apply(m: Affine, x: float, y: float) -> Point:
    """Transform one point."""
    return m[0] * x + m[1] * y + m[2], m[3] * x + m[4] * y + m[5]


@dataclass
class RigPart:
    """One cut-out piece: its art plus where it sits in base-image coordinates."""

    name: str
    image: pygame.Surface
    offset: Point          # top-left of the crop, base pixels
    size: Point            # crop size, base pixels
    pivot: Point           # joint centre, base pixels
    parent: str | None

    def corners(self) -> list[Point]:
        """Crop rectangle as [TL, TR, BR, BL] in base pixels."""
        x, y = self.offset
        w, h = self.size
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


@dataclass
class PartQuad:
    """A part placed on screen: its four corners, centre, total rotation and tint."""

    part: str
    corners: list[Point]   # screen [TL, TR, BR, BL] of the part's art
    center: Point
    angle: float           # total on-screen CCW rotation (degrees), for the software path
    mirrored: bool
    far: bool


@dataclass
class ScreenPlacement:
    """Where and how the whole figure is drawn this frame."""

    center: Point                       # screen position of the figure centre
    facing_right: bool = True
    gravity_dir: tuple[int, int] = (0, 1)
    squash: tuple[float, float] = (1.0, 1.0)   # (along gravity, across gravity), feet planted


class Rig:
    """Loaded puppet rig (rig.json + part PNGs written by tools/rig_import.py)."""

    def __init__(self, data: dict, images: dict[str, pygame.Surface]) -> None:
        """Build parts from rig.json data and their loaded images."""
        self.parts = {n: RigPart(n, images[n], tuple(p["offset"]), tuple(p["size"]),
                                 tuple(p["pivot"]), p["parent"]) for n, p in data["parts"].items()}
        self.limbs: dict[str, list[str]] = data["limbs"]
        self.draw_order: list[str] = data["draw_order"]
        self.far_tint: tuple[float, float, float] = tuple(data["far_tint"])
        self.texture_scale: float = data["texture_scale"]
        self.figure_top, self.figure_bottom = data["figure_top"], data["figure_bottom"]
        xs = [x for p in self.parts.values() for x, _ in p.corners()]
        self.rest_center: Point = ((min(xs) + max(xs)) / 2, (self.figure_top + self.figure_bottom) / 2)

    @classmethod
    def load(cls, rig_dir: str) -> Rig | None:
        """Load a rig, or None if the directory has no rig.json (sprites are used instead)."""
        path = os.path.join(rig_dir, "rig.json")
        if not os.path.isfile(path):
            return None
        with open(path) as f:
            data = json.load(f)
        images = {n: pygame.image.load(os.path.join(rig_dir, p["image"])) for n, p in data["parts"].items()}
        return cls(data, images)

    @property
    def figure_height(self) -> float:
        """Head-to-sole height in base pixels."""
        return self.figure_bottom - self.figure_top

    @property
    def display_scale(self) -> float:
        """Base pixels → game pixels, so the figure is PLAYER_SPRITE_HEIGHT tall."""
        return C.PLAYER_SPRITE_HEIGHT / self.figure_height

    def part_transforms(self, pose: dict[str, float]) -> list[tuple[str, RigPart, Affine, float]]:
        """(group, part, base-space transform, accumulated angle) in draw order."""
        root = compose((1.0, 0.0, 0.0, 0.0, 1.0, pose.get("bob", 0.0)),
                       rotation_about(*self.parts["torso"].pivot, pose.get("torso", 0.0)))
        root_angle = pose.get("torso", 0.0)
        out = []
        for group in self.draw_order:
            if group == "torso":
                out.append((group, self.parts["torso"], root, root_angle))
                continue
            m, angle = root, root_angle
            for part_name, joint in zip(self.limbs[group], LIMB_JOINTS[group]):
                part = self.parts[part_name]
                a = pose.get(joint, 0.0)
                m, angle = compose(m, rotation_about(*part.pivot, a)), angle + a
                out.append((group, part, m, angle))
        return out

    def ground_offset(self, pose: dict[str, float]) -> float:
        """Vertical shift (base px) that puts the lowest foot on the rest sole line."""
        lowest = max(apply(m, x, y)[1] for group, part, m, _ in self.part_transforms(pose)
                     if part.name == "foot" for x, y in part.corners())
        return self.figure_bottom - lowest

    def layout(self, pose: dict[str, float], placement: ScreenPlacement) -> list[PartQuad]:
        """Every part as a screen quad, back to front."""
        to_screen = _screen_mapper(self, placement)
        g = GRAVITY_ANGLE.get(tuple(placement.gravity_dir), 0.0)
        quads = []
        for group, part, m, angle in self.part_transforms(pose):
            corners = [to_screen(*apply(m, x, y)) for x, y in part.corners()]
            cx = part.offset[0] + part.size[0] / 2
            cy = part.offset[1] + part.size[1] / 2
            local = -angle if not placement.facing_right else angle
            quads.append(PartQuad(part.name, corners, to_screen(*apply(m, cx, cy)), local + g,
                                  not placement.facing_right, group.startswith("far")))
        return quads


def _screen_mapper(rig: Rig, placement: ScreenPlacement):
    """Function mapping a base-space point to the screen for this placement."""
    rcx, rcy = rig.rest_center
    half_h = rig.figure_height / 2
    along, across = placement.squash
    g = math.radians(GRAVITY_ANGLE.get(tuple(placement.gravity_dir), 0.0))
    cos_g, sin_g, s = math.cos(g), math.sin(g), rig.display_scale
    sx0, sy0 = placement.center

    def to_screen(x: float, y: float) -> Point:
        vx, vy = x - rcx, y - rcy
        if not placement.facing_right:
            vx = -vx
        vx, vy = vx * across, (vy - half_h) * along + half_h   # squash keeps the feet planted
        rx, ry = vx * cos_g + vy * sin_g, -vx * sin_g + vy * cos_g
        return sx0 + rx * s, sy0 + ry * s

    return to_screen


def draw_software(surface: pygame.Surface, rig: Rig, quads: list[PartQuad],
                  dark_images: dict[str, pygame.Surface]) -> None:
    """Software path: rotate/zoom each part and blit it centred on its quad centre."""
    zoom = rig.display_scale / rig.texture_scale
    for q in quads:
        img = dark_images[q.part] if q.far else rig.parts[q.part].image
        if q.mirrored:
            img = pygame.transform.flip(img, True, False)
        img = pygame.transform.rotozoom(img, q.angle, zoom)
        surface.blit(img, (q.center[0] - img.get_width() / 2, q.center[1] - img.get_height() / 2))


def darkened(images: dict[str, pygame.Surface], tint: tuple[float, float, float]) -> dict[str, pygame.Surface]:
    """Pre-tinted copies of each part for the far limbs (software path)."""
    mult = tuple(int(c * 255) for c in tint)
    out = {}
    for name, img in images.items():
        copy = img.copy()
        copy.fill((*mult, 255), special_flags=pygame.BLEND_RGBA_MULT)
        out[name] = copy
    return out
