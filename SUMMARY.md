# Session Summary: Lock-in + HD frame (2026-12-31)

**Completed**
- Lock-in: Glide is the movement tuning; the room always turns; J and V switches and the other presets removed (`CLAUDE.md` Core Mechanic 2 updated).
- World ×2 refactor: every world size, speed and level coordinate doubled. Golden recordings taken first; `tests/test_world_scale.py` proves every room still solves the same way (within ±2 steps, positions within 16 units; enemy patrols exact).
- 16:9 frame at 1920×1080: menus and HUD re-laid out; camera shows 2133×1200 units; display letterboxes 16:9.
- Node map rebuilt after mockup 01 (Bonestell Descent), with a new painting module (`src/rendering/paint.py`).
- Puzzle rooms centred in the wider view, hull drawn past their walls.
- Fixed: GPU menus far too dark (junk alpha channel); camera pinning narrow rooms left.
- App rebuilt (`dist/The Fold.app`), launched and ran.

**Skipped, and why**
- Task c (native-size GPU buffers): on Matt's Mac it would change nothing. The real limit is Retina: pygame 2.6 can't ask for a high-DPI window, so the game draws at half the panel's resolution. Needs Matt's call (pygame-ce recommended).

**Needs human review**
- The new node map and fullscreen, in the built app or from source.
- Retina decision (DECISIONS_NEEDED.md).
- Puzzle rooms are framed, not widened: widen any that feel cramped.
- Still unanswered from the play session: star chart routes, Two Clocks.

**Next session**
- After Matt plays: apply any node map feedback; Retina (pygame-ce) if approved; then the M4 playtest.
