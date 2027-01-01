"""The node map screen: the run's star chart, drawn as a pure read of run state (G1).

Depth runs bottom (start) to top (the singularity); lanes run left to right.
The look is Bonestell Descent (bonestell.py, picked 2026-12-31 as a placeholder):
a painted sky, combat as moonlets with an amber hostile light, holes as lensing
rings, rest points as stations, curved route arcs and the black hole at the top.
The chart is drawn into a rectangle so it sits in the left column; the build
panel (build_panel.py) fills the right, on a dark plate painted into the sky.

Pure draw: run_state is read duck-typed (no imports from systems or data).
"""
from __future__ import annotations

import pygame

import constants as C
from src.rendering import bonestell
from src.rendering.build_panel import NodeMapInfo, draw_build_panel

CHART_RECT = pygame.Rect(40, 92, 280, 330)     # left column of the 800×600 menu screen
BUILD_RECT = pygame.Rect(370, 92, 410, 470)    # right column: the build panel
_LEFT_CX = 180                                  # centre of the left column
_NODE_R = bonestell.NODE_R
_SINGULARITY_R = 12
_LINE_W = 2
_FAINT_LINE_W = 1
_PATH_LINE_W = 3
_SELECT_RING_GAP = 6
_CHOICE_RING_GAP = 3

_TITLE = (200, 220, 255)
_HEADER = (160, 170, 190)
_LINK = (70, 84, 94)            # faint route arcs
_PATH = bonestell.STAR          # the route travelled
_NEXT = bonestell.FOLD_EDGE     # arcs leaving the selected node
_AHEAD = (118, 132, 142)        # further routes still open from the selected node
_CHOICE = bonestell.STAR
_SELECTED = (79, 209, 224)      # Art Bible Fold edge cyan
_DESC = (150, 165, 185)
_PROMPT = (120, 140, 170)

_LEGEND = (("combat", "COMBAT"), ("hole", "ANOMALY"), ("rest", "REST"))
_LEGEND_Y = 440
_LEGEND_LABEL_PAD = 4
_LEGEND_GAP = 16
_TITLE_Y = 14
_HEADER_Y = 50
_DESC_Y = 470
_PROMPT_BOTTOM_MARGIN = 40


def node_xy(rect: pygame.Rect, depth: int, lane: int) -> tuple[int, int]:
    """Screen position of a chart node; depth `RUN_MAP_DEPTH` is the singularity (top row)."""
    step = rect.height / (C.RUN_MAP_DEPTH + 1)
    y = int(rect.bottom - (depth + 0.5) * step)
    if depth >= C.RUN_MAP_DEPTH:
        return rect.centerx, y
    return int(rect.x + (lane + 0.5) * rect.width / C.RUN_MAP_LANES), y


def warm_node_map(screen_width: int, screen_height: int) -> None:
    """Paint and cache the backdrop and node sprites up front, so the first visit doesn't hitch."""
    bonestell.backdrop(screen_width, screen_height, tuple(BUILD_RECT))
    for kind, _ in _LEGEND:
        for state in bonestell.STATE_ALPHA:
            bonestell.node_sprite(kind, state)


def reachable_from(run_map: object, depth: int, lane: int) -> set[tuple[int, int]]:
    """Every (depth, lane) reachable from one node, including itself."""
    seen, frontier = {(depth, lane)}, [(depth, lane)]
    while frontier:
        d, l = frontier.pop()
        for nxt in run_map.layers[d][l].links:
            if (d + 1, nxt) not in seen:
                seen.add((d + 1, nxt))
                frontier.append((d + 1, nxt))
    return seen


def draw_node_map(screen: pygame.Surface, font: pygame.font.Font, small: pygame.font.Font,
                  run_state: object, screen_width: int, screen_height: int, registry: object,
                  selected_lane: int | None, info: NodeMapInfo) -> None:
    """Whole node map: header; chart, legend, selected node and prompt left; the build right."""
    screen.blit(bonestell.backdrop(screen_width, screen_height, tuple(BUILD_RECT)), (0, 0))
    cx = screen_width // 2
    _text(screen, font, "STAR CHART", _TITLE, cx, _TITLE_Y)
    _text(screen, font, _header(run_state, info), _HEADER, cx, _HEADER_Y)
    draw_chart(screen, run_state, selected_lane, CHART_RECT)
    _draw_legend(screen, small)
    for j, line in enumerate(describe_node(run_state, selected_lane, info.rest_heal)):
        _text(screen, small, line, _DESC, _LEFT_CX, _DESC_Y + j * small.get_linesize())
    prompt = "ENTER: face the singularity" if run_state.at_singularity else "A/D: choose    ENTER: go"
    _text(screen, font, prompt, _PROMPT, _LEFT_CX, screen_height - _PROMPT_BOTTOM_MARGIN)
    draw_build_panel(screen, font, small, run_state, registry, info, BUILD_RECT)


def draw_chart(screen: pygame.Surface, run_state: object, selected_lane: int | None,
               rect: pygame.Rect) -> None:
    """Route arcs, then the black hole, then nodes and the selection, inside `rect`."""
    run_map, depth = run_state.run_map, run_state.current_node_idx
    ahead = set()
    if selected_lane is not None and not run_state.at_singularity:
        ahead = reachable_from(run_map, depth, selected_lane)
    _draw_links(screen, run_state, rect, ahead)
    sx, sy = node_xy(rect, C.RUN_MAP_DEPTH, 0)
    bonestell.draw_singularity(screen, sx, sy, _SINGULARITY_R)
    if run_state.at_singularity:
        pygame.draw.circle(screen, _SELECTED, (sx, sy), _SINGULARITY_R + _SELECT_RING_GAP, _LINE_W)
    choices = set() if run_state.at_singularity else set(run_state.choices())
    for d, layer in enumerate(run_map.layers):
        for node in layer:
            state = _node_state(run_state, d, node.lane, choices, ahead)
            x, y = node_xy(rect, d, node.lane)
            bonestell.blit_node(screen, getattr(node.kind, "value", node.kind), state, x, y)
            if state == "choice":
                pygame.draw.circle(screen, _CHOICE, (x, y), _NODE_R + _CHOICE_RING_GAP, 1)
            if d == depth and node.lane == selected_lane:
                pygame.draw.circle(screen, _SELECTED, (x, y), _NODE_R + _SELECT_RING_GAP, _LINE_W)


def describe_node(run_state: object, lane: int | None, rest_heal: int) -> list[str]:
    """One or two lines saying what the selected node is and what it risks."""
    if run_state.at_singularity or lane is None:
        return ["THE SINGULARITY", "The end of the run."]
    kind = run_state.run_map.layers[run_state.current_node_idx][lane].kind
    if kind == "combat":
        return ["COMBAT: clear the room", "Reward: pick 1 of 3 items"]
    if kind == "hole":
        return ["ANOMALY: white or black? No way to tell",
                f"White heals, +{C.WHITE_HOLE_STABILITY_RESTORE:.0f}.  "
                f"Black -1 integrity, -{C.BLACK_HOLE_STABILITY_COST:.0f}"]
    heal = "fully" if rest_heal >= C.ANCHOR_INTEGRITY_MAX else f"+{rest_heal}"
    return ["REST POINT", f"Restores integrity {heal}"]


def _header(run_state: object, info: NodeMapInfo) -> str:
    """Resources the next room starts with: integrity (carries over), chrono (refills), stability."""
    return (f"INTEGRITY {info.integrity}/{C.ANCHOR_INTEGRITY_MAX}    CHRONO {info.chrono:.0f}    "
            f"FOLD STABILITY {run_state.fold_stability:.0f}")


def _node_state(run_state: object, depth: int, lane: int, choices: set[int],
                ahead: set[tuple[int, int]]) -> str:
    """Visited, closed off, choosable, reachable from the selection, or further out."""
    path, current = run_state.path, run_state.current_node_idx
    if depth < current:
        return "visited" if depth < len(path) and path[depth] == lane else "closed"
    if depth == current and lane in choices:
        return "choice"
    return "ahead" if (depth, lane) in ahead else "future"


def _draw_links(screen: pygame.Surface, run_state: object, rect: pygame.Rect,
                ahead: set[tuple[int, int]]) -> None:
    """Route arcs: travelled solid; leaving the selection dashed cyan; still open, dashed steel; the rest faint."""
    run_map, path = run_state.run_map, run_state.path
    for d, layer in enumerate(run_map.layers):
        for node in layer:
            start = node_xy(rect, d, node.lane)
            to_top = d + 1 >= run_map.depth_count
            for lane in ([0] if to_top else node.links):
                end = node_xy(rect, d + 1, lane)
                travelled = not to_top and d + 1 < len(path) and path[d] == node.lane and path[d + 1] == lane
                travelled |= to_top and run_state.at_singularity and path[d] == node.lane
                open_ahead = (d, node.lane) in ahead and (to_top or (d + 1, lane) in ahead)
                if travelled:
                    bonestell.draw_arc(screen, start, end, _PATH, _PATH_LINE_W, dashed=False)
                elif open_ahead and d == run_state.current_node_idx:
                    bonestell.draw_arc(screen, start, end, _NEXT, _LINE_W, dashed=True)
                elif open_ahead:
                    bonestell.draw_arc(screen, start, end, _AHEAD, _FAINT_LINE_W, dashed=True)
                else:
                    bonestell.draw_arc(screen, start, end, _LINK, _FAINT_LINE_W, dashed=True)


def _draw_legend(screen: pygame.Surface, small: pygame.font.Font) -> None:
    """Node key in one row under the chart, each label followed by a gap."""
    x = CHART_RECT.x
    for kind, label in _LEGEND:
        bonestell.blit_node(screen, kind, "ahead", x + _NODE_R, _LEGEND_Y)
        surf = small.render(label, True, _DESC)
        screen.blit(surf, (x + 2 * _NODE_R + _LEGEND_LABEL_PAD, _LEGEND_Y - surf.get_height() // 2))
        x += 2 * _NODE_R + _LEGEND_LABEL_PAD + surf.get_width() + _LEGEND_GAP


def _text(screen: pygame.Surface, font: pygame.font.Font, text: str,
          color: tuple[int, int, int], cx: int, y: int) -> None:
    """One line of text centred on cx."""
    surf = font.render(text, True, color)
    screen.blit(surf, (cx - surf.get_width() // 2, y))
