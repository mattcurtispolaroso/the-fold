"""Cut a single side-view character image into a puppet rig (art pipeline tool, not shipped).

Reads  assets/source/<character>/rig/rig_def.json  (part polygons, pivots, occluders,
fill regions — all in base-image pixels) and the base image it names, then writes
assets/sprites/players/<character>/rig/<part>.png  plus  rig.json  for the runtime
(src/rendering/puppet.py).

Steps per part: magenta key (soft edge + despill, tolerant of JPEG) → cut the polygon
→ remove occluding parts → repaint the hidden area by diffusion → crop → scale to
RIG_TEXTURE_SUPERSAMPLE × game size.

Usage:  python tools/rig_import.py [character]      (default: player_1)
"""
from __future__ import annotations

import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import constants as C  # noqa: E402

KEY_OPAQUE_BELOW: float = 60.0      # magenta-ness (min(r,b) - g) fully opaque below this
KEY_CLEAR_ABOVE: float = 140.0      # ...and fully transparent above this
SMOOTH_PASSES: int = 6              # blur passes over repainted pixels to hide streaks


def key_magenta(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (despilled rgb float, alpha 0..1) for an [x, y, 3] magenta-backed image."""
    rgb = rgb.astype(np.float32)
    magenta = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    alpha = np.clip((KEY_CLEAR_ABOVE - magenta) / (KEY_CLEAR_ABOVE - KEY_OPAQUE_BELOW), 0.0, 1.0)
    spill = np.clip(magenta, 0.0, None)[..., None]      # remove the pink cast from edge pixels
    rgb[..., 0:1] -= spill
    rgb[..., 2:3] -= spill
    return np.clip(rgb, 0.0, 255.0), alpha


def polygon_mask(size: tuple[int, int], polygon: list) -> np.ndarray:
    """Boolean [x, y] mask of a filled polygon."""
    surf = pygame.Surface(size)
    surf.fill((0, 0, 0))
    pygame.draw.polygon(surf, (255, 255, 255), [tuple(p) for p in polygon])
    return pygame.surfarray.array3d(surf)[..., 0] > 127


def diffusion_fill(rgb: np.ndarray, known: np.ndarray, unknown: np.ndarray) -> np.ndarray:
    """Repaint `unknown` pixels from `known` ones, peeling inward one pixel per pass."""
    rgb, known = rgb.copy(), known.copy()
    todo = unknown & ~known
    while todo.any():
        acc = np.zeros_like(rgb)
        cnt = np.zeros(known.shape, np.float32)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(np.roll(known, dx, 0), dy, 1)
            acc += np.roll(np.roll(rgb, dx, 0), dy, 1) * k[..., None]
            cnt += k
        front = todo & (cnt > 0)
        if not front.any():
            break  # region not connected to any known pixel
        rgb[front] = acc[front] / cnt[front][:, None]
        known |= front
        todo &= ~front
    return _smooth(rgb, unknown)


def _smooth(rgb: np.ndarray, region: np.ndarray) -> np.ndarray:
    """Box-blur only inside `region` a few times (keeps the original pixels untouched)."""
    for _ in range(SMOOTH_PASSES):
        blurred = sum(np.roll(np.roll(rgb, dx, 0), dy, 1)
                      for dx in (-1, 0, 1) for dy in (-1, 0, 1)) / 9.0
        rgb[region] = blurred[region]
    return rgb


def cut_part(name: str, spec: dict, parts: dict, rgb: np.ndarray, alpha: np.ndarray) -> tuple:
    """Return (rgb, alpha) for one part at base resolution, occluders removed and filled."""
    size = alpha.shape
    region = polygon_mask(size, spec["polygon"])
    part_alpha = np.where(region, alpha, 0.0)
    part_rgb = rgb.copy()
    if spec.get("occluders"):
        hidden = np.zeros(size, bool)
        for occ in spec["occluders"]:
            hidden |= polygon_mask(size, parts[occ]["polygon"])
        hidden &= region
        fill = polygon_mask(size, spec["fill"]) & hidden if "fill" in spec else np.zeros(size, bool)
        part_alpha = np.where(hidden & ~fill, 0.0, part_alpha)
        known = (part_alpha > 0.5) & ~hidden
        part_rgb = diffusion_fill(part_rgb, known, fill)
        part_alpha = np.where(fill, 1.0, part_alpha)
    return part_rgb, part_alpha


def to_surface(rgb: np.ndarray, alpha: np.ndarray) -> pygame.Surface:
    """Pack float rgb/alpha [x, y] arrays into an SRCALPHA surface (clear pixels get the mean colour)."""
    solid = alpha > 0.5
    mean = rgb[solid].mean(axis=0) if solid.any() else np.zeros(3)
    rgb = np.where((alpha > 0.0)[..., None], rgb, mean)  # avoids dark/pink halos when scaling
    surf = pygame.Surface(alpha.shape, pygame.SRCALPHA)
    pygame.surfarray.pixels3d(surf)[:] = rgb.astype(np.uint8)
    pygame.surfarray.pixels_alpha(surf)[:] = (alpha * 255).astype(np.uint8)
    return surf


def crop_and_scale(surf: pygame.Surface, scale: float) -> tuple[pygame.Surface, tuple[int, int], tuple[int, int]]:
    """Crop to visible pixels; return (scaled surface, base offset, base size)."""
    box = surf.get_bounding_rect(min_alpha=8)
    cropped = surf.subsurface(box).copy()
    w, h = max(1, round(box.w * scale)), max(1, round(box.h * scale))
    return pygame.transform.smoothscale(cropped, (w, h)), (box.x, box.y), (box.w, box.h)


def build(character: str = "player_1") -> str:
    """Cut every part, write the PNGs and rig.json; return the output directory."""
    src_dir = os.path.join(ROOT, "assets", "source", character, "rig")
    out_dir = os.path.join(ROOT, "assets", "sprites", "players", character, "rig")
    with open(os.path.join(src_dir, "rig_def.json")) as f:
        rig_def = json.load(f)
    image = pygame.image.load(os.path.join(src_dir, rig_def["source"]))
    rgb, alpha = key_magenta(pygame.surfarray.array3d(image))
    figure_h = rig_def["figure_bottom"] - rig_def["figure_top"]
    tex_scale = C.PLAYER_SPRITE_HEIGHT / figure_h * C.RIG_TEXTURE_SUPERSAMPLE
    os.makedirs(out_dir, exist_ok=True)
    out = {k: rig_def[k] for k in ("figure_top", "figure_bottom", "limbs", "draw_order", "far_tint")}
    out.update(texture_scale=tex_scale, parts={})
    for name, spec in rig_def["parts"].items():
        part_rgb, part_alpha = cut_part(name, spec, rig_def["parts"], rgb, alpha)
        surf, offset, size = crop_and_scale(to_surface(part_rgb, part_alpha), tex_scale)
        pygame.image.save(surf, os.path.join(out_dir, f"{name}.png"))
        out["parts"][name] = {"image": f"{name}.png", "offset": list(offset), "size": list(size),
                              "pivot": spec["pivot"], "parent": spec["parent"]}
    with open(os.path.join(out_dir, "rig.json"), "w") as f:
        json.dump(out, f, indent=2)
    return out_dir


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((1, 1))
    print("wrote rig to", build(sys.argv[1] if len(sys.argv) > 1 else "player_1"))
