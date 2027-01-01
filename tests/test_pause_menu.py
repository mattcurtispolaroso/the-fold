"""In-game menu (2027-01-01): Resume / Build / Quit, opened with Esc in play and on the star chart."""
from __future__ import annotations

import os
import unittest

import tests.conftest  # noqa: F401

import pygame

import constants as C
import main
from src.rendering import bonestell
from src.rendering.loader import load_font
from src.rendering.pause_screen import draw_build_screen, draw_menu_overlay
from src.systems.events import EventBus
from src.systems.game_state import GameState
from src.systems.pause_menu import MENU_ITEMS, MenuAction, MenuCommand, MenuPage, PauseMenu
from src.systems.world import World
from tests.test_dev_keys import _REGISTRY, _game

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FONT, _SMALL = load_font(ROOT), load_font(ROOT, C.SMALL_FONT_SIZE)
_TITLE = load_font(ROOT, C.TITLE_FONT_SIZE)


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
        m = PauseMenu(selected=2)
        m.open(GameState.NODE_MAP)
        self.assertEqual((m.page, m.selected, m.resume_state), (MenuPage.MAIN, 0, GameState.NODE_MAP))

    def test_up_and_down_wrap(self) -> None:
        m = PauseMenu()
        m.press(MenuCommand.UP)
        self.assertEqual(MENU_ITEMS[m.selected], "QUIT")
        m.press(MenuCommand.DOWN)
        self.assertEqual(MENU_ITEMS[m.selected], "RESUME")

    def test_each_item(self) -> None:
        m = PauseMenu()
        self.assertIs(m.press(MenuCommand.SELECT), MenuAction.RESUME)
        m.press(MenuCommand.DOWN)
        self.assertIs(m.press(MenuCommand.SELECT), MenuAction.NONE)
        self.assertIs(m.page, MenuPage.BUILD)
        m.press(MenuCommand.BACK)
        m.press(MenuCommand.DOWN)
        self.assertIs(m.press(MenuCommand.SELECT), MenuAction.QUIT)

    def test_back_leaves_the_build_page_then_resumes(self) -> None:
        m = PauseMenu(page=MenuPage.BUILD)
        self.assertIs(m.press(MenuCommand.BACK), MenuAction.NONE)
        self.assertIs(m.page, MenuPage.MAIN)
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

    def test_build_page_and_back(self) -> None:
        game = _game(False)
        _keys(game, pygame.K_ESCAPE, pygame.K_s, pygame.K_RETURN)
        self.assertIs(game[2].pause.page, MenuPage.BUILD)
        _keys(game, pygame.K_ESCAPE)
        self.assertIs(game[2].state, GameState.PAUSED)
        self.assertIs(game[2].pause.page, MenuPage.MAIN)

    def test_quit_quits_at_once(self) -> None:
        game = _game(False)
        self.assertFalse(_keys(game, pygame.K_ESCAPE, pygame.K_UP, pygame.K_RETURN))

    def test_start_screen_keeps_esc_twice(self) -> None:
        game = _game(False, GameState.START)
        self.assertTrue(_keys(game, pygame.K_ESCAPE))
        self.assertIs(game[2].state, GameState.START)


class TestDrawing(unittest.TestCase):
    """Title-card menu and blueprint build sheet, per the Art Bible."""

    def _menu(self, selected: int) -> pygame.Surface:
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)
        draw_menu_overlay(surf, _TITLE, _FONT, _SMALL, MENU_ITEMS, selected)
        return surf

    def _bar_colour_at(self, surf: pygame.Surface, index: int) -> tuple[int, ...]:
        bar_w, bar_h = C.MENU_BAR_SIZE
        x = C.MENU_LEFT - C.MENU_BAR_GAP - bar_w // 2
        y = C.MENU_FIRST_ITEM_Y + index * C.MENU_ITEM_STEP + _FONT.get_height() // 2
        return tuple(surf.get_at((x, y)))[:3]

    def test_cyan_bar_marks_only_the_chosen_item(self) -> None:
        surf = self._menu(1)
        self.assertEqual(self._bar_colour_at(surf, 1), bonestell.FOLD_EDGE)
        self.assertNotEqual(self._bar_colour_at(surf, 0), bonestell.FOLD_EDGE)

    def test_no_amber_in_the_menu(self) -> None:
        """Art Bible: warm colours mean threat; the menu is not a threat."""
        surf = self._menu(0)
        for y in range(0, C.SCREEN_HEIGHT, 6):
            for x in range(0, C.SCREEN_WIDTH, 6):
                r, g, b = tuple(surf.get_at((x, y)))[:3]
                self.assertFalse(r > 120 and r - b > 60, (x, y))

    def test_full_build_fits_the_sheet(self) -> None:
        w = World(_REGISTRY, EventBus())
        w.new_run(9)
        items = sorted(_REGISTRY.all_items(), key=lambda d: (d.tier != "modifier", -len(d.description)))
        w.run_state.owned_items = [{"id": d.id, "rank": 3} for d in items[:9]]
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        bottom = draw_build_screen(surf, _TITLE, _FONT, _SMALL, w.run_state, _REGISTRY, main._node_map_info(w))
        self.assertLessEqual(bottom, pygame.Rect(C.BUILD_SHEET_RECT).bottom)
        pygame.image.save(surf, os.path.join(ROOT, "docs", "playtest", "screens", "build_screen.png"))

    def test_menu_over_the_star_chart_draws(self) -> None:
        game = _game(False, GameState.NODE_MAP)
        world, _, flow, _ = game
        world.new_run(3)
        _keys(game, pygame.K_ESCAPE)
        surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        gfx = main.Gfx(screen=surf, font=_FONT, background=None, small_font=_SMALL, title_font=_TITLE,
                       surfaces={"pause": pygame.Surface(surf.get_size(), pygame.SRCALPHA)})
        main._draw_menu_screen(surf, gfx, world, flow, None, _REGISTRY, False)
        surf.blit(main._draw_pause(gfx, world, flow, _REGISTRY), (0, 0))
        pygame.image.save(surf, os.path.join(ROOT, "docs", "playtest", "screens", "menu.png"))


if __name__ == "__main__":
    unittest.main()
