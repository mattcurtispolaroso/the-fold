"""GPU context management — initialises ModernGL alongside Pygame.

use_gpu_renderer() checks the USE_GPU_RENDERER constant and the FOLD_RENDERER
environment variable so CI can force the software path without code changes.
"""
from __future__ import annotations

import ctypes
import logging
import os
import sys

import moderngl
import pygame

from constants import USE_GPU_RENDERER

logger = logging.getLogger(__name__)
# pygame-ce's own SDL, per platform; PyInstaller renames ".dylibs" to "__dot__dylibs" in a bundle.
_SDL_LIBRARIES = {"darwin": (".dylibs/libSDL2-2.0.0.dylib", "__dot__dylibs/libSDL2-2.0.0.dylib"),
                  "win32": ("SDL2.dll",)}


def open_gl_window(title: str, size: tuple[int, int]) -> pygame.Window:
    """A resizable high-DPI OpenGL 3.3 core window (pygame-ce), drawing at the screen's real pixels.

    pygame 2.6 couldn't ask for high-DPI, so a Retina Mac got half its resolution (2026-12-31).
    macOS needs the explicit core profile or SDL returns a legacy 2.1 context.
    """
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_FORWARD_COMPATIBLE_FLAG, True)
    return pygame.Window(title, size, opengl=True, allow_high_dpi=True, resizable=True)


def enable_vsync() -> bool:
    """Sync buffer swaps to the display through pygame's own SDL (pygame.Window has no vsync option).

    Returns False, with a warning, when the library or call isn't available; the
    game then runs unsynced, capped by MAX_RENDER_FPS.
    """
    here = os.path.dirname(pygame.__file__)
    found = [os.path.join(here, n) for n in _SDL_LIBRARIES.get(sys.platform, ())
             if os.path.isfile(os.path.join(here, n))]
    path = found[0] if found else None
    try:
        ok = path is not None and ctypes.CDLL(path).SDL_GL_SetSwapInterval(1) == 0
    except (OSError, AttributeError) as exc:
        ok = False
        logger.warning("vsync unavailable: %s", exc)
    if not ok:
        logger.warning("vsync not enabled; frames are capped by MAX_RENDER_FPS instead")
    return ok


def use_gpu_renderer() -> bool:
    """Return True when the GPU renderer should be active.

    Set FOLD_RENDERER=software to force the software fallback regardless of the
    USE_GPU_RENDERER constant (CI always uses this to skip the GPU path).
    """
    if os.environ.get("FOLD_RENDERER", "").lower() == "software":
        return False
    return USE_GPU_RENDERER


class GPUContext:
    """Thin wrapper around a ModernGL context created from a Pygame OPENGL window.

    Call clear() each frame before submitting draw calls, and release() on shutdown.
    """

    def __init__(self) -> None:
        """Create the ModernGL context from the current Pygame OPENGL window."""
        self.ctx: moderngl.Context = moderngl.create_context()

    def clear(self, r: float = 0.0, g: float = 0.0, b: float = 0.0, a: float = 1.0) -> None:
        """Clear the colour and depth buffers to the given colour."""
        self.ctx.clear(r, g, b, a)

    def release(self) -> None:
        """Release all GPU resources owned by this context."""
        self.ctx.release()

    @staticmethod
    def is_available() -> bool:
        """Return True if moderngl can open a standalone context (GPU exists)."""
        try:
            ctx = moderngl.create_standalone_context()
            ctx.release()
            return True
        except Exception:
            return False
