"""The in-game menu: Resume / Build / Quit, with the build screen as a second page (2027-01-01).

Opened with Esc during play and on the star chart. The build list left the star
chart so the chart could have the whole window; this is where players see it now.
Pure state: main.py maps keys to MenuCommand and acts on the returned MenuAction;
pause_screen.py draws it. It never touches the simulation, which main.py keeps
frozen while the menu is open.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from src.systems.game_state import GameState


class MenuPage(Enum):
    """Which page of the menu is showing."""

    MAIN = auto()
    BUILD = auto()


class MenuCommand(Enum):
    """What the player asked the menu to do (keys are mapped in main.py)."""

    UP = auto()
    DOWN = auto()
    SELECT = auto()
    BACK = auto()


class MenuAction(Enum):
    """What main.py must do after a command."""

    NONE = auto()
    RESUME = auto()
    QUIT = auto()


MENU_ITEMS: tuple[str, ...] = ("RESUME", "BUILD", "QUIT")
_RESUME, _BUILD, _QUIT = range(len(MENU_ITEMS))


@dataclass
class PauseMenu:
    """Open/closed state, the page, the highlighted item and the screen to return to."""

    page: MenuPage = MenuPage.MAIN
    selected: int = 0
    resume_state: GameState | None = None

    def open(self, from_state: GameState) -> None:
        """Show the main page with Resume highlighted, remembering where the player was."""
        self.page, self.selected, self.resume_state = MenuPage.MAIN, _RESUME, from_state

    def press(self, command: MenuCommand) -> MenuAction:
        """Apply one command; returns what main.py should do next."""
        if self.page is MenuPage.BUILD:
            if command in (MenuCommand.BACK, MenuCommand.SELECT):
                self.page = MenuPage.MAIN
            return MenuAction.NONE
        if command is MenuCommand.BACK:
            return MenuAction.RESUME
        if command in (MenuCommand.UP, MenuCommand.DOWN):
            step = -1 if command is MenuCommand.UP else 1
            self.selected = (self.selected + step) % len(MENU_ITEMS)
            return MenuAction.NONE
        return self._select()

    def _select(self) -> MenuAction:
        """Act on the highlighted item."""
        if self.selected == _BUILD:
            self.page = MenuPage.BUILD
            return MenuAction.NONE
        return MenuAction.QUIT if self.selected == _QUIT else MenuAction.RESUME
