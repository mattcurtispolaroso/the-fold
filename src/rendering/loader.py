"""Asset loading helpers — fonts and backgrounds.

Separated from main.py so the entry point stays thin.
"""
from __future__ import annotations

import os

import pygame

import constants as C


def load_font(base_dir: str, size: int = C.FONT_SIZE, path: str = C.FONT_PATH) -> pygame.font.Font:
    """Load a bundled font (Jost by default) at `size`, or fall back to the system font."""
    font_path = os.path.join(base_dir, path)
    if os.path.isfile(font_path):
        return pygame.font.Font(font_path, size)
    return pygame.font.SysFont(None, size)


def prepare(img: pygame.Surface, alpha: bool) -> pygame.Surface:
    """Convert an image to the display's pixel format when there is a display mode to match.

    The GPU window (pygame.Window) sets no display mode, so there convert() would fail;
    images are uploaded to textures as RGBA anyway, so they're left as loaded.
    """
    if pygame.display.get_surface() is None:
        return img
    return img.convert_alpha() if alpha else img.convert()


def load_background(base_dir: str, width: int, height: int) -> pygame.Surface | None:
    """Load background.png scaled to screen size. Returns None if not found."""
    path = os.path.join(base_dir, "assets", "backgrounds", "background.png")
    if not os.path.isfile(path):
        return None
    img = prepare(pygame.image.load(path), alpha=False)
    return pygame.transform.smoothscale(img, (width, height))
