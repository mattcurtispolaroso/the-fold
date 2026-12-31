"""The node map screen: the run's star chart, drawn as a pure read of run state (G1).

Depth runs bottom (start) to top (the singularity); lanes run left to right.
Node kinds are shapes, not text: a diamond for combat, a ring (a hole) for an
anomaly, a cross for a rest point. The chart is drawn into a rectangle so the
planned two-column node map can put it in its left column.

Pure draw: run_state is read duck-typed (no imports from systems or data).
"""
from __future__ import annotations

import pygame

import constants as C

CHART_RECT = pygame.Rect(250, 104, 300, 340)   # x, y, w, h on the 800×600 menu screen
_NODE_R = 12
_SINGULARITY_R = 18
_LINE_W = 2
_PATH_LINE_W = 4
_SELECT_RING_GAP = 6

_TITLE = (200, 220, 255)
_HEADER = (160, 170, 190)
_LINK = (40, 50, 62)
_PATH = (154, 168, 178)        # Art Bible steel highlight
_VISITED = (120, 132, 142)
_FUTURE = (60, 70, 82)
_REACHABLE = (110, 125, 140)
_CHOICE = (216, 228, 230)      # Art Bible star white
_SELECTED = (79, 209, 224)     # Art Bible Fold edge cyan
_DESC = (150, 165, 185)
_PROMPT = (80, 100, 140)
_HOLE_CORE = (0, 0, 0)

_LEGEND_X = 590
_LEGEND_Y = 180
_LEGEND_STEP = 44
_LEGEND = (("combat", "COMBAT"), ("hole", "ANOMALY"), ("rest", "REST"))
_TITLE_Y = 24
_HEADER_Y = 60
_DESC_Y = 454
_DESC_STEP = 30
_ITEMS_Y = 520
_PROMPT_BOTTOM_MARGIN = 44
_ITEMS_MAX_CHARS = 70


def node_xy(rect: pygame.Rect, depth: int, lane: int) -> tuple[int, int]:
    """Screen position of a chart node; depth `RUN_MAP_DEPTH` is the singularity (top row)."""
    step = rect.height / (C.RUN_MAP_DEPTH + 1)
    y = int(rect.bottom - (depth + 0.5) * step)
    if depth >= C.RUN_MAP_DEPTH:
        return rect.centerx, y
    return int(rect.x + (lane + 0.5) * rect.width / C.RUN_MAP_LANES), y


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


def draw_node_map(screen: pygame.Surface, font: pygame.font.Font, run_state: object,
                  screen_width: int, screen_height: int, registry: object = None,
                  selected_lane: int | None = None, integrity: int | None = None,
                  rest_heal: int = C.ANCHOR_INTEGRITY_MAX) -> None:
    """Draw the whole node map screen: header, chart, legend, selected node, items, prompt."""
    screen.fill((0, 0, 0))
    cx = screen_width // 2
    _text(screen, font, "STAR CHART", _TITLE, cx, _TITLE_Y)
    _text(screen, font, _header(run_state, integrity), _HEADER, cx, _HEADER_Y)
    draw_chart(screen, run_state, selected_lane, CHART_RECT)
    _draw_legend(screen, font)
    for j, line in enumerate(describe_node(run_state, selected_lane, rest_heal)):
        _text(screen, font, line, _DESC, cx, _DESC_Y + j * _DESC_STEP)
    _draw_items(screen, font, run_state, registry, cx, _ITEMS_Y)
    prompt = "ENTER: face the singularity" if run_state.at_singularity else "A/D: choose    ENTER: go"
    _text(screen, font, prompt, _PROMPT, cx, screen_height - _PROMPT_BOTTOM_MARGIN)


def draw_chart(screen: pygame.Surface, run_state: object, selected_lane: int | None,
               rect: pygame.Rect) -> None:
    """Links, then nodes, then the singularity, inside `rect`."""
    run_map, depth = run_state.run_map, run_state.current_node_idx
    ahead = set()
    if selected_lane is not None and not run_state.at_singularity:
        ahead = reachable_from(run_map, depth, selected_lane)
    _draw_links(screen, run_state, rect)
    choices = set() if run_state.at_singularity else set(run_state.choices())
    for d, layer in enumerate(run_map.layers):
        for node in layer:
            color = _node_color(run_state, d, node.lane, choices, ahead)
            x, y = node_xy(rect, d, node.lane)
            _draw_shape(screen, node.kind, color, x, y)
            if d == depth and node.lane == selected_lane:
                pygame.draw.circle(screen, _SELECTED, (x, y), _NODE_R + _SELECT_RING_GAP, _LINE_W)
    sx, sy = node_xy(rect, C.RUN_MAP_DEPTH, 0)
    top = _SELECTED if run_state.at_singularity else _CHOICE
    pygame.draw.circle(screen, top, (sx, sy), _SINGULARITY_R, _LINE_W)
    pygame.draw.circle(screen, top, (sx, sy), _SINGULARITY_R // 2)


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


def _header(run_state: object, integrity: int | None) -> str:
    """Resources line: integrity (if known) and fold stability."""
    stability = f"FOLD STABILITY {run_state.fold_stability:.0f}"
    if integrity is None:
        return stability
    return f"INTEGRITY {integrity}/{C.ANCHOR_INTEGRITY_MAX}     {stability}"


def _node_color(run_state: object, depth: int, lane: int, choices: set[int],
                ahead: set[tuple[int, int]]) -> tuple[int, int, int]:
    """Visited, choosable, reachable from the selection, or out of reach."""
    path, current = run_state.path, run_state.current_node_idx
    if depth < current:
        return _VISITED if depth < len(path) and path[depth] == lane else _FUTURE
    if depth == current and lane in choices:
        return _CHOICE
    return _REACHABLE if (depth, lane) in ahead else _FUTURE


def _draw_links(screen: pygame.Surface, run_state: object, rect: pygame.Rect) -> None:
    """Every link, with the travelled route drawn thicker and brighter."""
    run_map, path = run_state.run_map, run_state.path
    for d, layer in enumerate(run_map.layers):
        for node in layer:
            start = node_xy(rect, d, node.lane)
            targets = node.links if d + 1 < run_map.depth_count else [0]
            for lane in targets:
                end = node_xy(rect, d + 1, lane)
                travelled = d + 1 < len(path) and path[d] == node.lane and path[d + 1] == lane
                travelled |= d + 1 >= run_map.depth_count and run_state.at_singularity and path[d] == node.lane
                pygame.draw.line(screen, _PATH if travelled else _LINK, start, end,
                                 _PATH_LINE_W if travelled else _LINE_W)


def _draw_shape(screen: pygame.Surface, kind: str, color: tuple[int, int, int], x: int, y: int) -> None:
    """Diamond for combat, ring for an anomaly, cross for a rest point."""
    r = _NODE_R
    if kind == "combat":
        pygame.draw.polygon(screen, color, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)])
    elif kind == "hole":
        pygame.draw.circle(screen, color, (x, y), r)
        pygame.draw.circle(screen, _HOLE_CORE, (x, y), r // 2)
    else:
        arm = r // 3
        pygame.draw.rect(screen, color, (x - arm, y - r, 2 * arm, 2 * r))
        pygame.draw.rect(screen, color, (x - r, y - arm, 2 * r, 2 * arm))


def _draw_legend(screen: pygame.Surface, font: pygame.font.Font) -> None:
    """Shape key to the right of the chart."""
    for j, (kind, label) in enumerate(_LEGEND):
        y = _LEGEND_Y + j * _LEGEND_STEP
        _draw_shape(screen, kind, _REACHABLE, _LEGEND_X, y)
        surf = font.render(label, True, _DESC)
        screen.blit(surf, (_LEGEND_X + 2 * _NODE_R, y - surf.get_height() // 2))


def _draw_items(screen: pygame.Surface, font: pygame.font.Font, run_state: object,
                registry: object, cx: int, y: int) -> None:
    """ITEMS line listing owned items with ranks, truncated to fit."""
    owned = getattr(run_state, "owned_items", [])
    if not owned or registry is None:
        return
    parts = []
    for entry in owned:
        defn = registry.get_item(entry["id"])
        parts.append(f"{defn.name if defn else entry['id']} R{entry.get('rank', 1)}")
    text = "ITEMS: " + ", ".join(parts)
    if len(text) > _ITEMS_MAX_CHARS:
        text = text[:_ITEMS_MAX_CHARS - 1] + "…"
    _text(screen, font, text, (100, 160, 100), cx, y)



def _text(screen: pygame.Surface, font: pygame.font.Font, text: str,
          color: tuple[int, int, int], cx: int, y: int) -> None:
    """One line of text centred on cx."""
    surf = font.render(text, True, color)
    screen.blit(surf, (cx - surf.get_width() // 2, y))
