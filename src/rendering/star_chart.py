"""The node map screen: the run's star chart, drawn as a pure read of run state (G1).

Laid out for the 1920×1080 frame (HD frame, 2026-12-31) after the Bonestell
Descent mockup: depth runs left to right across the sky toward the black hole,
lanes drift downward as the route falls in; a caption with a leader line names
the selected node; the build panel (build_panel.py) sits on a plate at the right.
Route arcs and the black hole are drawn at 2× and shrunk for smooth lines, and
cached until the route or the selection changes.

Pure draw: run_state is read duck-typed (no imports from systems or data).
"""
from __future__ import annotations

import pygame

import constants as C
from src.rendering import bonestell
from src.rendering.build_panel import NodeMapInfo, draw_build_panel

CHART_RECT = pygame.Rect(60, 150, 1090, 830)   # the sky the route crosses
BUILD_RECT = pygame.Rect(1200, 130, 680, 890)  # right column: the build panel
_NODE_R = bonestell.NODE_R
_SINGULARITY_R = 52
_LINK_SS = 2                  # route arcs drawn at 2× then shrunk
_SELECT_RING = (12, 4)        # gap beyond the node, width
_CURRENT_RING = (14, 2)
_BRACKET = (14, 10, 2)        # choice corner brackets: distance beyond the node, arm length, width

_TITLE = bonestell.STAR
_HEADER = (160, 170, 190)
_SELECTED = (79, 209, 224)    # Art Bible Fold edge cyan
_DESC = bonestell.STEEL_HI
_PROMPT = (120, 140, 170)
_LEADER = (*bonestell.STAR, 130)

# Route arc styles: colour with alpha, width and dash (on, off) at 1× — mockup linkStyle().
_ARC_TRAVELLED = ((*bonestell.STAR, 217), 4, None)
_ARC_NEXT = ((*bonestell.FOLD_CORE, 230), 3, (12, 10))
_ARC_AHEAD = ((*bonestell.STEEL_HI, 120), 2, (5, 8))
_ARC_FUTURE = ((*bonestell.STEEL_HI, 80), 2, (5, 8))
_ARC_CLOSED = ((*bonestell.STEEL, 46), 2, None)

_LEGEND = (("combat", "COMBAT"), ("hole", "ANOMALY"), ("rest", "REST"))
_TITLE_POS = (72, 36)
_HEADER_POS = (74, 100)
_LEGEND_Y = 1020
_LEGEND_GAP = 36
_LEGEND_LABEL_OFFSET = 48   # sprite centre to label: clears the rest station's ring
_TITLE_SPACING = 6
_CAPTION_SPACING = 3
_CAPTION_REACH = (90, 120, 30, 12)   # elbow dx, elbow dy, shelf length, text gap
_SINGULARITY_LABEL_GAP = 64

_layer_cache: dict[str, object] = {"key": None, "surface": None}


def node_xy(rect: pygame.Rect, depth: int, lane: int) -> tuple[int, int]:
    """Screen position of a chart node; depth `RUN_MAP_DEPTH` is the singularity."""
    x0, span = rect.x + 0.07 * rect.w, 0.80 * rect.w
    if depth >= C.RUN_MAP_DEPTH:
        return int(x0 + span), int(rect.y + 0.50 * rect.h)
    t = depth / C.RUN_MAP_DEPTH
    x = x0 + depth * span / C.RUN_MAP_DEPTH + (lane - 1) * 0.022 * rect.w
    y = rect.y + rect.h * (0.17 + 0.29 * lane) + t * t * rect.h * 0.10
    return int(x), int(y)


def warm_node_map(screen_width: int, screen_height: int) -> None:
    """Paint and cache the backdrop, node sprites and black hole up front, so the first visit doesn't hitch."""
    bonestell.backdrop(screen_width, screen_height, tuple(BUILD_RECT))
    bonestell.singularity_sprite(_SINGULARITY_R)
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
    """Whole node map: painted sky, header, chart with its caption, legend, prompt and the build."""
    screen.blit(bonestell.backdrop(screen_width, screen_height, tuple(BUILD_RECT)), (0, 0))
    _spaced(screen, font, "STAR CHART", _TITLE, _TITLE_POS, _TITLE_SPACING)
    screen.blit(small.render(_header(run_state, info), True, _HEADER), _HEADER_POS)
    draw_chart(screen, run_state, selected_lane, CHART_RECT)
    _draw_caption(screen, small, run_state, selected_lane, info.rest_heal)
    _draw_legend(screen, small)
    prompt = "ENTER: face the singularity" if run_state.at_singularity else "A/D: choose    ENTER: go"
    surf = font.render(prompt, True, _PROMPT)
    screen.blit(surf, (CHART_RECT.right - surf.get_width(), _LEGEND_Y - surf.get_height() // 2))
    draw_build_panel(screen, font, small, run_state, registry, info, BUILD_RECT)


def draw_chart(screen: pygame.Surface, run_state: object, selected_lane: int | None,
               rect: pygame.Rect) -> None:
    """Route arcs and the black hole (cached, smooth), then nodes and their markings."""
    run_map, depth = run_state.run_map, run_state.current_node_idx
    ahead = set()
    if selected_lane is not None and not run_state.at_singularity:
        ahead = reachable_from(run_map, depth, selected_lane)
    screen.blit(_route_layer(run_state, rect, ahead, selected_lane), rect.topleft)
    sx, sy = node_xy(rect, C.RUN_MAP_DEPTH, 0)
    bonestell.draw_singularity(screen, sx, sy, _SINGULARITY_R)
    if run_state.at_singularity:
        pygame.draw.circle(screen, _SELECTED, (sx, sy), _SINGULARITY_R + _SELECT_RING[0], _SELECT_RING[1])
    choices = set() if run_state.at_singularity else set(run_state.choices())
    for d, layer in enumerate(run_map.layers):
        for node in layer:
            state = _node_state(run_state, d, node.lane, choices, ahead)
            x, y = node_xy(rect, d, node.lane)
            bonestell.blit_node(screen, getattr(node.kind, "value", node.kind), state, x, y)
            _draw_marks(screen, run_state, d, node.lane, state, selected_lane, (x, y))


def _draw_marks(screen: pygame.Surface, run_state: object, d: int, lane: int, state: str,
                selected_lane: int | None, xy: tuple[int, int]) -> None:
    """Where you are (white ring), what you can pick (corner brackets), what you picked (cyan ring)."""
    path = run_state.path
    if path and d == len(path) - 1 and path[-1] == lane and d < run_state.current_node_idx:
        pygame.draw.circle(screen, bonestell.STAR, xy, _NODE_R + _CURRENT_RING[0], _CURRENT_RING[1])
    if state == "choice":
        _draw_brackets(screen, xy)
    if d == run_state.current_node_idx and lane == selected_lane:
        pygame.draw.circle(screen, _SELECTED, xy, _NODE_R + _SELECT_RING[0], _SELECT_RING[1])


def _draw_brackets(screen: pygame.Surface, xy: tuple[int, int]) -> None:
    """Four corner brackets around a node you can choose (mockup: the 'next' mark)."""
    gap, arm, width = _BRACKET
    b = _NODE_R + gap
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corner = (xy[0] + sx * b, xy[1] + sy * b)
        pygame.draw.lines(screen, bonestell.STEEL_HI, False,
                          [(corner[0], corner[1] - sy * arm), corner, (corner[0] - sx * arm, corner[1])], width)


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


def _route_layer(run_state: object, rect: pygame.Rect, ahead: set[tuple[int, int]],
                 selected_lane: int | None) -> pygame.Surface:
    """All route arcs, drawn at 2× and shrunk; rebuilt only when the route or selection changes."""
    key = (id(run_state.run_map), tuple(run_state.path), run_state.current_node_idx,
           selected_lane, run_state.at_singularity, tuple(rect))
    if _layer_cache["key"] != key:
        f = _LINK_SS
        big = pygame.Surface((rect.w * f, rect.h * f), pygame.SRCALPHA)
        _draw_links(big, run_state, rect, ahead, f)
        _layer_cache["key"], _layer_cache["surface"] = key, pygame.transform.smoothscale(big, rect.size)
    return _layer_cache["surface"]


def _draw_links(big: pygame.Surface, run_state: object, rect: pygame.Rect,
                ahead: set[tuple[int, int]], f: int) -> None:
    """Every arc in its style, on a canvas `f`× the chart rect (origin at the rect's corner)."""
    run_map = run_state.run_map
    sx, sy = node_xy(rect, C.RUN_MAP_DEPTH, 0)
    into_hole = (sx - int(_SINGULARITY_R * 1.3), sy)
    local = lambda p: ((p[0] - rect.x) * f, (p[1] - rect.y) * f)   # noqa: E731
    for d, layer in enumerate(run_map.layers):
        for node in layer:
            to_top = d + 1 >= run_map.depth_count
            for lane in ([0] if to_top else node.links):
                end = into_hole if to_top else node_xy(rect, d + 1, lane)
                color, width, dash = _arc_style(run_state, d, node.lane, lane, to_top, ahead)
                dash = None if dash is None else (dash[0] * f, dash[1] * f)
                start = local(node_xy(rect, d, node.lane))
                bonestell.paint.dashed_polyline(big, bonestell.arc_points(start, local(end), bonestell.ARC_LIFT * f),
                                                color, width * f, dash)


def _arc_style(run_state: object, d: int, lane: int, next_lane: int, to_top: bool,
               ahead: set[tuple[int, int]]) -> tuple:
    """Travelled solid white; leaving the selection dashed cyan; open ahead, steel; behind you, faint."""
    path = run_state.path
    travelled = not to_top and d + 1 < len(path) and path[d] == lane and path[d + 1] == next_lane
    travelled |= to_top and run_state.at_singularity and path[d] == lane
    open_ahead = (d, lane) in ahead and (to_top or (d + 1, next_lane) in ahead)
    if travelled:
        return _ARC_TRAVELLED
    if open_ahead:
        return _ARC_NEXT if d == run_state.current_node_idx else _ARC_AHEAD
    return _ARC_CLOSED if d < run_state.current_node_idx else _ARC_FUTURE


def _draw_caption(screen: pygame.Surface, small: pygame.font.Font, run_state: object,
                  lane: int | None, rest_heal: int) -> None:
    """Name the selected node with a leader line to a caption, flipped to stay inside the chart."""
    title, desc = describe_node(run_state, lane, rest_heal)
    if run_state.at_singularity or lane is None:
        x, y = node_xy(CHART_RECT, C.RUN_MAP_DEPTH, 0)
        _spaced(screen, small, "THE SINGULARITY", bonestell.FOLD_CORE, None, _CAPTION_SPACING,
                centre=(x, y + _SINGULARITY_R + _SINGULARITY_LABEL_GAP))
        return
    x, y = node_xy(CHART_RECT, run_state.current_node_idx, lane)
    dx, dy, shelf, gap = _CAPTION_REACH
    title_s = _spaced_surface(small, title.upper(), _TITLE, _CAPTION_SPACING)
    desc_s = small.render(desc, True, _DESC)
    width = max(title_s.get_width(), desc_s.get_width())
    sx = -1 if x + dx + shelf + gap + width > CHART_RECT.right else 1
    sy = 1 if y - dy - title_s.get_height() < CHART_RECT.top else -1
    elbow, end = (x + sx * dx, y + sy * dy), (x + sx * (dx + shelf), y + sy * dy)
    layer = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    pygame.draw.lines(layer, _LEADER, False, [(x + sx * (_NODE_R + 8), y + sy * (_NODE_R + 8)), elbow, end], 2)
    screen.blit(layer, (0, 0))
    tx = end[0] + gap if sx > 0 else end[0] - gap - width
    ty = end[1] - title_s.get_height() // 2
    screen.blit(title_s, (tx, ty))
    screen.blit(desc_s, (tx, ty + title_s.get_height()))


def _draw_legend(screen: pygame.Surface, small: pygame.font.Font) -> None:
    """Node key in one row under the chart."""
    x = CHART_RECT.x
    for kind, label in _LEGEND:
        bonestell.blit_node(screen, kind, "ahead", x + _NODE_R, _LEGEND_Y)
        surf = small.render(label, True, _DESC)
        label_x = x + _NODE_R + _LEGEND_LABEL_OFFSET
        screen.blit(surf, (label_x, _LEGEND_Y - surf.get_height() // 2))
        x = label_x + surf.get_width() + _LEGEND_GAP


def _spaced_surface(font: pygame.font.Font, text: str, color: tuple[int, int, int],
                    spacing: int) -> pygame.Surface:
    """Text with extra space between letters (mockup: spaced())."""
    glyphs = [font.render(ch, True, color) for ch in text]
    w = sum(g.get_width() for g in glyphs) + spacing * max(0, len(glyphs) - 1)
    surf = pygame.Surface((max(1, w), font.get_height()), pygame.SRCALPHA)
    x = 0
    for g in glyphs:
        surf.blit(g, (x, 0))
        x += g.get_width() + spacing
    return surf


def _spaced(screen: pygame.Surface, font: pygame.font.Font, text: str, color: tuple[int, int, int],
            topleft: tuple[int, int] | None, spacing: int, centre: tuple[int, int] | None = None) -> None:
    """Blit letter-spaced text by its top-left corner, or centred on `centre`."""
    surf = _spaced_surface(font, text, color, spacing)
    screen.blit(surf, surf.get_rect(center=centre) if centre else topleft)
