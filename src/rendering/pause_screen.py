"""The in-game menu and the build screen (2027-01-01).

Art Bible: menus are Saul Bass-style title cards (flat shapes, bold type, two or
three colours, hard cuts), so the menu is a void veil over the frozen frame, a
big title, a star-white rule and a Fold-cyan bar beside the chosen item. Power-ups
are hardware on a blueprint sheet, so the build screen is a rim-blue grid on deep
teal with the build list (build_panel.py). No amber: nothing here is a threat.

Pure draw: values come in as plain arguments (no imports from systems).
"""
from __future__ import annotations

import pygame

import constants as C
from src.rendering import bonestell
from src.rendering.build_panel import NodeMapInfo, draw_build_panel

_TITLE = bonestell.STAR
_ITEM = bonestell.STEEL_HI
_CHOSEN = bonestell.STAR
_BAR = bonestell.FOLD_EDGE
_HINT = (120, 140, 170)
_RULE_W = 4
_RULE_GAP = 24
_FOOTER_MARGIN = 80
_SHEET_BORDER = 2
_SHEET_PAD = 40
_TITLE_CLEARANCE = 28   # space between the build title's rule and the sheet frame
MENU_TITLE = "MISSION HOLD"
BUILD_TITLE = "BUILD"


def draw_menu_overlay(surf: pygame.Surface, title_font: pygame.font.Font, font: pygame.font.Font,
                      small: pygame.font.Font, items: tuple[str, ...], selected: int) -> None:
    """The menu over whatever is already on `surf`: veil, title card, items, key hint."""
    veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    veil.fill((*bonestell.VOID, C.MENU_VEIL_ALPHA))
    surf.blit(veil, (0, 0))
    bottom = _draw_title(surf, title_font, MENU_TITLE, (C.MENU_LEFT, C.MENU_TITLE_Y))
    y = max(C.MENU_FIRST_ITEM_Y, bottom + _RULE_GAP * 3)
    bar_w, bar_h = C.MENU_BAR_SIZE
    for i, label in enumerate(items):
        text = font.render(label, True, _CHOSEN if i == selected else _ITEM)
        surf.blit(text, (C.MENU_LEFT, y))
        if i == selected:
            bar = pygame.Rect(C.MENU_LEFT - C.MENU_BAR_GAP - bar_w, y + (text.get_height() - bar_h) // 2, bar_w, bar_h)
            pygame.draw.rect(surf, _BAR, bar)
        y += C.MENU_ITEM_STEP
    _draw_footer(surf, small, "W/S: choose    ENTER: select    ESC: resume")


def draw_build_screen(surf: pygame.Surface, title_font: pygame.font.Font, font: pygame.font.Font,
                      small: pygame.font.Font, run_state: object, registry: object,
                      info: NodeMapInfo) -> int:
    """The build on a blueprint sheet. Returns the y below the last line of the list."""
    surf.fill(C.BLUEPRINT_BG)
    _draw_grid(surf)
    sheet = pygame.Rect(C.BUILD_SHEET_RECT)
    frame = sheet.inflate(2 * _SHEET_PAD, 2 * _SHEET_PAD)
    pygame.draw.rect(surf, bonestell.RIM, frame, _SHEET_BORDER)
    title_top = frame.top - _TITLE_CLEARANCE - _RULE_W - _RULE_GAP - title_font.get_height()
    _draw_title(surf, title_font, BUILD_TITLE, (frame.x, title_top))
    bottom = draw_build_panel(surf, font, small, run_state, registry, info, sheet)
    _draw_footer(surf, small, "ESC or ENTER: back")
    return bottom


def _draw_title(surf: pygame.Surface, title_font: pygame.font.Font, text: str,
                topleft: tuple[int, int]) -> int:
    """Bold title with a flat star-white rule under it; returns the rule's bottom edge."""
    title = title_font.render(text, True, _TITLE)
    surf.blit(title, topleft)
    rule_y = topleft[1] + title.get_height() + _RULE_GAP
    pygame.draw.rect(surf, _TITLE, (topleft[0], rule_y, title.get_width(), _RULE_W))
    return rule_y + _RULE_W


def _draw_grid(surf: pygame.Surface) -> None:
    """Faint blueprint grid across the whole sheet."""
    w, h = surf.get_size()
    grid = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(0, w, C.BLUEPRINT_GRID):
        pygame.draw.line(grid, C.BLUEPRINT_LINE, (x, 0), (x, h))
    for y in range(0, h, C.BLUEPRINT_GRID):
        pygame.draw.line(grid, C.BLUEPRINT_LINE, (0, y), (w, y))
    surf.blit(grid, (0, 0))


def _draw_footer(surf: pygame.Surface, small: pygame.font.Font, text: str) -> None:
    """Key hint along the bottom, under the menu column."""
    hint = small.render(text, True, _HINT)
    surf.blit(hint, (C.MENU_LEFT, surf.get_height() - _FOOTER_MARGIN - hint.get_height()))
