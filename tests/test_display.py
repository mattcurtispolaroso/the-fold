"""Display scaling: the 800×600 frame fits any window, letterboxed to 4:3, and F11 / Alt+Enter toggle fullscreen."""
from __future__ import annotations

import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.rendering.display import Display, desktop_size, gl_viewport, letterbox, starting_window_size
from src.systems.game_state import GameState
from tests.test_dev_keys import _REGISTRY, _game

LOGICAL = (C.SCREEN_WIDTH, C.SCREEN_HEIGHT)


class TestLetterbox(unittest.TestCase):
    """The frame fills as much of the window as it can without changing shape."""

    def test_native_size_is_exact(self) -> None:
        self.assertEqual(tuple(letterbox(LOGICAL, LOGICAL)), (0, 0, 800, 600))

    def test_wide_window_gets_bars_left_and_right(self) -> None:
        r = letterbox((1400, 700), LOGICAL)
        self.assertEqual((r.height, r.y), (700, 0))
        self.assertEqual(r.x, (1400 - r.width) // 2)

    def test_tall_window_gets_bars_top_and_bottom(self) -> None:
        r = letterbox((1000, 1000), LOGICAL)
        self.assertEqual((r.width, r.x, r.height, r.y), (1000, 0, 750, 125))

    def test_shape_is_always_four_by_three(self) -> None:
        for window in ((1728, 1084), (1496, 935), (1024, 768), (3000, 1000), (640, 2000)):
            r = letterbox(window, LOGICAL)
            self.assertLessEqual(abs(r.width * 3 - r.height * 4), 4, window)
            self.assertTrue(pygame.Rect(0, 0, *window).contains(r), window)

    def test_degenerate_window_is_safe(self) -> None:
        self.assertGreater(letterbox((0, 0), LOGICAL).width, 0)

    def test_gl_viewport_counts_from_the_bottom(self) -> None:
        self.assertEqual(gl_viewport(pygame.Rect(0, 100, 1000, 750), (1000, 1000)), (0, 150, 1000, 750))


class TestStartingSize(unittest.TestCase):
    """The window opens as big as the desktop comfortably allows, in 0.25 steps, never below 1×."""

    def test_common_desktops(self) -> None:
        cases = {(1440, 900): (1000, 750), (1920, 1080): (1200, 900), (2560, 1440): (1600, 1200),
                 (1280, 720): (800, 600), (640, 480): (800, 600)}
        for desktop, expected in cases.items():
            self.assertEqual(starting_window_size(desktop, LOGICAL), expected, desktop)

    def test_desktop_size_always_positive(self) -> None:
        w, h = desktop_size(LOGICAL)
        self.assertGreater(min(w, h), 0)


class TestSoftwarePresent(unittest.TestCase):
    """The software frame lands inside the letterbox with bars around it."""

    def test_scaled_with_bars(self) -> None:
        display = Display(LOGICAL)
        display.on_resize((1400, 700))
        display.frame.fill((200, 30, 30))
        window = pygame.Surface((1400, 700))
        window.fill((255, 255, 255))
        display.present_software(window)
        self.assertEqual(tuple(window.get_at((10, 350)))[:3], C.DISPLAY_BAR_COLOR)
        self.assertEqual(tuple(window.get_at((700, 350)))[:3], (200, 30, 30))

    def test_native_is_a_plain_copy(self) -> None:
        display = Display(LOGICAL)
        display.on_resize(LOGICAL)
        display.frame.fill((10, 20, 30))
        window = pygame.Surface(LOGICAL)
        display.present_software(window)
        self.assertEqual(tuple(window.get_at((0, 0)))[:3], (10, 20, 30))

    def test_frame_has_no_alpha_channel(self) -> None:
        """Translucent sprites blend onto it (they drew black boxes on macOS before)."""
        display = Display(LOGICAL)
        display.frame.fill((255, 255, 255))
        sprite = pygame.Surface((20, 20), pygame.SRCALPHA)
        sprite.fill((0, 0, 0, 0))
        display.frame.blit(sprite, (0, 0))
        self.assertEqual(display.frame.get_bitsize(), 24)
        self.assertEqual(tuple(display.frame.get_at((5, 5)))[:3], (255, 255, 255))


class _FakeDisplay:
    """Records what main's event handler asks of the display."""

    def __init__(self) -> None:
        """No calls yet."""
        self.resized = 0
        self.toggled = 0

    def on_resize(self) -> None:
        """Count a resize."""
        self.resized += 1

    def toggle_fullscreen(self) -> None:
        """Count a toggle."""
        self.toggled += 1


class TestEvents(unittest.TestCase):
    """main routes resizes and the fullscreen keys to the display, on any screen."""

    def _run(self, state: GameState, *events: pygame.event.Event) -> tuple:
        """Post events, run main's handler once, return (fake display, flow)."""
        world, pres, flow, inputs = _game(False, state)
        display = _FakeDisplay()
        pygame.event.clear()
        for ev in events:
            pygame.event.post(ev)
        main._handle_events(world, pres, flow, inputs, None, None, None, _REGISTRY, display)
        return display, flow

    def test_resize_refits(self) -> None:
        display, _ = self._run(GameState.PLAYING, pygame.event.Event(pygame.VIDEORESIZE, w=1000, h=700,
                                                                       size=(1000, 700)))
        self.assertEqual(display.resized, 1)

    def test_f11_toggles_fullscreen(self) -> None:
        display, _ = self._run(GameState.PLAYING, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11, mod=0,
                                                                       unicode=""))
        self.assertEqual(display.toggled, 1)

    def test_alt_enter_toggles_and_is_not_a_plain_enter(self) -> None:
        display, flow = self._run(GameState.START, pygame.event.Event(
            pygame.KEYDOWN, key=pygame.K_RETURN, mod=pygame.KMOD_LALT, unicode=""))
        self.assertEqual(display.toggled, 1)
        self.assertIs(flow.state, GameState.START)

    def test_plain_enter_still_starts_the_run(self) -> None:
        display, flow = self._run(GameState.START, pygame.event.Event(
            pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
        self.assertEqual(display.toggled, 0)
        self.assertIsNot(flow.state, GameState.START)


if __name__ == "__main__":
    unittest.main()
