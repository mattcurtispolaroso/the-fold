"""G1: the star chart screen, choosing a route through main's flow, and rest points."""
from __future__ import annotations

import os
import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.data.run_map import NodeType
from src.rendering.camera import Camera
from src.rendering.gpu.feel import Feel
from src.rendering.interpolation import RenderInterpolator
from src.rendering.build_panel import NodeMapInfo
from src.rendering.loader import load_font
from src.rendering import bonestell
from src.rendering.star_chart import CHART_RECT, describe_node, draw_node_map, node_xy
from src.rendering.vfx import ParticlePool
from src.systems.events import EventBus
from src.systems.game_state import GameState
from src.systems.input_frame import InputBuffer
from src.systems.rest import apply_rest, rest_heal_amount
from src.systems.world import World

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FONT = load_font(ROOT)
_SMALL = load_font(ROOT, C.SMALL_FONT_SIZE)
_SELECTED_RGB = (79, 209, 224)


class _Log:
    """Silent logger."""

    def log_event(self, *_: object, **__: object) -> None:
        """Discard."""

    def log_warning(self, *_: object, **__: object) -> None:
        """Discard."""


_REGISTRY = main.load_item_registry(ROOT, _Log())
_ANIMATOR = main.PlayerAnimator()   # load once: it logs missing legacy sprite sheets


def _game(seed: int = 11) -> tuple:
    """World + presentation + flow sitting on the star chart of a fresh run."""
    world = World(_REGISTRY, EventBus())
    camera = Camera(main.WIDTH, main.HEIGHT)
    pres = main.Presentation(camera=camera, feel=Feel(camera), particles=ParticlePool(),
                             animator=_ANIMATOR, interp=RenderInterpolator(),
                             logger=_Log())
    world.load_level(main.LEVELS[0], announce=False)
    world.new_run(seed)
    flow = main.Flow(state=GameState.NODE_MAP)
    return world, pres, flow, InputBuffer()


def _enter(game: tuple) -> None:
    """Press ENTER on the current screen."""
    world, pres, flow, inputs = game
    main._on_enter_key(world, pres, flow, inputs, None, None)


def _finish_node(game: tuple) -> None:
    """Pretend the current room is done and go back to the chart."""
    world, _, flow, _ = game
    world.run_state.advance_node()
    flow.state = GameState.NODE_MAP


class TestDrawing(unittest.TestCase):
    """The screen draws in every situation and fits the 1920×1080 frame."""

    def _draw(self, rs: object, lane: int | None) -> pygame.Surface:
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        info = NodeMapInfo(integrity=2, chrono=C.CHRONO_RESERVE_MAX, dilation_cost=25.0,
                           rotation_cost=C.GRAVITY_ROTATION_COST, rest_heal=C.ANCHOR_INTEGRITY_MAX)
        draw_node_map(surf, _FONT, _SMALL, rs, C.SCREEN_WIDTH, C.SCREEN_HEIGHT, _REGISTRY, lane, info)
        return surf

    def test_draws_at_start_mid_run_and_singularity(self) -> None:
        world, _, flow, _ = _game()
        rs = world.run_state
        self._draw(rs, main._selected_lane(rs, flow))
        for _ in range(4):
            rs.choose(rs.choices()[0])
            rs.advance_node()
        self._draw(rs, main._selected_lane(rs, flow))
        while not rs.at_singularity:
            rs.choose(rs.choices()[0])
            rs.advance_node()
        self._draw(rs, None)

    def test_selection_ring_is_drawn_on_the_selected_node(self) -> None:
        world, _, _, _ = _game()
        surf = self._draw(world.run_state, 2)
        x, y = node_xy(CHART_RECT, 0, 2)
        reach = bonestell.NODE_R + 20
        ring = [surf.get_at((x + dx, y)) for dx in range(-reach, reach + 1)]
        self.assertTrue(any(tuple(p)[:3] == _SELECTED_RGB for p in ring))

    def test_nodes_sit_inside_the_chart(self) -> None:
        for depth in range(C.RUN_MAP_DEPTH + 1):
            for lane in range(C.RUN_MAP_LANES):
                self.assertTrue(CHART_RECT.inflate(2, 2).collidepoint(node_xy(CHART_RECT, depth, lane)))

    def test_description_lines_fit_the_screen(self) -> None:
        world, _, _, _ = _game()
        rs = world.run_state
        for kind in ("combat", "hole", "rest"):
            for layer in rs.run_map.layers:
                layer[0].kind = NodeType(kind)
            for heal in (C.ANCHOR_INTEGRITY_MAX, C.REST_LATE_HEAL):
                for line in describe_node(rs, 0, heal):
                    self.assertLess(_FONT.size(line)[0], C.SCREEN_WIDTH - 40, line)

    def test_hole_description_says_you_cannot_tell(self) -> None:
        world, _, _, _ = _game()
        rs = world.run_state
        rs.run_map.layers[0][0].kind = NodeType.HOLE
        self.assertIn("No way to tell", describe_node(rs, 0, 3)[0])

    def test_rest_description_shows_the_heal(self) -> None:
        world, _, _, _ = _game()
        rs = world.run_state
        rs.run_map.layers[0][0].kind = NodeType.REST
        self.assertIn("fully", describe_node(rs, 0, C.ANCHOR_INTEGRITY_MAX)[1])
        self.assertIn(f"+{C.REST_LATE_HEAL}", describe_node(rs, 0, C.REST_LATE_HEAL)[1])


class TestSelection(unittest.TestCase):
    """A/D move the highlight among reachable nodes; ENTER commits to it."""

    def test_default_is_the_middle_lane_at_the_start(self) -> None:
        world, _, flow, _ = _game()
        self.assertEqual(main._selected_lane(world.run_state, flow), C.RUN_MAP_LANES // 2)

    def test_left_and_right_move_and_clamp(self) -> None:
        world, _, flow, _ = _game()
        rs = world.run_state
        main._on_map_key(pygame.K_a, rs, flow)
        self.assertEqual(main._selected_lane(rs, flow), 0)
        main._on_map_key(pygame.K_LEFT, rs, flow)
        self.assertEqual(main._selected_lane(rs, flow), 0)
        for _ in range(5):
            main._on_map_key(pygame.K_d, rs, flow)
        self.assertEqual(main._selected_lane(rs, flow), C.RUN_MAP_LANES - 1)

    def test_default_after_a_node_is_straight_ahead(self) -> None:
        game = _game()
        world, _, flow, _ = game
        main._on_map_key(pygame.K_RIGHT, world.run_state, flow)
        _enter(game)
        _finish_node(game)
        self.assertEqual(main._selected_lane(world.run_state, flow), 2)

    def test_enter_commits_the_highlighted_node_and_plays_it(self) -> None:
        game = _game()
        world, _, flow, _ = game
        main._on_map_key(pygame.K_LEFT, world.run_state, flow)
        _enter(game)
        self.assertEqual(world.run_state.path, [0])
        self.assertIs(flow.state, GameState.PLAYING)
        level_idx = world.run_state.current_node.level_idx
        self.assertEqual(flow.current_level_idx, level_idx)

    def test_a_hole_node_loads_an_anomaly_room(self) -> None:
        for seed in range(40):
            game = _game(seed)
            world, _, flow, _ = game
            rs = world.run_state
            _enter(game)
            _finish_node(game)
            holes = [l for l in rs.choices() if rs.run_map.node(1, l).kind is NodeType.HOLE]
            if holes:
                flow.map_lane = holes[0]
                _enter(game)
                self.assertTrue(world.anomaly_pending)
                return
        self.fail("no reachable hole at depth 2 in 40 seeds")

    def test_full_route_reaches_the_win_screen(self) -> None:
        game = _game(5)
        world, _, flow, _ = game
        while flow.state is not GameState.WIN:
            _enter(game)
            if flow.state is GameState.REST:
                _enter(game)
            elif flow.state is GameState.PLAYING:
                _finish_node(game)
        self.assertTrue(world.run_state.at_singularity)
        self.assertEqual(len(world.run_state.path), C.RUN_MAP_DEPTH)


class TestRest(unittest.TestCase):
    """Rest heals fully early, a little near the singularity, and never above max."""

    def test_heal_amounts(self) -> None:
        self.assertEqual(rest_heal_amount(0.0), C.ANCHOR_INTEGRITY_MAX)
        self.assertEqual(rest_heal_amount(C.REST_FULL_HEAL_MAX_PRESSURE), C.REST_LATE_HEAL)
        self.assertEqual(rest_heal_amount(1.0), C.REST_LATE_HEAL)

    def test_apply_rest_caps_at_max(self) -> None:
        world, _, _, _ = _game()
        world.player.anchor_integrity = 1
        self.assertEqual(apply_rest(world.player, 0.0), C.ANCHOR_INTEGRITY_MAX - 1)
        self.assertEqual(world.player.anchor_integrity, C.ANCHOR_INTEGRITY_MAX)
        self.assertEqual(apply_rest(world.player, 0.0), 0)

    def test_late_rest_heals_one(self) -> None:
        world, _, _, _ = _game()
        world.player.anchor_integrity = 1
        apply_rest(world.player, 1.0)
        self.assertEqual(world.player.anchor_integrity, 1 + C.REST_LATE_HEAL)

    def test_rest_node_heals_shows_screen_then_advances(self) -> None:
        game = _game()
        world, _, flow, _ = game
        rs = world.run_state
        rs.run_map.layers[0][1].kind = NodeType.REST
        world.player.anchor_integrity = 1
        stability = rs.fold_stability
        _enter(game)
        self.assertIs(flow.state, GameState.REST)
        self.assertEqual(world.player.anchor_integrity, C.ANCHOR_INTEGRITY_MAX)
        self.assertEqual(flow.rest_healed, C.ANCHOR_INTEGRITY_MAX - 1)
        _enter(game)
        self.assertIs(flow.state, GameState.NODE_MAP)
        self.assertEqual(rs.current_node_idx, 1)
        self.assertEqual(rs.fold_stability, stability)

    def test_rest_screen_draws(self) -> None:
        from src.rendering.screens import draw_rest_screen
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        draw_rest_screen(surf, _FONT, 2, 3, C.SCREEN_WIDTH, C.SCREEN_HEIGHT)
        draw_rest_screen(surf, _FONT, 0, 3, C.SCREEN_WIDTH, C.SCREEN_HEIGHT)


if __name__ == "__main__":
    unittest.main()
