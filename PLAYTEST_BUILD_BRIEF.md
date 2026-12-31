# Playtest Build Brief: safe keys and a readable node map

**For:** one Claude Code autonomous session
**Read first:** `CLAUDE.md`, `ROADMAP.md` ("Up next"), `docs/playtest/run-guide.md`
**Start only after:** the movement session is finished, Matt has picked a jump preset, and its follow-up is committed. Both change `main.py`.
**Approval:** this brief is the approved plan for the files listed in each task. Still copy the plan into `DECISIONS_NEEDED.md`.

## Goal

Outside testers can play a full run without breaking it by accident, and can read what their items do.

## Task 1: Turn off developer keys in the built app

**Done 2026-12-31** (commit 1b4d78c).

Files: `constants.py`, `main.py`, tests

- Add one `DEV_KEYS` switch. It's **on** when running from source and **off** in the built app (`sys.frozen`).
- Let an environment variable override it both ways: `FOLD_DEV_KEYS=1` or `0`. That lets Matt check the tester version from the terminal.
- When it's off, these do nothing: Tab (skip level), F (free items), F3 (debug overlay), the number-key effect toggles, J (jump presets) and V (room turn), if they still exist.
- Replace `DEBUG_ITEMS` with this switch, so there's only one setting to get right.
- Number keys and S must still work on the reward screen.
- **Esc:** when dev keys are off, the first press shows "Press Esc again to quit" for 2 seconds, and only a second press in that window quits. Applies on every screen. Closing the window still quits straight away.
- Test each key with the switch on and off.

## Task 2: Two-column node map

**Done 2026-12-31** (commit 9ae6dbe). Deviation: item names use the small font too, because 9 items in the main font don't fit 800×600.

Files: `src/rendering/screens.py`, `constants.py`, `main.py`, tests

Full spec: "Node map rework: two columns" in `DECISIONS_NEEDED.md` (Matt, 2026-11-07). In short:

- **Header:** title, integrity, chrono, fold stability
- **Left:** the star chart (G1, 2026-12-31). `star_chart.draw_chart()` already draws into any rectangle; give it the left column instead of the old 9-line list
- **Right:** abilities with chrono costs, then modifiers (n/6) with name, rank and description, then artifacts with name and description
- **Fit:** 9 items at 800×600, names in the current font size, descriptions smaller, wrapped to 1–2 lines

**Two traps**

1. **Time Dilation's cost will be out of date.** `world.time_dilation.cost` only updates while a room is being played, so on the node map it still holds the last room's price. Work it out from the current node's `singularity_pressure`. Put the formula in one shared function used by both the game and the screen.
2. **Integrity and chrono can mislead.** The player object still holds the values from the end of the last room, but chrono refills when the next room loads. Integrity carries over once Task 3 is done. Show what the player will start the next room with.

Screens must stay pure draws: pass values in, and never import from systems.

**Tests:** 9 items with the longest descriptions fit on screen, nothing is cut off, and an empty build draws cleanly. Save screenshots of the empty, 3-item and 9-item versions to `docs/playtest/screens/` for Matt to review.

## Task 3: Health carries over between rooms

**Done 2026-12-31** in the G1 session (commit 665c744). Skip this task.

Files: `src/entities/player.py`, `src/systems/world.py`, `main.py`, tests

Decided by Matt, 2026-12-30 (decision 12 in `ROADMAP.md`).

**The problem:** `Player.reset()` refills integrity to 3 every time a room loads. Holes resolve after the room is cleared, so a white hole's heal and a black hole's −1 integrity are both wiped before they matter. Holes only change fold stability today.

**Build:**
- Integrity carries from room to room. Chrono still refills.
- A new run starts at 3. Dying and respawning also restores 3.
- White holes restore 3. Black holes take 1 but never drop the player below 1, so nobody starts a room already dead.
- Check that the Closed Timelike Curve and Information Paradox items still behave as described.
- Test the carry-over, both hole types, death and new run.
- This makes runs harder. Don't rebalance anything to compensate. In `SUMMARY.md`, list the easiest settings to change if Matt finds runs too hard.

## Task 4: Build and check

**Done 2026-12-31:** the build succeeds and the app runs on the GPU with developer keys off. Not seen: the puppet in play inside the built app.

- Run `./build/build_mac.sh` and launch `dist/The Fold.app`.
- Confirm the GPU renderer starts, the animated player shows, and Task 1's keys are off.
- If the build or launch fails, fix the spec if it's small. Otherwise log it in `DECISIONS_NEEDED.md` with the error.

## Not in this session

- Difficulty changes, new content, art, audio
- Code signing, a Windows build or a native Apple Silicon build
- The star-chart version of the node map

## Done when

- [ ] Full test suite passes (`python test_game.py`)
- [ ] The built app launches with developer keys off and Esc needing two presses
- [ ] Node map screenshots saved, with 9 items readable
- [ ] Integrity carries over between rooms, and both hole types change it
- [ ] `qa_checklist.md` updated, and finished items ticked in `docs/playtest/run-guide.md`
- [ ] Each task is committed separately

Then stop. Matt plays a full run in the built app before any tester does.
