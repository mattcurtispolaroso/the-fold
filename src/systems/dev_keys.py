"""Developer keys and the Esc quit confirmation (playtest build, Task 1).

Developer keys (Tab, F, F3, J, V, the number toggles) are on when running from
source and off in the built app, so a tester can't skip levels or grant items
by accident. FOLD_DEV_KEYS=1 or 0 overrides either way, so Matt can check the
tester version from a terminal. With developer keys off, Esc must be pressed
twice within ESC_CONFIRM_WINDOW to quit.
"""
from __future__ import annotations

from collections.abc import Mapping

from constants import DEV_KEYS_ENV_VAR

_ON_VALUES = ("1", "true", "yes", "on")
_OFF_VALUES = ("0", "false", "no", "off")


def dev_keys_enabled(frozen: bool, env: Mapping[str, str]) -> bool:
    """True when developer keys should work: from source by default, never in the built app unless forced."""
    override = env.get(DEV_KEYS_ENV_VAR, "").strip().lower()
    if override in _ON_VALUES:
        return True
    if override in _OFF_VALUES:
        return False
    return not frozen


def esc_should_quit(dev_keys: bool, confirm_timer: float) -> bool:
    """Whether this Esc press quits: always with developer keys, else only inside the confirm window."""
    return dev_keys or confirm_timer > 0.0
