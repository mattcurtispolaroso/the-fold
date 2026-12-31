"""Room turn (V-key prototype): the room rotates on screen, the background and HUD do not."""
from __future__ import annotations

import math
import os
import unittest
from collections import defaultdict
from unittest import mock

os.environ.setdefault("FOLD_RENDERER", "software")

import pygame

import constants as C
import main
from src.physics import GRAVITY_DOWN, GRAVITY_LEFT, GRAVITY_RIGHT, GRAVITY_UP, rotate_gravity_ccw
from src.rendering.camera import Camera
from src.rendering.room_view import RoomView, turn
from src.systems.input_frame import InputBuffer

ALL_GRAVITIES = (GRAVITY_DOWN, GRAVITY_RIGHT, GRAVITY_UP, GRAVITY_LEFT)
DT = 1.0 / 60.0


def _settle(view: RoomView) -> None:
    """Run a turn to its end."""
    for _ in range(60):
        view.update(DT)


def _camera(turns: bool, x: float = 1000.0, y: float = 1000.0) -> Camera:
    """A camera resting on a player in a big room."""
    cam = Camera(800, 600)
    cam.set_bounds(4000, 4000)
    cam.x, cam.y = x, y
    cam.set_room_turns(turns)
    return cam


class TestRoomView(unittest.TestCase):
    """Angles, easing and controls."""

    def test_gravity_ends_up_pointing_down_the_screen(self) -> None:
        """For every gravity, both snapped and eased."""
        for g in ALL_GRAVITIES:
            for eased in (False, True):
                with self.subTest(gravity=g, eased=eased):
                    view = RoomView(enabled=True)
                    if eased:
                        view.turn_to(g)
                        _settle(view)
                    else:
                        view.snap(g)
                    x, y = turn(*g, view.cos_sin)
                    self.assertAlmostEqual(x, 0.0, places=6)
                    self.assertAlmostEqual(y, 1.0, places=6)

    def test_right_key_moves_right_on_screen(self) -> None:
        """world_axes gives the world direction that looks like the pressed one."""
        for g in ALL_GRAVITIES:
            for press in (-1, 1):
                with self.subTest(gravity=g, press=press):
                    view = RoomView(enabled=True)
                    view.snap(g)
                    move = view.world_axes(press)
                    self.assertEqual(move[0] * g[0] + move[1] * g[1], 0)   # along the floor
                    x, y = turn(*move, view.cos_sin)
                    self.assertAlmostEqual(x, press, places=6)
                    self.assertAlmostEqual(y, 0.0, places=6)

    def test_pressing_r_always_turns_the_same_way(self) -> None:
        """Four quarter turns in one direction, even when tapped mid-turn."""
        for steps_between in (60, 4):
            with self.subTest(steps_between=steps_between):
                view, g, last = RoomView(enabled=True), GRAVITY_DOWN, 0.0
                for _ in range(4):
                    g = rotate_gravity_ccw(g)
                    view.turn_to(g)
                    for _ in range(steps_between):
                        view.update(DT)
                        self.assertGreaterEqual(view.angle, last - 1e-9)
                        last = view.angle

    def test_instant_turn_has_no_animation(self) -> None:
        """Reduced-effects mode cuts straight to the new angle."""
        view = RoomView(enabled=True)
        view.turn_to(GRAVITY_RIGHT, instant=True)
        self.assertAlmostEqual(view.angle, math.pi / 2)

    def test_disabled_never_turns(self) -> None:
        """Turning the player leaves the room exactly level."""
        view = RoomView(enabled=False)
        for g in ALL_GRAVITIES:
            view.turn_to(g)
            _settle(view)
            self.assertEqual(view.cos_sin, (1.0, 0.0))

    def test_turn_finishes_before_the_next_is_allowed(self) -> None:
        """Otherwise fast taps would pile up."""
        self.assertLess(C.ROOM_TURN_DURATION, C.ROTATION_COOLDOWN)


class TestCameraWithRoomTurn(unittest.TestCase):
    """Background, bounds and the untouched default."""

    def test_background_does_not_move_during_a_turn(self) -> None:
        """Player and camera at rest: only the room rotates."""
        cam = _camera(True)
        before = cam.backdrop_offset
        cam.view.turn_to(GRAVITY_RIGHT)
        for _ in range(40):
            cam.update(1000.0, 1000.0, DT)
            self.assertAlmostEqual(cam.backdrop_offset[0], before[0], places=6)
            self.assertAlmostEqual(cam.backdrop_offset[1], before[1], places=6)

    def test_background_scrolls_sideways_when_walking_on_a_wall(self) -> None:
        """Walking looks horizontal, so the background must scroll horizontally."""
        cam = _camera(True)
        cam.view.snap(GRAVITY_RIGHT)
        before, y = cam.backdrop_offset, 1000.0
        for _ in range(120):
            y -= 5.0                       # world up = right on screen
            cam.update(1000.0, y, DT)
        self.assertLess(cam.backdrop_offset[0], before[0] - 200)
        self.assertAlmostEqual(cam.backdrop_offset[1], before[1], delta=1.0)

    def test_fixed_room_mode_is_unchanged(self) -> None:
        """With the room fixed, the background uses the plain camera offset."""
        cam = _camera(False)
        for i in range(60):
            cam.on_gravity_rotate()
            cam.view.turn_to(ALL_GRAVITIES[i % 4])
            cam.update(1000.0 + 7 * i, 1000.0 - 3 * i, DT)
            self.assertEqual(cam.backdrop_offset, cam.offset)

    def test_player_stands_clear_of_the_hud(self) -> None:
        """Standing on any edge of a room, the feet are at least 80 px above the screen bottom."""
        spots = {GRAVITY_RIGHT: (1132, 450), GRAVITY_UP: (600, 48), GRAVITY_LEFT: (48, 450)}
        for g, (px, py) in spots.items():
            with self.subTest(gravity=g):
                cam = _camera(True, 600, 450)
                cam.set_bounds(1200, 900)
                cam.view.snap(g)
                for _ in range(240):
                    cam.update(px, py, DT)
                ox, oy = cam.offset
                feet = cam.view.point(px + g[0] * 48 + ox, py + g[1] * 48 + oy, (800, 600))
                self.assertLess(feet[1], 600 - 79)
                self.assertGreater(feet[1], 300)


class TestRoomTurnInMain(unittest.TestCase):
    """Keys."""

    def test_held_keys_follow_the_screen(self) -> None:
        """D on a wall moves along the wall; W is only a jump key."""
        view = RoomView(enabled=True)
        view.snap(GRAVITY_RIGHT)
        self.assertEqual(main._held_axes(defaultdict(bool, {pygame.K_d: True}), view), (0, -1))
        self.assertEqual(main._held_axes(defaultdict(bool, {pygame.K_w: True}), view), (0, 0))
        view.set_enabled(False)
        self.assertEqual(main._held_axes(defaultdict(bool, {pygame.K_d: True}), view), (1, 0))
        self.assertEqual(main._held_axes(defaultdict(bool, {pygame.K_w: True}), view), (0, -1))

    def test_v_toggles_and_says_so(self) -> None:
        """V works without the debug overlay and shows a message."""
        pres, flow = mock.Mock(camera=Camera(800, 600)), main.Flow(state=main.GameState.PLAYING)
        args = (mock.Mock(), pres, flow, InputBuffer(), None, None)
        self.assertTrue(pres.camera.view.enabled)   # on by default
        main._on_playing_key(pygame.K_v, *args)
        self.assertFalse(pres.camera.view.enabled)
        self.assertIn("PLAYER", flow.toast)
        self.assertGreater(flow.toast_timer, 0.0)
        main._on_playing_key(pygame.K_v, *args)
        self.assertTrue(pres.camera.view.enabled)
        self.assertIn("ROOM", flow.toast)


class TestShaderTurn(unittest.TestCase):
    """The GPU turns geometry the same way RoomView.point does."""

    def test_rect_lands_where_point_says(self) -> None:
        """Draw a small rect off-centre, turn the room, find its pixels."""
        try:
            import moderngl
            ctx = moderngl.create_standalone_context()
        except Exception:
            self.skipTest("No GPU available")
        import numpy as np

        from src.rendering.gpu.atlas import RuntimeAtlas
        from src.rendering.gpu.sprite_batch import SpriteBatch
        size = (200, 100)
        batch = SpriteBatch(ctx, RuntimeAtlas(ctx, {}), size)
        fbo = ctx.simple_framebuffer(size, components=4)
        view = RoomView(enabled=True)
        for g in ALL_GRAVITIES:
            with self.subTest(gravity=g):
                view.snap(g)
                fbo.use()
                fbo.clear()
                batch.set_view(view.cos_sin)
                batch.begin()
                batch.draw_rect(116, 66, 8, 8, (1.0, 1.0, 1.0, 1.0))
                batch.flush()
                px = np.frombuffer(fbo.read(components=4), dtype=np.uint8).reshape(size[1], size[0], 4)
                ys, xs = np.nonzero(px[::-1, :, 0] > 128)
                want = view.point(120, 70, size)
                self.assertAlmostEqual(xs.mean() + 0.5, want[0], delta=1.0)
                self.assertAlmostEqual(ys.mean() + 0.5, want[1], delta=1.0)


if __name__ == "__main__":
    unittest.main()
