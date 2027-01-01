"""The player's build: abilities, modifiers and artifacts (playtest build, Task 2).

Moved off the node map on 2026-12-31 (Matt: the chart gets the whole window). It
will be its own screen, reached from an in-game menu that isn't built yet (see
ROADMAP.md); PANEL_RECT is the column it was laid out for.


Abilities with their current chrono costs, then modifiers (n/cap) and artifacts,
each as its name and rank (bright) running into its description (dim), wrapped
to at most ITEM_MAX_LINES lines. Names and descriptions share the small font so
a full build (6 modifiers + 3 artifacts) fits PANEL_RECT.

Pure draw: values come in through NodeMapInfo and duck-typed run state / registry.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

import constants as C

PANEL_RECT = pygame.Rect(1200, 130, 680, 890)   # the column the panel is laid out for (1920×1080 frame)
ITEM_MAX_LINES = 2
_HEADING_GAP = 11
_SECTION_GAP = 18
_ITEM_GAP = 7
_HEADING = (200, 220, 255)
_NAME = (216, 228, 230)
_DESC = (120, 136, 156)
_EMPTY = (70, 82, 98)
_ELLIPSIS = "…"

Run = list[tuple[str, tuple[int, int, int]]]   # words with colours, one wrapped line


@dataclass
class NodeMapInfo:
    """Values the node map shows that live outside run state (computed by the caller)."""

    integrity: int
    chrono: float              # what the next room starts with (chrono refills every room)
    dilation_cost: float       # Time Dilation's cost at the next room's singularity pressure
    rotation_cost: float
    rest_heal: int             # what a rest point would heal right now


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


def item_entries(run_state: object, registry: object) -> tuple[list, list]:
    """(modifiers, artifacts) as (name with rank, description) pairs, in pick order."""
    mods, arts = [], []
    for entry in getattr(run_state, "owned_items", []):
        defn = registry.get_item(entry["id"]) if registry is not None else None
        if defn is None:
            continue
        name = f"{defn.name} R{entry.get('rank', 1)}" if defn.tier == "modifier" else defn.name
        (mods if defn.tier == "modifier" else arts).append((name, defn.description))
    return mods, arts


def draw_build_panel(screen: pygame.Surface, font: pygame.font.Font, small: pygame.font.Font,
                     run_state: object, registry: object, info: NodeMapInfo,
                     rect: pygame.Rect) -> int:
    """Draw the build column inside `rect`. Returns the y below the last line drawn."""
    mods, arts = item_entries(run_state, registry)
    abilities = [(f"Time Dilation (E): {info.dilation_cost:.0f} chrono",
                  "Freezes moving platforms and enemies"),
                 (f"Rotate gravity (R): {info.rotation_cost:.0f} chrono",
                  "Turns the world 90 degrees")]
    y = rect.y
    for title, entries in (("ABILITIES", abilities),
                           (f"MODIFIERS {len(mods)}/{C.MODIFIER_CAP}", mods),
                           (f"ARTIFACTS {len(arts)}", arts)):
        y = _draw_section(screen, font, small, title, entries, rect, y)
    return y


def _draw_section(screen: pygame.Surface, font: pygame.font.Font, small: pygame.font.Font,
                  title: str, entries: list, rect: pygame.Rect, y: int) -> int:
    """A heading and its entries; 'none yet' when empty. Returns the next y."""
    heading = font.render(title, True, _HEADING)
    screen.blit(heading, (rect.x, y))
    y += heading.get_height() + _HEADING_GAP
    if not entries:
        screen.blit(small.render("none yet", True, _EMPTY), (rect.x, y))
        return y + small.get_linesize() + _SECTION_GAP
    for name, desc in entries:
        segments = [(name, _NAME), ("—", _DESC), (desc, _DESC)]
        for line in wrap_runs(small, segments, rect.width, ITEM_MAX_LINES):
            _blit_run(screen, small, line, rect.x, y)
            y += small.get_linesize()
        y += _ITEM_GAP
    return y + _SECTION_GAP


def _blit_run(screen: pygame.Surface, font: pygame.font.Font, line: Run, x: int, y: int) -> None:
    """Draw one wrapped line word by word in each word's colour."""
    space = font.size(" ")[0]
    for word, color in line:
        surf = font.render(word, True, color)
        screen.blit(surf, (x, y))
        x += surf.get_width() + space
