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
from src.rendering.pause_screen import MenuFonts, build_sections, draw_menu_overlay, menu_stats
from src.systems.events import EventBus
from src.systems.game_state import GameState
from src.systems.pause_menu import MENU_ITEMS, MenuAction, MenuCommand, PauseMenu
from src.systems.world import World
from tests.test_dev_keys import _REGISTRY, _game

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FONT, _SMALL = load_font(ROOT), load_font(ROOT, C.SMALL_FONT_SIZE)
_TITLE = load_font(ROOT, C.TITLE_FONT_SIZE)
_FONTS = MenuFonts(title=_TITLE, item=_FONT, small=_SMALL, name=load_font(ROOT, C.PLATE_NAME_FONT_SIZE),
                   text=load_font(ROOT, C.PLATE_TEXT_FONT_SIZE))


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
    """The pause screen for a world, and the bottom of its build panel."""
    surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)
    info = main._node_map_info(w)
    bottom = draw_menu_overlay(surf, _FONTS, MENU_ITEMS, selected, build_sections(w.run_state, _REGISTRY, info),
                               menu_stats(w.run_state, w.player.anchor_integrity, w.player.chrono_reserve))
    return surf, bottom


class TestDrawing(unittest.TestCase):
    """Title card, the cyan bar, and the build as plates (Art Bible; approach E)."""

    def _bar_colour_at(self, surf: pygame.Surface, index: int) -> tuple[int, ...]:
        bar_w, _ = C.MENU_BAR_SIZE
        x = C.MENU_LEFT - C.MENU_BAR_GAP - bar_w // 2
        y = C.MENU_FIRST_ITEM_Y + index * C.MENU_ITEM_STEP + _FONT.get_height() // 2
        return tuple(surf.get_at((x, y)))[:3]

    def test_cyan_bar_marks_only_the_chosen_item(self) -> None:
        surf, _ = _screen(_world(0), selected=1)
        self.assertEqual(self._bar_colour_at(surf, 1), bonestell.FOLD_EDGE)
        self.assertNotEqual(self._bar_colour_at(surf, 0), bonestell.FOLD_EDGE)

    def test_full_build_fits_the_screen(self) -> None:
        for n in (0, 3, 9):
            with self.subTest(items=n):
                _, bottom = _screen(_world(n))
                self.assertLessEqual(bottom, pygame.Rect(C.BUILD_PANEL_RECT).bottom)

    def test_all_six_modifier_bays_always_show(self) -> None:
        w = _world(2)
        mods = build_sections(w.run_state, _REGISTRY, main._node_map_info(w))[1][1]
        self.assertEqual(len(mods), C.MODIFIER_CAP)
        self.assertEqual(sum(p.empty for p in mods), C.MODIFIER_CAP - 2)

    def test_ability_plates_show_the_true_costs(self) -> None:
        w = _world(0)
        info = main._node_map_info(w)
        abilities = build_sections(w.run_state, _REGISTRY, info)[0][1]
        self.assertIn(f"{info.dilation_cost:.0f}", abilities[0].tag)
        self.assertIn(f"{info.rotation_cost:.0f}", abilities[1].tag)

    def test_stats_line(self) -> None:
        w = _world(0)
        w.player.anchor_integrity = 2
        stats = dict(menu_stats(w.run_state, 2, 64.4))
        self.assertEqual((stats["DEPTH"], stats["INTEGRITY"], stats["CHRONO"]), ("1 / 8", "2 / 3", "64"))

    def test_no_amber_in_the_menu(self) -> None:
        """Art Bible: warm colours mean threat; the menu is not a threat."""
        surf, _ = _screen(_world(9))
        for y in range(0, C.SCREEN_HEIGHT, 6):
            for x in range(0, C.SCREEN_WIDTH, 6):
                r, g, b = tuple(surf.get_at((x, y)))[:3]
                self.assertFalse(r > 120 and r - b > 60, (x, y))

    def test_menu_over_the_star_chart_draws(self) -> None:
        """docs/playtest/screens/menu.png (3 items) and menu_full_build.png (9)."""
        game = _game(False, GameState.NODE_MAP)
        world, _, flow, _ = game
        world.new_run(3)
        items = sorted(_REGISTRY.all_items(), key=lambda d: (d.tier != "modifier", -len(d.description)))
        for name, n in (("menu.png", 3), ("menu_full_build.png", 9)):
            world.run_state.owned_items = [{"id": d.id, "rank": 2} for d in items[:n]]
            flow.state = GameState.NODE_MAP
            _keys(game, pygame.K_ESCAPE)
            surf = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
            gfx = main.Gfx(screen=surf, font=_FONT, background=None, small_font=_SMALL, title_font=_TITLE,
                           plate_fonts=(_FONTS.name, _FONTS.text),
                           surfaces={"pause": pygame.Surface(surf.get_size(), pygame.SRCALPHA)})
            main._draw_menu_screen(surf, gfx, world, flow, None, _REGISTRY, False)
            surf.blit(main._draw_pause(gfx, world, flow, _REGISTRY), (0, 0))
            pygame.image.save(surf, os.path.join(ROOT, "docs", "playtest", "screens", name))


if __name__ == "__main__":
    unittest.main()
