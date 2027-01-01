"""Scale every world-space number in level JSON files by a whole factor (world ×2 refactor, 2026-12-31).

Usage: python tools/scale_levels.py 2 levels/*.json

Only fields known to be world-space lengths or speeds are scaled; any other
numeric field fails loudly, so a new level field can't be silently skipped.
Directions, multipliers, colours, intensities and scroll ratios are unitless.
"""
from __future__ import annotations

import json
import sys
from typing import Any

# Section -> fields measured in world units (positions, sizes, ranges, px per step).
WORLD_FIELDS: dict[str, set[str]] = {
    "goal": {"x", "y", "w", "h"},
    "static_platforms": {"x", "y", "w", "h"},
    "moving_platforms": {"x", "y", "w", "h", "min_val", "max_val", "speed"},
    "gravity_zones": {"x", "y", "w", "h"},
    "enemies": {"x", "y", "min_x", "max_x"},
    "lights": {"x", "y", "radius"},
}
TOP_LEVEL_WORLD = {"tile_size", "level_width", "level_height"}
UNITLESS = {"gravity_dir", "strength_mult", "color", "intensity", "type", "axis", "time_immune",
            "name", "gravity_start", "layer_scrolls", "spread", "angle"}


def _scale(value: Any, factor: int) -> Any:
    """Multiply, keeping ints as ints."""
    return value * factor if isinstance(value, int) else float(value) * factor


def _scale_entry(section: str, entry: dict[str, Any], factor: int) -> dict[str, Any]:
    """Scale one object inside a known section."""
    out = {}
    for key, value in entry.items():
        if key in WORLD_FIELDS[section]:
            out[key] = _scale(value, factor)
        elif key in UNITLESS or isinstance(value, (str, bool)):
            out[key] = value
        else:
            raise ValueError(f"{section}.{key}: unknown numeric field, add it to WORLD_FIELDS or UNITLESS")
    return out


def scale_level(data: dict[str, Any], factor: int) -> dict[str, Any]:
    """A copy of a level with every world-space number multiplied by `factor`."""
    out: dict[str, Any] = {}
    for key, value in data.items():
        if key in TOP_LEVEL_WORLD:
            out[key] = _scale(value, factor)
        elif key == "spawn":
            out[key] = [_scale(v, factor) for v in value]
        elif key == "goal":
            out[key] = _scale_entry("goal", value, factor)
        elif key in WORLD_FIELDS:
            out[key] = [_scale_entry(key, e, factor) for e in value]
        elif key in UNITLESS:
            out[key] = value
        else:
            raise ValueError(f"{key}: unknown level field, classify it before scaling")
    return out


def main() -> None:
    """Scale the files named on the command line in place."""
    factor = int(sys.argv[1])
    for path in sys.argv[2:]:
        with open(path) as f:
            data = json.load(f)
        with open(path, "w") as f:
            json.dump(scale_level(data, factor), f, indent=2)
            f.write("\n")
        print(f"scaled ×{factor}: {path}")


if __name__ == "__main__":
    main()
