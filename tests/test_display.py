"""Display scaling: the 1920×1080 frame fits any window, letterboxed to 16:9, and F11 / Alt+Enter toggle fullscreen."""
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
        self.assertEqual(tuple(letterbox(LOGICAL, LOGICAL)), (0, 0, 1920, 1080))

    def test_wide_window_gets_bars_left_and_right(self) -> None:
        r = letterbox((2560, 1080), LOGICAL)
        self.assertEqual((r.width, r.height, r.x, r.y), (1920, 1080, 320, 0))

    def test_mac_screen_gets_thin_bars_top_and_bottom(self) -> None:
        """16:10 (1728×1117, a 16-inch MacBook) keeps the full width."""
        r = letterbox((1728, 1117), LOGICAL)
        self.assertEqual((r.width, r.x, r.height, r.y), (1728, 0, 972, 72))

    def test_shape_is_always_sixteen_by_nine(self) -> None:
        for window in ((1728, 1084), (1496, 935), (1024, 768), (3000, 1000), (640, 2000)):
            r = letterbox(window, LOGICAL)
            self.assertLessEqual(abs(r.width * 9 - r.height * 16), 16, window)
            self.assertTrue(pygame.Rect(0, 0, *window).contains(r), window)

    def test_degenerate_window_is_safe(self) -> None:
        self.assertGreater(letterbox((0, 0), LOGICAL).width, 0)

    def test_gl_viewport_counts_from_the_bottom(self) -> None:
        self.assertEqual(gl_viewport(pygame.Rect(0, 100, 1000, 750), (1000, 1000)), (0, 150, 1000, 750))


class TestStartingSize(unittest.TestCase):
    """The window opens as big as the desktop comfortably allows, in 1/8 steps, never below half size."""

    def test_common_desktops(self) -> None:
        cases = {(1440, 900): (1200, 675), (1920, 1080): (1440, 810), (2560, 1440): (2160, 1215),
                 (1728, 1117): (1440, 810), (640, 480): (960, 540)}
        for desktop, expected in cases.items():
            self.assertEqual(starting_window_size(desktop, LOGICAL), expected, desktop)

    def test_desktop_size_always_positive(self) -> None:
        w, h = desktop_size(LOGICAL)
        self.assertGreater(min(w, h), 0)


class TestSoftwarePresent(unittest.TestCase):
    """The software frame lands inside the letterbox with bars around it."""

    def test_scaled_with_bars(self) -> None:
        display = Display(LOGICAL)
        display.on_resize((2560, 1080))
        display.frame.fill((200, 30, 30))
        window = pygame.Surface((2560, 1080))
        window.fill((255, 255, 255))
        display.present_software(window)
        self.assertEqual(tuple(window.get_at((10, 540)))[:3], C.DISPLAY_BAR_COLOR)
        self.assertEqual(tuple(window.get_at((1280, 540)))[:3], (200, 30, 30))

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


class TestNarrowRooms(unittest.TestCase):
    """Puzzle rooms (1600 wide) sit centred in the 2133-wide view, with hull past their walls."""

    def test_camera_centres_a_room_narrower_than_the_view(self) -> None:
        from src.rendering.camera import Camera
        cam = Camera(C.VIEW_WIDTH, C.VIEW_HEIGHT)
        cam.set_bounds(1600, 1200)
        for x in (100.0, 800.0, 1500.0):
            cam.x, cam.y = x, 600.0
            cam.update(x, 600.0, 1 / 60)
            self.assertAlmostEqual(cam.x, 800.0)

    def test_outside_is_drawn_as_hull_and_never_collides(self) -> None:
        from src.levels.level_renderer import LevelRenderer
        level = LevelRenderer()
        level.load("levels/anomaly_07.json")
        surf = pygame.Surface((C.VIEW_WIDTH, C.VIEW_HEIGHT))
        level.draw(surf, (266.0, 0.0))          # room centred: 266 units of outside each side
        self.assertEqual(tuple(surf.get_at((100, 600)))[:3], C.OUT_OF_BOUNDS_COLOR)
        self.assertEqual(tuple(surf.get_at((C.VIEW_WIDTH - 100, 600)))[:3], C.OUT_OF_BOUNDS_COLOR)
        self.assertFalse(any(r in level.collision_rects() for r in level.outside()))
