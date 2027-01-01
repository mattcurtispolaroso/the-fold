"""The in-game menu: a build-forward pause screen (approach E, picked by Matt 2027-01-01).

Over the frozen frame: a Saul Bass-style title card across the top (Art Bible:
flat shapes, bold type, two or three colours), RESUME / QUIT on the left with a
Fold-cyan bar on the chosen one, and on the right the state of the run: a stats
line, then every ability, modifier and artifact as a plate of the same shape
(after Into the Breach). All six modifier bays always show, empty ones dashed, so
the layout never jumps and the cap is visible. No amber: nothing here is a threat.

Pure draw: values come in duck-typed or as plain arguments (no imports from systems).
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

import constants as C
from src.rendering import bonestell
from src.rendering.build_panel import NodeMapInfo, item_entries, wrap_runs

_TITLE = bonestell.STAR
_ITEM = bonestell.STEEL_HI
_CHOSEN = bonestell.STAR
_BAR = bonestell.FOLD_EDGE
_HINT = (120, 140, 170)
_HEADING = bonestell.STEEL_HI
_STAT_LABEL = bonestell.STEEL
_NAME = bonestell.STAR
_TEXT = (150, 165, 185)
_EMPTY = bonestell.STEEL
_RIVET = bonestell.FOLD_CORE
_PLATE_FILL = (*bonestell.VOID, 210)
_PLATE_EDGE = bonestell.RIM
_EMPTY_EDGE = (43, 59, 65)
_RULE_W = 4
_RULE_GAP = 20
_FOOTER_MARGIN = 56
_RIVET_R = 5
_RIVET_STEP = 18
_DASH = (10, 8)
_TEXT_LINES = 2
MENU_TITLE = "MISSION HOLD"
_ABILITIES = (("Time Dilation", "E", "Freezes moving platforms and enemies"),
              ("Rotate gravity", "R", "Turns the world 90 degrees"))


@dataclass
class MenuFonts:
    """The faces the pause screen uses."""

    title: pygame.font.Font
    item: pygame.font.Font
    small: pygame.font.Font
    name: pygame.font.Font
    text: pygame.font.Font


@dataclass
class Plate:
    """One item on the build panel; `empty` draws a dashed bay."""

    name: str
    text: str
    tag: str = ""              # right-hand label, e.g. an ability's key and cost
    rank: int = 0              # rivets for a modifier's rank
    empty: bool = False


def build_sections(run_state: object, registry: object, info: NodeMapInfo) -> list[tuple[str, list[Plate]]]:
    """Abilities, modifiers (all bays) and artifacts as plates, in pick order."""
    costs = (info.dilation_cost, info.rotation_cost)
    abilities = [Plate(name, text, f"{key} · {cost:.0f} CHRONO") for (name, key, text), cost in zip(_ABILITIES, costs)]
    mods, arts = item_entries(run_state, registry)
    mod_plates = [Plate(m.name, m.description, rank=m.rank or 0) for m in mods]
    mod_plates += [Plate("Empty bay", f"Modifier slot {i + 1} of {C.MODIFIER_CAP}", empty=True)
                   for i in range(len(mods), C.MODIFIER_CAP)]
    art_plates = [Plate(a.name, a.description) for a in arts] or [Plate("No artifacts yet", "Rare finds appear as rewards", empty=True)]
    return [("ABILITIES", abilities), (f"MODIFIERS  {len(mods)} / {C.MODIFIER_CAP}", mod_plates),
            (f"ARTIFACTS  {len(arts)}", art_plates)]


def menu_stats(run_state: object, integrity: int, chrono: float) -> list[tuple[str, str]]:
    """Depth, integrity, chrono and Fold stability as label / value pairs."""
    depth = min(run_state.current_node_idx + 1, C.RUN_MAP_DEPTH)
    return [("DEPTH", f"{depth} / {C.RUN_MAP_DEPTH}"), ("INTEGRITY", f"{integrity} / {C.ANCHOR_INTEGRITY_MAX}"),
            ("CHRONO", f"{chrono:.0f}"), ("FOLD STABILITY", f"{run_state.fold_stability:.0f}")]


def draw_menu_overlay(surf: pygame.Surface, fonts: MenuFonts, items: tuple[str, ...], selected: int,
                      sections: list[tuple[str, list[Plate]]], stats: list[tuple[str, str]]) -> int:
    """The whole pause screen over what's on `surf`. Returns the bottom of the build panel."""
    veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    veil.fill((*bonestell.VOID, C.MENU_VEIL_ALPHA))
    surf.blit(veil, (0, 0))
    _draw_title(surf, fonts.title, MENU_TITLE, (C.MENU_LEFT, C.MENU_TITLE_Y))
    _draw_items(surf, fonts.item, items, selected)
    bottom = _draw_build(surf, fonts, sections, stats, pygame.Rect(C.BUILD_PANEL_RECT))
    hint = fonts.small.render("W/S: choose    ENTER: select    ESC: resume", True, _HINT)
    surf.blit(hint, (C.MENU_LEFT, surf.get_height() - _FOOTER_MARGIN - hint.get_height()))
    return bottom


def _draw_title(surf: pygame.Surface, font: pygame.font.Font, text: str, topleft: tuple[int, int]) -> None:
    """Bold title with a flat star-white rule under it."""
    title = font.render(text, True, _TITLE)
    surf.blit(title, topleft)
    pygame.draw.rect(surf, _TITLE, (topleft[0], topleft[1] + title.get_height() + _RULE_GAP, title.get_width(), _RULE_W))


def _draw_items(surf: pygame.Surface, font: pygame.font.Font, items: tuple[str, ...], selected: int) -> None:
    """RESUME / QUIT, with the cyan bar beside the chosen one."""
    bar_w, bar_h = C.MENU_BAR_SIZE
    for i, label in enumerate(items):
        y = C.MENU_FIRST_ITEM_Y + i * C.MENU_ITEM_STEP
        text = font.render(label, True, _CHOSEN if i == selected else _ITEM)
        surf.blit(text, (C.MENU_LEFT, y))
        if i == selected:
            pygame.draw.rect(surf, _BAR, (C.MENU_LEFT - C.MENU_BAR_GAP - bar_w, y + (text.get_height() - bar_h) // 2,
                                          bar_w, bar_h))


def _draw_build(surf: pygame.Surface, fonts: MenuFonts, sections: list[tuple[str, list[Plate]]],
                stats: list[tuple[str, str]], rect: pygame.Rect) -> int:
    """Stats line, then each section's heading and plates in columns. Returns the bottom edge."""
    x = rect.x
    for label, value in stats:
        lab = fonts.text.render(label, True, _STAT_LABEL)
        val = fonts.name.render(value, True, _NAME)
        surf.blit(lab, (x, rect.y + (val.get_height() - lab.get_height()) // 2))
        surf.blit(val, (x + lab.get_width() + 12, rect.y))
        x += lab.get_width() + val.get_width() + 56
    y = rect.y + C.BUILD_STATS_HEIGHT
    plate_w = (rect.w - (C.BUILD_COLUMNS - 1) * C.PLATE_GAP) // C.BUILD_COLUMNS
    for heading, plates in sections:
        surf.blit(fonts.text.render(heading, True, _HEADING), (rect.x, y + 4))
        y += C.BUILD_HEADING_HEIGHT
        for i, plate in enumerate(plates):
            col, row = i % C.BUILD_COLUMNS, i // C.BUILD_COLUMNS
            box = pygame.Rect(rect.x + col * (plate_w + C.PLATE_GAP), y + row * (C.PLATE_HEIGHT + C.PLATE_GAP),
                              plate_w, C.PLATE_HEIGHT)
            _draw_plate(surf, fonts, plate, box)
        rows = -(-len(plates) // C.BUILD_COLUMNS)
        y += rows * (C.PLATE_HEIGHT + C.PLATE_GAP)
    return y - C.PLATE_GAP


def _draw_plate(surf: pygame.Surface, fonts: MenuFonts, plate: Plate, box: pygame.Rect) -> None:
    """One plate: name, tag or rank rivets on the right, the effect in up to two lines."""
    if plate.empty:
        _dashed_rect(surf, _EMPTY_EDGE, box)
    else:
        panel = pygame.Surface(box.size, pygame.SRCALPHA)
        panel.fill(_PLATE_FILL)
        surf.blit(panel, box.topleft)
        pygame.draw.rect(surf, _PLATE_EDGE, box, 2)
    pad = C.PLATE_PAD
    name = fonts.name.render(plate.name, True, _EMPTY if plate.empty else _NAME)
    surf.blit(name, (box.x + pad, box.y + pad - 2))
    if plate.tag:
        tag = fonts.text.render(plate.tag, True, _HEADING)
        surf.blit(tag, (box.right - pad - tag.get_width(), box.y + pad + 2))
    for r in range(plate.rank):
        pygame.draw.circle(surf, _RIVET, (box.right - pad - _RIVET_R - r * _RIVET_STEP, box.y + pad + 10), _RIVET_R)
    y = box.y + pad + name.get_height()
    colour = _EMPTY if plate.empty else _TEXT
    for line in wrap_runs(fonts.text, [(plate.text, colour)], box.w - 2 * pad, _TEXT_LINES):
        surf.blit(fonts.text.render(" ".join(w for w, _ in line), True, colour), (box.x + pad, y))
        y += fonts.text.get_linesize()


def _dashed_rect(surf: pygame.Surface, colour: tuple[int, int, int], box: pygame.Rect) -> None:
    """An empty bay's dashed outline."""
    on, off = _DASH
    for x0 in range(box.left, box.right, on + off):
        x1 = min(x0 + on, box.right)
        pygame.draw.line(surf, colour, (x0, box.top), (x1, box.top), 2)
        pygame.draw.line(surf, colour, (x0, box.bottom - 1), (x1, box.bottom - 1), 2)
    for y0 in range(box.top, box.bottom, on + off):
        y1 = min(y0 + on, box.bottom)
        pygame.draw.line(surf, colour, (box.left, y0), (box.left, y1), 2)
        pygame.draw.line(surf, colour, (box.right - 1, y0), (box.right - 1, y1), 2)
