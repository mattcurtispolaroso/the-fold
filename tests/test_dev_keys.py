"""Playtest build Task 1: developer keys off in the built app; Esc needs two presses."""
from __future__ import annotations

import os
import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.physics import feel_presets
from src.rendering.camera import Camera
from src.rendering.gpu.debug_overlay import REDUCED_EFFECTS_KEY
from src.rendering.gpu.feel import Feel
from src.rendering.interpolation import RenderInterpolator
from src.rendering.vfx import ParticlePool
from src.systems.dev_keys import dev_keys_enabled, esc_should_quit
from src.systems.events import EventBus
from src.systems.game_state import GameState
from src.systems.input_frame import InputBuffer
from src.systems.items.offers import generate_offers
from src.systems.world import World

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Log:
    """Silent logger."""

    def log_event(self, *_: object, **__: object) -> None:
        """Discard."""

    def log_warning(self, *_: object, **__: object) -> None:
        """Discard."""


class _Post:
    """Records post-pass toggles."""

    def __init__(self) -> None:
        self.toggled: list[str] = []

    def toggle(self, name: str) -> bool:
        """Record and pretend to toggle."""
        self.toggled.append(name)
        return True


_REGISTRY = main.load_item_registry(ROOT, _Log())
_ANIMATOR = main.PlayerAnimator()


def _game(dev_keys: bool, state: GameState = GameState.PLAYING) -> tuple:
    """World, presentation, flow and inputs, playing level 1 in a fresh run."""
    world = World(_REGISTRY, EventBus())
    camera = Camera(main.WIDTH, main.HEIGHT)
    pres = main.Presentation(camera=camera, feel=Feel(camera), particles=ParticlePool(),
                             animator=_ANIMATOR, interp=RenderInterpolator(), logger=_Log())
    world.new_run(3)
    world.load_level(main.LEVELS[0], announce=False)
    return world, pres, main.Flow(state=state, dev_keys=dev_keys), InputBuffer()


def _press(game: tuple, key: int, post: object = None) -> None:
    """One key press while playing."""
    world, pres, flow, inputs = game
    main._on_playing_key(key, world, pres, flow, inputs, post, _REGISTRY)


def _events(game: tuple, *keys: int) -> bool:
    """Post key presses and run main's event handler once; returns its keep-running flag."""
    world, pres, flow, inputs = game
    pygame.event.clear()
    for key in keys:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))
    return main._handle_events(world, pres, flow, inputs, None, None, None, _REGISTRY)


class TestSwitch(unittest.TestCase):
    """On from source, off when built, FOLD_DEV_KEYS overrides both ways."""

    def test_defaults(self) -> None:
        self.assertTrue(dev_keys_enabled(False, {}))
        self.assertFalse(dev_keys_enabled(True, {}))

    def test_override_on_and_off(self) -> None:
        self.assertTrue(dev_keys_enabled(True, {C.DEV_KEYS_ENV_VAR: "1"}))
        self.assertFalse(dev_keys_enabled(False, {C.DEV_KEYS_ENV_VAR: "0"}))

    def test_unknown_override_is_ignored(self) -> None:
        self.assertFalse(dev_keys_enabled(True, {C.DEV_KEYS_ENV_VAR: "maybe"}))


class TestDevKeys(unittest.TestCase):
    """Each developer key works with the switch on and does nothing with it off."""

    def test_tab_skips_level_only_when_on(self) -> None:
        for on in (True, False):
            game = _game(on)
            _press(game, pygame.K_TAB)
            self.assertEqual(game[2].current_level_idx, 1 if on else 0)

    def test_f3_overlay_only_when_on(self) -> None:
        for on in (True, False):
            game = _game(on)
            _press(game, pygame.K_F3)
            self.assertEqual(game[2].debug_draw, on)

    def test_j_and_v_switches_are_gone(self) -> None:
        """Glide and the room turn are locked (Matt, 2026-12-31): J and V do nothing, even for developers."""
        game = _game(True)
        before = (feel_presets.active(), game[1].camera.view.enabled)
        _press(game, pygame.K_j)
        _press(game, pygame.K_v)
        self.assertEqual((feel_presets.active(), game[1].camera.view.enabled), before)
        self.assertTrue(game[1].camera.view.enabled)

    def test_f_items_only_when_on(self) -> None:
        for on in (True, False):
            game = _game(on)
            _press(game, pygame.K_f)
            self.assertEqual(bool(game[0].run_state.owned_items), on)

    def test_number_toggles_only_when_on(self) -> None:
        for on in (True, False):
            game = _game(on)
            game[2].debug_draw = True   # even with the overlay somehow open
            post = _Post()
            _press(game, pygame.K_1, post)
            reduced = game[1].feel.reduced_effects
            _press(game, REDUCED_EFFECTS_KEY, post)
            self.assertEqual(bool(post.toggled), on)
            self.assertEqual(game[1].feel.reduced_effects != reduced, on)

    def test_gameplay_keys_always_work(self) -> None:
        game = _game(False)
        for key in (pygame.K_r, pygame.K_e, pygame.K_SPACE):
            _press(game, key)
        frame = game[3].take()
        self.assertTrue(frame.rotate_pressed and frame.dilate_pressed and frame.jump_pressed)

    def test_reward_keys_work_with_dev_keys_off(self) -> None:
        game = _game(False, GameState.REWARD)
        world, _, flow, _ = game
        world.run_state.choose(world.run_state.choices()[0])
        flow.reward_offers = generate_offers(_REGISTRY, [], world.run_state.run_seed, 0, 0)
        flow.pending_node_advance = True
        _events(game, pygame.K_1)
        self.assertIs(flow.state, GameState.NODE_MAP)
        self.assertEqual(len(world.run_state.owned_items), 1)


class TestEscape(unittest.TestCase):
    """Outside play and the star chart (where Esc opens the in-game menu), Esc quits at once with
    developer keys; otherwise it needs a second press in the window."""

    def test_rule(self) -> None:
        self.assertTrue(esc_should_quit(True, 0.0))
        self.assertFalse(esc_should_quit(False, 0.0))
        self.assertTrue(esc_should_quit(False, 1.0))

    def test_dev_keys_on_quits_immediately(self) -> None:
        self.assertFalse(_events(_game(True, GameState.START), pygame.K_ESCAPE))

    def test_dev_keys_off_needs_two_presses(self) -> None:
        game = _game(False, GameState.START)
        self.assertTrue(_events(game, pygame.K_ESCAPE))
        self.assertEqual(game[2].toast, C.ESC_CONFIRM_TEXT)
        self.assertFalse(_events(game, pygame.K_ESCAPE))

    def test_window_expires(self) -> None:
        game = _game(False, GameState.START)
        _events(game, pygame.K_ESCAPE)
        main._tick_ui_timers(game[2], C.ESC_CONFIRM_WINDOW + 0.1)
        self.assertTrue(_events(game, pygame.K_ESCAPE))

    def test_applies_on_every_screen(self) -> None:
        for state in (GameState.START, GameState.REWARD, GameState.REST, GameState.DEAD, GameState.WIN):
            game = _game(False, state)
            self.assertTrue(_events(game, pygame.K_ESCAPE), state)
            self.assertFalse(_events(game, pygame.K_ESCAPE), state)

    def test_window_close_still_quits_at_once(self) -> None:
        game = _game(False)
        pygame.event.clear()
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        world, pres, flow, inputs = game
        self.assertFalse(main._handle_events(world, pres, flow, inputs, None, None, None, _REGISTRY))

    def test_toast_draws_on_menu_screens(self) -> None:
        game = _game(False, GameState.START)
        _events(game, pygame.K_ESCAPE)
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        gfx = main.Gfx(screen=surf, font=main.load_font(ROOT), background=None, surfaces={})
        main._draw_menu_screen(surf, gfx, game[0], game[2], None, _REGISTRY, False)
        x = C.SCREEN_WIDTH // 2
        column = {tuple(surf.get_at((x, y)))[:3] for y in range(0, 120)}
        self.assertIn((255, 220, 120), column)


if __name__ == "__main__":
    unittest.main()
