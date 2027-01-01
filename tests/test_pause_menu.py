"""In-game menu (2027-01-01, approach E): the pause screen shows the whole build beside Resume / Quit."""
from __future__ import annotations

import os
import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.rendering import bonestell
from src.rendering.loader import load_font
from src.rendering import pause_screen
from src.rendering.pause_screen import build_plates, draw_menu_overlay, load_menu_fonts
from src.systems.events import EventBus
from src.systems.game_state import GameState
from src.systems.pause_menu import MENU_DISABLED, MENU_ITEMS, MenuAction, MenuCommand, PauseMenu
from src.systems.world import World
from tests.test_dev_keys import _REGISTRY, _game

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FONT, _SMALL = load_font(ROOT), load_font(ROOT, C.SMALL_FONT_SIZE)
_FONTS = load_menu_fonts(ROOT)


def _keys(game: tuple, *keys: int) -> bool:
    """Post key presses and run main's event handler once; returns its keep-running flag."""
    world, pres, flow, inputs = game
    pygame.event.clear()
    for key in keys:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))
    return main._handle_events(world, pres, flow, inputs, None, None, None, _REGISTRY)


class TestMenuLogic(unittest.TestCase):
    """Navigation and actions, with no pygame involved."""

    def test_opens_on_resume_and_remembers_the_screen(self) -> None:
        m = PauseMenu(selected=1)
        m.open(GameState.NODE_MAP)
        self.assertEqual((m.selected, m.resume_state), (0, GameState.NODE_MAP))

    def test_up_and_down_wrap(self) -> None:
        m = PauseMenu()
        m.press(MenuCommand.UP)
        self.assertEqual(MENU_ITEMS[m.selected], "QUIT")
        m.press(MenuCommand.DOWN)
        self.assertEqual(MENU_ITEMS[m.selected], "RESUME")

    def test_build_is_greyed_out_and_skipped(self) -> None:
        """BUILD stays in the list but can't be chosen yet (Matt, 2027-01-01)."""
        self.assertIn("BUILD", MENU_DISABLED)
        m = PauseMenu()
        m.press(MenuCommand.DOWN)
        self.assertEqual(MENU_ITEMS[m.selected], "QUIT")
        m.press(MenuCommand.UP)
        self.assertEqual(MENU_ITEMS[m.selected], "RESUME")

    def test_each_item_and_back(self) -> None:
        m = PauseMenu()
        self.assertIs(m.press(MenuCommand.SELECT), MenuAction.RESUME)
        m.press(MenuCommand.DOWN)
        self.assertIs(m.press(MenuCommand.SELECT), MenuAction.QUIT)
        self.assertIs(m.press(MenuCommand.BACK), MenuAction.RESUME)


class TestInGame(unittest.TestCase):
    """Esc opens it in play and on the star chart; the game is frozen and resumes cleanly."""

    def test_esc_pauses_play_and_esc_resumes(self) -> None:
        game = _game(False)
        flow = game[2]
        self.assertTrue(_keys(game, pygame.K_ESCAPE))
        self.assertIs(flow.state, GameState.PAUSED)
        flow.accumulator = 1.0                         # time passed while paused
        _keys(game, pygame.K_ESCAPE)
        self.assertIs(flow.state, GameState.PLAYING)
        self.assertEqual(flow.accumulator, 0.0)        # none of it becomes physics steps

    def test_play_keys_do_nothing_while_paused(self) -> None:
        game = _game(False)
        world, _, flow, inputs = game
        _keys(game, pygame.K_ESCAPE, pygame.K_r, pygame.K_e, pygame.K_SPACE)
        frame = inputs.take()
        self.assertFalse(frame.rotate_pressed or frame.dilate_pressed or frame.jump_pressed)

    def test_stale_presses_are_dropped_on_resume(self) -> None:
        game = _game(False)
        inputs = game[3]
        inputs.press_rotate()
        _keys(game, pygame.K_ESCAPE, pygame.K_ESCAPE)
        self.assertFalse(inputs.take().rotate_pressed)

    def test_star_chart_pauses_and_returns_to_the_chart(self) -> None:
        game = _game(False, GameState.NODE_MAP)
        _keys(game, pygame.K_ESCAPE)
        self.assertIs(game[2].pause.resume_state, GameState.NODE_MAP)
        _keys(game, pygame.K_RETURN)                   # Resume
        self.assertIs(game[2].state, GameState.NODE_MAP)

    def test_quit_quits_at_once(self) -> None:
        game = _game(False)
        self.assertFalse(_keys(game, pygame.K_ESCAPE, pygame.K_s, pygame.K_RETURN))

    def test_start_screen_keeps_esc_twice(self) -> None:
        game = _game(False, GameState.START)
        self.assertTrue(_keys(game, pygame.K_ESCAPE))
        self.assertIs(game[2].state, GameState.START)


def _world(item_count: int) -> World:
    """A fresh run owning the first `item_count` items (modifiers first, longest descriptions)."""
    w = World(_REGISTRY, EventBus())
    w.new_run(9)
    items = sorted(_REGISTRY.all_items(), key=lambda d: (d.tier != "modifier", -len(d.description)))
    w.run_state.owned_items = [{"id": d.id, "rank": 3} for d in items[:item_count]]
    return w


def _screen(w: World, selected: int = 0) -> tuple[pygame.Surface, int]:
    """The pause screen for a world, and the bottom of its last plate."""
    surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)
    label, plates = build_plates(w.run_state, _REGISTRY, main._node_map_info(w))
    return surf, draw_menu_overlay(surf, _FONTS, MENU_ITEMS, selected, label, plates, MENU_DISABLED)


class TestDrawing(unittest.TestCase):
    """Built to mockup E (docs/art/menu-directions/): menu words, cyan bar, outlined plates."""

    def _bar_colour_at(self, surf: pygame.Surface, index: int) -> tuple[int, ...]:
        x, dy, w, h = C.MENU_BAR
        y = C.MENU_FIRST_BASELINE + index * C.MENU_ITEM_STEP + dy + h // 2
        return tuple(surf.get_at((x + w // 2, y)))[:3]

    def test_cyan_bar_marks_only_the_chosen_item(self) -> None:
        surf, _ = _screen(_world(0), selected=2)
        self.assertEqual(self._bar_colour_at(surf, 2), bonestell.FOLD_EDGE)
        self.assertNotEqual(self._bar_colour_at(surf, 0), bonestell.FOLD_EDGE)

    def test_full_build_fits_the_frame(self) -> None:
        for n in (0, 3, 9):
            with self.subTest(items=n):
                _, bottom = _screen(_world(n))
                self.assertLessEqual(bottom, C.SCREEN_HEIGHT - 40)

    def test_full_build_keeps_the_mockup_spacing(self) -> None:
        """Eleven plates (2 abilities, 6 modifiers, 3 artifacts) still fit at the mockup's gaps."""
        _, bottom = _screen(_world(9))
        (w, h), (_, gap) = C.PLATE_SIZE, C.PLATE_GAP
        self.assertEqual(bottom, C.PLATE_TOP + 6 * h + 5 * gap)

    def test_plates_in_order_with_true_costs_and_ranks(self) -> None:
        w = _world(9)
        info = main._node_map_info(w)
        label, plates = build_plates(w.run_state, _REGISTRY, info)
        self.assertEqual(label, f"YOUR RUN · {C.MODIFIER_CAP} OF {C.MODIFIER_CAP} MODIFIERS")
        self.assertEqual([p.name for p in plates[:2]], ["Time Dilation", "Rotate gravity"])
        self.assertIn(f"{info.dilation_cost:.0f}", plates[0].line)
        self.assertTrue(all(p.rank == 3 for p in plates[2:8]))
        self.assertTrue(all(p.rank == 0 for p in plates[8:]))

    def test_every_summary_fits_its_plate_uncut(self) -> None:
        width = C.PLATE_SIZE[0] - 2 * C.PLATE_LINE_AT[0]
        for d in _REGISTRY.all_items():
            with self.subTest(item=d.id):
                self.assertTrue(d.summary)
                self.assertEqual(pause_screen._fit(_FONTS.line, d.summary, width), d.summary)
                self.assertLessEqual(_FONTS.name.size(d.name)[0], C.PLATE_SIZE[0] - C.PLATE_NAME_AT[0] - 100)

    def test_long_text_is_cut_with_an_ellipsis(self) -> None:
        self.assertTrue(pause_screen._fit(_FONTS.line, "word " * 50, 200).endswith("…"))

    def test_no_amber_in_the_menu(self) -> None:
        """Art Bible: warm colours mean threat; the menu is not a threat."""
        surf, _ = _screen(_world(9))
        for y in range(0, C.SCREEN_HEIGHT, 6):
            for x in range(0, C.SCREEN_WIDTH, 6):
                r, g, b = tuple(surf.get_at((x, y)))[:3]
                self.assertFalse(r > 120 and r - b > 60, (x, y))

    def test_save_screenshots_over_the_star_chart(self) -> None:
        """docs/playtest/screens/menu.png (3 items) and menu_full_build.png (9), drained frame included."""
        game = _game(False, GameState.NODE_MAP)
        world, _, flow, _ = game
        world.new_run(3)
        items = sorted(_REGISTRY.all_items(), key=lambda d: (d.tier != "modifier", -len(d.description)))
        for name, n in (("menu.png", 3), ("menu_full_build.png", 9)):
            world.run_state.owned_items = [{"id": d.id, "rank": 2} for d in items[:n]]
            flow.state = GameState.NODE_MAP
            _keys(game, pygame.K_ESCAPE)
            surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
            gfx = main.Gfx(screen=surf, font=_FONT, background=None, small_font=_SMALL, menu_fonts=_FONTS,
                           surfaces={"pause": pygame.Surface(surf.get_size(), pygame.SRCALPHA)})
            main._draw_menu_screen(surf, gfx, world, flow, None, _REGISTRY, False)
            surf.blit(main._drained(surf), (0, 0))
            surf.blit(main._draw_pause(gfx, world, flow, _REGISTRY), (0, 0))
            pygame.image.save(surf, os.path.join(ROOT, "docs", "playtest", "screens", name))


if __name__ == "__main__":
    unittest.main()
