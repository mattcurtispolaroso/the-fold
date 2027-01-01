"""The in-game menu: the pause screen shows the run's whole build beside Resume / Quit (2027-01-01).

Menu approach E, "build-forward pause", picked by Matt from docs/art/menu-directions/
(after Hades and Dead Cells): the state of the run is on the first page, with no
extra click. Opened with Esc during play and on the star chart.

Pure state: main.py maps keys to MenuCommand and acts on the returned MenuAction;
pause_screen.py draws it. It never touches the simulation, which main.py keeps
frozen while the menu is open.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from src.systems.game_state import GameState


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


MENU_ITEMS: tuple[str, ...] = ("RESUME", "QUIT")
_RESUME, _QUIT = range(len(MENU_ITEMS))


@dataclass
class PauseMenu:
    """The highlighted item and the screen to return to."""

    selected: int = _RESUME
    resume_state: GameState | None = None

    def open(self, from_state: GameState) -> None:
        """Highlight Resume and remember where the player was."""
        self.selected, self.resume_state = _RESUME, from_state

    def press(self, command: MenuCommand) -> MenuAction:
        """Apply one command; returns what main.py should do next."""
        if command is MenuCommand.BACK:
            return MenuAction.RESUME
        if command in (MenuCommand.UP, MenuCommand.DOWN):
            step = -1 if command is MenuCommand.UP else 1
            self.selected = (self.selected + step) % len(MENU_ITEMS)
            return MenuAction.NONE
        return MenuAction.QUIT if self.selected == _QUIT else MenuAction.RESUME
