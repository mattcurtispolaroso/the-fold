"""Full-screen menu/state screens: start, reward, hole, rest, death, win (node map: star_chart.py).

Split out of hud.py (which keeps the in-game HUD and overlays). Every function
is a pure draw: it reads state and renders, never mutates it. These run on the
software path; the GPU path uploads the same surface as a fullscreen quad.
Layout numbers are 1920×1080 frame pixels.
"""
from __future__ import annotations

import pygame

import constants as C

_TITLE_COLOR = (200, 220, 255)
_STAT_COLOR = (160, 160, 180)
_BEST_COLOR = (100, 112, 130)         # all-time line on death / win screens (~4:1 on black; Courier is thin)
_START_BEST_COLOR = (100, 112, 130)   # all-time line on the start screen
_PROMPT_COLOR = (120, 140, 170)       # "Press ENTER" (~6:1 on black)
_CONTROLS_COLOR = (110, 125, 145)     # start screen controls line (~4.8:1 on black)
_STAT_LINE_STEP = 72
_OFFER_GAP = 30          # space between reward offers


def _blit_centered(screen: pygame.Surface, surf: pygame.Surface, cx: int, y: int) -> None:
    """Blit `surf` horizontally centred on cx at height y."""
    screen.blit(surf, (cx - surf.get_width() // 2, y))


def _draw_text(screen: pygame.Surface, font: pygame.font.Font, text: str,
               color: tuple[int, int, int], cx: int, y: int) -> None:
    """Render one line of text centred on cx at height y."""
    _blit_centered(screen, font.render(text, True, color), cx, y)


def _draw_all_time_best(screen: pygame.Surface, font: pygame.font.Font, meta: object,
                        cx: int, y: int, color: tuple[int, int, int], prefix: str = "") -> None:
    """Meta stats line (runs / wins / best stability); hidden before the first run."""
    if meta is None or meta.total_runs <= 0:
        return
    _draw_text(screen, font,
               f"{prefix}Runs: {meta.total_runs}   Wins: {meta.runs_won}   "
               f"Best stability: {meta.best_stability:.0f}",
               color, cx, y)


def _draw_run_stats(screen: pygame.Surface, font: pygame.font.Font,
                    run_state: object, cx: int, y: int) -> None:  # font: the mono face (a typed file)
    """The three end-of-run stat lines (nodes, deaths, stability) from height y."""
    lines = [
        f"Nodes reached:   {run_state.current_node_idx} / {run_state.node_count}",
        f"Deaths:          {run_state.deaths}",
        f"Fold stability:  {run_state.fold_stability:.0f}",
    ]
    for j, line in enumerate(lines):
        _draw_text(screen, font, line, _STAT_COLOR, cx, y + j * _STAT_LINE_STEP)


def draw_start_screen(
    screen: pygame.Surface,
    font: pygame.font.Font,
    screen_width: int,
    screen_height: int,
    meta: object = None,
    mono: pygame.font.Font | None = None,
    title: pygame.font.Font | None = None,
) -> None:
    """Draw the pre-run start screen with optional all-time meta stats (controls and stats in `mono`)."""
    m = mono or font
    screen.fill((0, 0, 0))
    cx = screen_width // 2
    cy = screen_height // 2
    _draw_text(screen, title or font, "THE FOLD", _TITLE_COLOR, cx, cy - 108 - (title or font).get_height() // 2)
    _draw_text(screen, font, "Press ENTER to begin", (120, 140, 180), cx, cy)
    _draw_text(screen, m,
               "Move: A/D   Jump: Space   Rotate gravity: R   Time Dilation: E   Menu: Esc",
               _CONTROLS_COLOR, cx, cy + 83)
    _draw_all_time_best(screen, m, meta, cx, cy + 144, _START_BEST_COLOR)


def draw_reward_screen(
    screen: pygame.Surface,
    font: pygame.font.Font,
    offers: list,
    fold_stability: float,
    screen_width: int,
    screen_height: int,
    at_modifier_cap: bool = False,
    mono: pygame.font.Font | None = None,
    title: pygame.font.Font | None = None,
) -> None:
    """Draw the pick-1-of-N reward screen after a combat room or white hole (descriptions in `mono`)."""
    m = mono or font
    screen.fill((0, 0, 0))
    cx = screen_width // 2
    _draw_text(screen, title or font, "CHOOSE YOUR REWARD", _TITLE_COLOR, cx, 80)
    if at_modifier_cap:
        _draw_text(screen, font, "MODIFIER CAP REACHED — OLDEST WILL BE DROPPED",
                   (220, 160, 60), cx, 180)
    y = 279
    for i, offer in enumerate(offers):
        header, name_color, desc, desc_color = _offer_lines(offer, i + 1, fold_stability)
        _draw_text(screen, font, header, name_color, cx, y)
        y += font.get_linesize()
        _draw_text(screen, m, desc, desc_color, cx, y)
        y += m.get_linesize() + _OFFER_GAP
    _draw_text(screen, m, "  S. Skip — take nothing", _PROMPT_COLOR, cx, y + 18)


def _offer_lines(offer: object, key: int, fold_stability: float) -> tuple[str, tuple, str, tuple]:
    """(header, header colour, description, description colour) for one offer."""
    defn = offer.item_def
    cost_str = ""
    if offer.is_paradox:
        takeable = offer.takeable(fold_stability)
        name_color = (200, 80, 80) if takeable else (80, 60, 60)
        cost_str = f"  [PARADOX: -{offer.paradox_cost:.0f} STABILITY]"
        if not takeable:
            cost_str += " INSUFFICIENT"
        rank_str = ""
    else:
        name_color = (180, 200, 255)
        if offer.is_rank_up:
            rank_str = f"  R{offer.current_rank} › R{offer.target_rank}"
        else:
            tier_label = "MOD" if defn.tier == "modifier" else "ART"
            rank_str = f"  [{tier_label}] {defn.domain.upper()}"
    desc_color = (140, 80, 80) if offer.is_paradox else (100, 120, 140)
    header = f"  {key}. {defn.name}{rank_str}"
    return header, name_color, f"     {defn.description}{cost_str}", desc_color


def draw_hole_screen(
    screen: pygame.Surface,
    font: pygame.font.Font,
    hole_timer: float,
    is_white: bool,
    screen_width: int,
    screen_height: int,
) -> None:
    """Draw the hole encounter reveal screen — phase 1 is neutral, phase 2 shows outcome."""
    screen.fill((0, 0, 0))
    cx, cy = screen_width // 2, screen_height // 2
    if hole_timer > C.HOLE_ENCOUNTER_PHASE2_DURATION:
        _draw_text(screen, font, "ENTERING THE ANOMALY...", (120, 120, 140), cx, cy)
        return
    if is_white:
        color = (180, 220, 255)
        lines = ["WHITE HOLE",
                 f"ANCHOR RESTORED  +{C.WHITE_HOLE_STABILITY_RESTORE:.0f} STABILITY"]
    else:
        color = (220, 80, 80)
        lines = ["BLACK HOLE",
                 f"ANCHOR DESTABILISED  −{C.BLACK_HOLE_STABILITY_COST:.0f} STABILITY"]
    for j, text in enumerate(lines):
        _draw_text(screen, font, text, color, cx, cy - 36 + j * 90)


def draw_rest_screen(
    screen: pygame.Surface,
    font: pygame.font.Font,
    healed: int,
    integrity: int,
    screen_width: int,
    screen_height: int,
    mono: pygame.font.Font | None = None,
    title: pygame.font.Font | None = None,
) -> None:
    """Draw the rest point screen: how much integrity came back."""
    m = mono or font
    screen.fill((0, 0, 0))
    cx, cy = screen_width // 2, screen_height // 2
    _draw_text(screen, title or font, "REST POINT", _TITLE_COLOR, cx, cy - 180)
    gained = f"Integrity +{healed}" if healed > 0 else "Integrity already full"
    _draw_text(screen, font, f"{gained}   ({integrity}/{C.ANCHOR_INTEGRITY_MAX})", _STAT_COLOR, cx, cy - 18)
    _draw_text(screen, m, "Press ENTER", _PROMPT_COLOR, cx, cy + 108)


def draw_death_screen(
    screen: pygame.Surface,
    font: pygame.font.Font,
    run_state: object,
    screen_width: int,
    screen_height: int,
    meta: object = None,
    mono: pygame.font.Font | None = None,
    title: pygame.font.Font | None = None,
) -> None:
    """Draw the end-of-run death screen with stats and all-time bests (typed in `mono`)."""
    m = mono or font
    screen.fill((0, 0, 0))
    cx, cy = screen_width // 2, screen_height // 2
    _draw_text(screen, title or font, "RUN OVER", (220, 80, 80), cx, cy - 260)
    cause = getattr(run_state, "last_death_cause", "")
    if cause:
        _draw_text(screen, m, f"Cause: {cause}", (200, 100, 100), cx, cy - 108)
    _draw_run_stats(screen, m, run_state, cx, cy + 18)
    _draw_all_time_best(screen, m, meta, cx, cy + 252, _BEST_COLOR, prefix="All time — ")
    _draw_text(screen, m, "Press ENTER", _PROMPT_COLOR, cx, cy + 342)


def draw_win_screen(
    screen: pygame.Surface,
    font: pygame.font.Font,
    run_state: object,
    screen_width: int,
    screen_height: int,
    meta: object = None,
    mono: pygame.font.Font | None = None,
    title: pygame.font.Font | None = None,
) -> None:
    """Draw the win screen shown when the singularity node is reached (stats typed in `mono`)."""
    m = mono or font
    screen.fill((0, 0, 0))
    cx, cy = screen_width // 2, screen_height // 2
    _draw_text(screen, title or font, "THE FOLD HOLDS", (200, 220, 100), cx, cy - 230)
    _draw_run_stats(screen, m, run_state, cx, cy - 36)
    _draw_all_time_best(screen, m, meta, cx, cy + 216, _BEST_COLOR, prefix="All time — ")
    _draw_text(screen, m, "Press ENTER", _PROMPT_COLOR, cx, cy + 306)
