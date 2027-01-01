"""Display scaling: fit the fixed 800×600 frame into any window size or fullscreen.

The game always renders an 800×600 frame (logic, camera, HUD and menus never see
the window size). This module decides where that frame lands in the real window:
the largest 4:3 rectangle that fits, centred, with bars around it (letterboxing).

- Software renderer: draw into `frame` (an 800×600 surface), then `present_software`.
- GPU renderer: `apply_gpu_viewport` points the window framebuffer's viewport at the
  letterbox rectangle; every pass that finishes on the screen then lands inside it.
"""
from __future__ import annotations

import logging
import math
from typing import Any

import pygame

from constants import (
    DISPLAY_BAR_COLOR,
    DISPLAY_MIN_SCALE,
    DISPLAY_SCALE_STEP,
    DISPLAY_START_HEIGHT_FRACTION,
    DISPLAY_START_WIDTH_FRACTION,
)

logger = logging.getLogger(__name__)

Size = tuple[int, int]
_FRAME_DEPTH: int = 24   # bits per pixel of the software frame: RGB, no alpha


def letterbox(window: Size, logical: Size) -> pygame.Rect:
    """The largest rectangle with the logical aspect ratio that fits the window, centred."""
    ww, wh = max(1, window[0]), max(1, window[1])
    scale = min(ww / logical[0], wh / logical[1])
    w, h = max(1, round(logical[0] * scale)), max(1, round(logical[1] * scale))
    return pygame.Rect((ww - w) // 2, (wh - h) // 2, w, h)


def starting_window_size(desktop: Size, logical: Size) -> Size:
    """A window that fills most of the desktop: the logical size times a whole 0.25 step."""
    fit = min(desktop[0] * DISPLAY_START_WIDTH_FRACTION / logical[0],
              desktop[1] * DISPLAY_START_HEIGHT_FRACTION / logical[1])
    scale = max(DISPLAY_MIN_SCALE, math.floor(fit / DISPLAY_SCALE_STEP) * DISPLAY_SCALE_STEP)
    return round(logical[0] * scale), round(logical[1] * scale)


def gl_viewport(rect: pygame.Rect, window: Size) -> tuple[int, int, int, int]:
    """The same rectangle in OpenGL's convention (origin bottom-left)."""
    return rect.x, window[1] - rect.bottom, rect.width, rect.height


def desktop_size(fallback: Size) -> Size:
    """The primary desktop's size, or `fallback` when the driver can't tell (headless)."""
    try:
        sizes = pygame.display.get_desktop_sizes()
    except pygame.error:
        return fallback
    return tuple(sizes[0]) if sizes and min(sizes[0]) > 0 else fallback


class Display:
    """The window and where the logical frame sits inside it; tracks fullscreen."""

    def __init__(self, logical: Size) -> None:
        """Start windowed; call `on_resize` once the window exists."""
        self.logical = logical
        # Software renderer draws here. Fixed 24-bit (no alpha channel): a plain Surface
        # copies the window's format, which on macOS carries an alpha channel that
        # broke sprite blending (black boxes around translucent node sprites).
        self.frame = pygame.Surface(logical, 0, _FRAME_DEPTH)
        self.window_size: Size = logical          # in real pixels (the GL drawable on the GPU path)
        self.viewport = pygame.Rect(0, 0, *logical)
        self.fullscreen = False
        self.gl_window: Any = None                # pygame.Window on the GPU path (high-DPI OpenGL)
        self.pixel_ratio = 1.0                    # drawable pixels per window point (2 on Retina)

    def attach_gl_window(self, window: Any, pixel_ratio: float) -> None:
        """Use a pygame-ce OpenGL window: sizes come from it, scaled to real pixels."""
        self.gl_window, self.pixel_ratio = window, pixel_ratio
        self.on_resize()

    def on_resize(self, window_size: Size | None = None) -> None:
        """Recompute the letterbox after the window changed size (or was created)."""
        if window_size is None and self.gl_window is not None:
            w, h = self.gl_window.size
            window_size = (round(w * self.pixel_ratio), round(h * self.pixel_ratio))
        size = window_size or pygame.display.get_window_size()
        self.window_size = (int(size[0]), int(size[1]))
        self.viewport = letterbox(self.window_size, self.logical)

    def toggle_fullscreen(self) -> None:
        """Switch between desktop fullscreen and the window, then refit the frame."""
        try:
            if self.gl_window is None:
                pygame.display.toggle_fullscreen()
            elif self.fullscreen:
                self.gl_window.set_windowed()
            else:
                self.gl_window.set_fullscreen(desktop=True)
        except pygame.error as exc:
            logger.warning("Fullscreen toggle failed: %s", exc)
            return
        self.fullscreen = not self.fullscreen
        self.on_resize()

    def flip(self) -> None:
        """Show the finished frame."""
        if self.gl_window is not None:
            self.gl_window.flip()
        else:
            pygame.display.flip()

    def present_software(self, window: pygame.Surface) -> None:
        """Scale the software frame into the window with bars around it."""
        if self.viewport.size == self.logical and self.viewport.topleft == (0, 0):
            window.blit(self.frame, (0, 0))
            return
        window.fill(DISPLAY_BAR_COLOR)
        window.blit(pygame.transform.smoothscale(self.frame, self.viewport.size), self.viewport)

    def apply_gpu_viewport(self, ctx: Any) -> None:
        """Clear the whole window to the bar colour, then aim the screen at the letterbox."""
        screen = ctx.screen
        screen.viewport = (0, 0, *self.window_size)
        screen.use()
        ctx.clear(*(c / 255 for c in DISPLAY_BAR_COLOR), 1.0)
        screen.viewport = gl_viewport(self.viewport, self.window_size)
        screen.use()
