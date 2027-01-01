"""The player's build as data, plus word wrapping: shared by the star chart and the pause screen.

The build used to be drawn as a text column on the star chart, then on its own
menu page. Since 2027-01-01 (menu approach E) it is drawn as plates on the pause
screen (pause_screen.py); this module keeps what both need: NodeMapInfo, the
owned items in pick order, and coloured word wrapping with an ellipsis.

Pure read: values come in through NodeMapInfo and duck-typed run state / registry.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

_ELLIPSIS = "…"

Run = list[tuple[str, tuple[int, int, int]]]   # words with colours, one wrapped line


@dataclass
class NodeMapInfo:
    """Values the screens show that live outside run state (computed by the caller)."""

    integrity: int
    chrono: float              # what the next room starts with (chrono refills every room)
    dilation_cost: float       # Time Dilation's cost at the next room's singularity pressure
    rotation_cost: float
    rest_heal: int             # what a rest point would heal right now


@dataclass
class BuildItem:
    """One owned item as the screens show it."""

    name: str
    description: str
    rank: int | None           # modifiers have a rank (1–3); artifacts don't
    summary: str = ""          # one short line (pause screen); empty means use the description


def wrap_runs(font: pygame.font.Font, segments: list[tuple[str, tuple[int, int, int]]],
              width: int, max_lines: int) -> list[Run]:
    """Word-wrap coloured text segments to `width`; the last kept line ends in … if cut."""
    words = [(w, color) for text, color in segments for w in text.split()]
    lines: list[Run] = [[]]
    for word, color in words:
        trial = " ".join(w for w, _ in lines[-1] + [(word, color)])
        if lines[-1] and font.size(trial)[0] > width:
            lines.append([])
        lines[-1].append((word, color))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        _end_with_ellipsis(font, lines[-1], width)
    return lines


def _end_with_ellipsis(font: pygame.font.Font, line: Run, width: int) -> None:
    """Drop words from the end of `line` until it fits with an ellipsis appended."""
    while line:
        word, color = line[-1]
        line[-1] = (word + _ELLIPSIS, color)
        if font.size(" ".join(w for w, _ in line))[0] <= width:
            return
        line.pop()


def item_entries(run_state: object, registry: object) -> tuple[list[BuildItem], list[BuildItem]]:
    """(modifiers, artifacts) owned this run, in pick order."""
    mods, arts = [], []
    for entry in getattr(run_state, "owned_items", []):
        defn = registry.get_item(entry["id"]) if registry is not None else None
        if defn is None:
            continue
        if defn.tier == "modifier":
            mods.append(BuildItem(defn.name, defn.description, entry.get("rank", 1), getattr(defn, "summary", "")))
        else:
            arts.append(BuildItem(defn.name, defn.description, None, getattr(defn, "summary", "")))
    return mods, arts
