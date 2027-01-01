"""The in-game menu: a build-forward pause screen (approach E, picked by Matt 2027-01-01).

Built to match the approved mockup (docs/art/menu-directions/, E) at the game's
1920×1080 frame: the frozen frame drained to grey and dimmed; RESUME / QUIT in a
geometric face with a Fold-cyan bar on the chosen one; on the right "YOUR RUN"
and every ability, modifier and artifact as an outlined plate: name, one short
typewriter line (the item's summary, or the ability's key and cost), rank as cyan
rivets. Nothing else: no title, headings or stats (the mockup has none).

Pure draw: values come in duck-typed or as plain arguments (no imports from systems).
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import pygame

import constants as C
from src.rendering import bonestell
from src.rendering.build_panel import NodeMapInfo, item_entries

_CHOSEN = bonestell.STAR
_ITEM = bonestell.STEEL_HI
_DISABLED = (58, 66, 72)      # greyed out, not selectable (between Art Bible exo and steel)
_BAR = bonestell.FOLD_EDGE
_LABEL = bonestell.STEEL_HI
_NAME = bonestell.STAR
_LINE = bonestell.STEEL_HI
_RIVET = bonestell.FOLD_CORE
_EDGE = bonestell.RIM
_HINT = bonestell.STEEL
_BOTTOM_MARGIN = 40             # plates stop this far above the frame's bottom edge
_ABILITIES = (("Time Dilation", "E"), ("Rotate gravity", "R"))


@dataclass
class MenuFonts:
    """The faces the pause screen uses (mockup: Jost for names, Courier Prime for detail)."""

    item_bold: pygame.font.Font
    item: pygame.font.Font
    label: pygame.font.Font
    name: pygame.font.Font
    line: pygame.font.Font
    hint: pygame.font.Font


@dataclass
class Plate:
    """One item: its name, one short line, and its rank as rivets (0 for none)."""

    name: str
    line: str
    rank: int = 0


def load_menu_fonts(base_dir: str) -> MenuFonts:
    """Load the pause screen's fonts from assets/fonts (falls back to the default face if missing)."""
    def face(path: str, size: int) -> pygame.font.Font:
        full = os.path.join(base_dir, path)
        return pygame.font.Font(full if os.path.isfile(full) else None, size)
    return MenuFonts(item_bold=face(C.MENU_FONT_BOLD, C.MENU_ITEM_SIZE), item=face(C.MENU_FONT_MEDIUM, C.MENU_ITEM_SIZE),
                     label=face(C.MENU_FONT_MONO_BOLD, C.MENU_LABEL_SIZE), name=face(C.MENU_FONT_BOLD, C.PLATE_NAME_SIZE),
                     line=face(C.MENU_FONT_MONO, C.PLATE_LINE_SIZE), hint=face(C.MENU_FONT_MONO, C.MENU_HINT_SIZE))


def build_plates(run_state: object, registry: object, info: NodeMapInfo) -> tuple[str, list[Plate]]:
    """The "YOUR RUN" label and the plates: abilities, then modifiers and artifacts in pick order."""
    costs = (info.dilation_cost, info.rotation_cost)
    plates = [Plate(name, f"{key} · {cost:.0f} chrono") for (name, key), cost in zip(_ABILITIES, costs)]
    mods, arts = item_entries(run_state, registry)
    plates += [Plate(m.name, _typed(m.summary or m.description), m.rank or 0) for m in mods]
    plates += [Plate(a.name, _typed(a.summary or a.description)) for a in arts]
    return f"YOUR RUN · {len(mods)} OF {C.MODIFIER_CAP} MODIFIERS", plates


def _typed(text: str) -> str:
    """An item's line as the mockup types it: lower case, no closing full stop."""
    return text.lower().rstrip(".")


def draw_menu_overlay(surf: pygame.Surface, fonts: MenuFonts, items: tuple[str, ...], selected: int,
                      label: str, plates: list[Plate], disabled: frozenset[str] = frozenset()) -> int:
    """The pause screen over the (already drained) frame on `surf`. Returns the last plate's bottom edge."""
    veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    veil.fill((*bonestell.VOID, C.MENU_VEIL_ALPHA))
    surf.blit(veil, (0, 0))
    _draw_items(surf, fonts, items, selected, disabled)
    _blit_baseline(surf, fonts.label, label, _LABEL, C.BUILD_LEFT, C.BUILD_LABEL_BASELINE)
    _blit_baseline(surf, fonts.hint, "W/S choose    ENTER select    ESC resume", _HINT,
                   C.MENU_LEFT, C.MENU_HINT_BASELINE)
    return _draw_plates(surf, fonts, plates)


def _blit_baseline(surf: pygame.Surface, font: pygame.font.Font, text: str, colour: tuple[int, int, int],
                   x: int, baseline: int) -> None:
    """Draw text with its baseline at `baseline`, as the mockup places it."""
    surf.blit(font.render(text, True, colour), (x, baseline - font.get_ascent()))


def _draw_items(surf: pygame.Surface, fonts: MenuFonts, items: tuple[str, ...], selected: int,
                disabled: frozenset[str]) -> None:
    """RESUME / BUILD / QUIT: the chosen one bold and bright with the cyan bar; greyed-out ones dim."""
    bar_x, bar_dy, bar_w, bar_h = C.MENU_BAR
    for i, label in enumerate(items):
        baseline = C.MENU_FIRST_BASELINE + i * C.MENU_ITEM_STEP
        chosen = i == selected
        colour = _CHOSEN if chosen else _DISABLED if label in disabled else _ITEM
        _blit_baseline(surf, fonts.item_bold if chosen else fonts.item, label, colour, C.MENU_LEFT, baseline)
        if chosen:
            pygame.draw.rect(surf, _BAR, (bar_x, baseline + bar_dy, bar_w, bar_h))


def _draw_plates(surf: pygame.Surface, fonts: MenuFonts, plates: list[Plate]) -> int:
    """Plates in two columns at the mockup's size; rows close up only if a full build needs it."""
    (w, h), (gap_x, gap_y) = C.PLATE_SIZE, C.PLATE_GAP
    rows = -(-len(plates) // 2)
    room = surf.get_height() - _BOTTOM_MARGIN - C.PLATE_TOP - rows * h
    if rows > 1:
        gap_y = max(0, min(gap_y, room // (rows - 1)))
    bottom = C.PLATE_TOP
    for i, plate in enumerate(plates):
        box = pygame.Rect(C.BUILD_LEFT + (i % 2) * (w + gap_x), C.PLATE_TOP + (i // 2) * (h + gap_y), w, h)
        _draw_plate(surf, fonts, plate, box)
        bottom = box.bottom
    return bottom


def _draw_plate(surf: pygame.Surface, fonts: MenuFonts, plate: Plate, box: pygame.Rect) -> None:
    """Outline, name, one line (cut with … if it's too long) and rank rivets."""
    pygame.draw.rect(surf, _EDGE, box, C.PLATE_BORDER)
    name_x, name_base = C.PLATE_NAME_AT
    line_x, line_base = C.PLATE_LINE_AT
    _blit_baseline(surf, fonts.name, plate.name, _NAME, box.x + name_x, box.y + name_base)
    _blit_baseline(surf, fonts.line, _fit(fonts.line, plate.line, box.w - 2 * line_x), _LINE,
                   box.x + line_x, box.y + line_base)
    from_right, cy, r, step = C.PLATE_RIVET
    for k in range(plate.rank):
        pygame.draw.circle(surf, _RIVET, (box.right - from_right - k * step, box.y + cy), r)


def _fit(font: pygame.font.Font, text: str, width: int) -> str:
    """The text, shortened with an ellipsis if it's wider than `width`."""
    if font.size(text)[0] <= width:
        return text
    while text and font.size(text + "…")[0] > width:
        text = text[:-1]
    return text.rstrip() + "…"
