"""Pose-guide images for AI sprite generation (art pipeline tool, not shipped).

Image generators follow a picture far better than a description of a pose.
This draws a row of simple side-view mannequins with exact joint angles,
which you attach to the image generator as a second reference:
"the character from image 1, in exactly the poses of image 2".

The NEAR leg/arm (closest to the viewer) is orange, the FAR leg/arm is blue
and drawn behind, so the generator can't confuse which leg is forward.

Usage:  python tools/pose_guides.py            # writes assets/source/pose_guides/*.png
"""
from __future__ import annotations

import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

FRAME_W, FRAME_H = 300, 450          # 2:3, same shape as the game's 256×384 frames
THIGH, SHIN, FOOT = 92, 92, 34       # segment lengths in px
UPPER_ARM, FOREARM = 62, 58
TORSO, HEAD_R = 120, 24
LINE_W = 14
BASELINE_Y = FRAME_H - 40
NEAR, FAR = (235, 120, 30), (60, 110, 200)
BODY, BG, GUIDE = (40, 40, 40), (255, 255, 255), (200, 200, 200)
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "assets", "source", "pose_guides")

# Angles in degrees from straight down; positive swings FORWARD (toward the right,
# the direction the character faces). Knee/elbow bend is how far the lower segment
# folds back (knee) or forward (elbow) relative to the upper one.
# The hip height is computed per frame so the lowest foot (the supporting one)
# rests exactly on the ground line. Frame meanings go in the prompt, not the
# image: generators tend to copy any text they see into their output.
# (near_thigh, near_knee, far_thigh, far_knee, near_arm, far_arm)
WALK = [
    (28,  2, -22, 12, -24,  24),   # 1 contact: near heel strikes forward
    (18, 22, -24, 38, -14,  14),   # 2 down: weight onto bent near leg, far foot lifting
    ( 2,  4,  14, 60,   0,   0),   # 3 passing: far leg swings past, body highest
    (-22, 12, 28,  2,  24, -24),   # 4 contact: far heel strikes forward
    (-24, 38, 18, 22,  14, -14),   # 5 down: weight onto bent far leg, near foot lifting
    (14, 60,   2,  4,   0,   0),   # 6 passing: near leg swings past
]


def _point(origin: tuple[float, float], length: float, angle_deg: float) -> tuple[float, float]:
    """End of a segment of `length` hanging from `origin` at `angle_deg` from vertical."""
    a = math.radians(angle_deg)
    return origin[0] + length * math.sin(a), origin[1] + length * math.cos(a)


def _leg(surf: pygame.Surface, hip: tuple[float, float], thigh: float, knee_bend: float,
         color: tuple[int, int, int]) -> None:
    """Thigh, shin (folded back by knee_bend) and a foot pointing forward."""
    knee = _point(hip, THIGH, thigh)
    ankle = _point(knee, SHIN, thigh - knee_bend)
    toe = (ankle[0] + FOOT, ankle[1])
    for a, b in ((hip, knee), (knee, ankle), (ankle, toe)):
        pygame.draw.line(surf, color, a, b, LINE_W)
    for joint in (knee, ankle):
        pygame.draw.circle(surf, color, joint, LINE_W // 2 + 2)


def _arm(surf: pygame.Surface, shoulder: tuple[float, float], swing: float,
         color: tuple[int, int, int]) -> None:
    """Upper arm swinging by `swing`, forearm slightly bent forward."""
    elbow = _point(shoulder, UPPER_ARM, swing)
    wrist = _point(elbow, FOREARM, swing + 18)
    pygame.draw.line(surf, color, shoulder, elbow, LINE_W - 2)
    pygame.draw.line(surf, color, elbow, wrist, LINE_W - 2)
    pygame.draw.circle(surf, color, wrist, LINE_W // 2 + 1)


def _leg_drop(thigh: float, knee_bend: float) -> float:
    """Vertical distance from hip to ankle for a leg pose."""
    return THIGH * math.cos(math.radians(thigh)) + SHIN * math.cos(math.radians(thigh - knee_bend))


def draw_walk_frame(pose: tuple, font: pygame.font.Font) -> pygame.Surface:
    """One mannequin frame: far limbs first (behind), then body, then near limbs."""
    nt, nk, ft, fk, na, fa = pose
    surf = pygame.Surface((FRAME_W, FRAME_H))
    surf.fill(BG)
    pygame.draw.line(surf, GUIDE, (0, BASELINE_Y), (FRAME_W, BASELINE_Y), 2)
    support = max(_leg_drop(nt, nk), _leg_drop(ft, fk))  # the longer leg is the planted one
    hip = (FRAME_W / 2 - 10, BASELINE_Y - LINE_W // 2 - support)
    shoulder = (hip[0] + 6, hip[1] - TORSO)
    _arm(surf, shoulder, fa, FAR)
    _leg(surf, hip, ft, fk, FAR)
    pygame.draw.line(surf, BODY, hip, shoulder, LINE_W + 6)
    pygame.draw.circle(surf, BODY, (shoulder[0] + 8, shoulder[1] - HEAD_R - 6), HEAD_R)
    pygame.draw.polygon(surf, BODY, [(shoulder[0] + 28, shoulder[1] - HEAD_R - 10),
                                     (shoulder[0] + 42, shoulder[1] - HEAD_R - 4),
                                     (shoulder[0] + 28, shoulder[1] - HEAD_R + 2)])  # nose: faces right
    _leg(surf, hip, nt, nk, NEAR)
    _arm(surf, shoulder, na, NEAR)
    return surf


def build_strip(poses: list[tuple], font: pygame.font.Font) -> pygame.Surface:
    """All frames side by side, separated by thin grey dividers."""
    strip = pygame.Surface((FRAME_W * len(poses), FRAME_H))
    for i, pose in enumerate(poses):
        strip.blit(draw_walk_frame(pose, font), (i * FRAME_W, 0))
        if i:
            pygame.draw.line(strip, GUIDE, (i * FRAME_W, 0), (i * FRAME_W, FRAME_H), 2)
    return strip


def main() -> int:
    """Write every pose guide into assets/source/pose_guides/."""
    pygame.init()
    pygame.display.set_mode((1, 1))
    font = pygame.font.SysFont(None, 22)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "walk_guide.png")
    pygame.image.save(build_strip(WALK, font), path)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
