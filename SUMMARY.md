# Session Summary: Playtest build (2026-12-31, while Matt was away)

Plan: `SESSION_PLAN.md`. Brief: `PLAYTEST_BUILD_BRIEF.md`. 962 tests pass (was 934). 7 commits, not pushed.

**Why this, why now:** all four sprint items wait on Matt (jump preset, room turn, arm pose, G1 sign-off). The next roadmap item, the playtest build, had an approved brief, and its tasks don't depend on those choices. This ran ahead of the "after the sprint" order; that deviation is logged.

## Matt: do these

1. **Look at the node map screenshots:** `docs/playtest/screens/node_map_0_items.png`, `_3_items.png`, `_9_items.png`.
2. **Try the tester version from source:** `FOLD_DEV_KEYS=0 python main.py`. Developer keys are off and Esc needs two presses.
3. **Decide whether holes should be riskier** (see "Found"). This is a design call, not tuned.
4. **Push when ready.** The push includes a new GitHub Actions workflow. It only runs when you start it (Actions → "Build Windows" → Run workflow) and produces the `.exe` for the Windows smoke test.
5. Still waiting from before: jump preset, room turn vs player turn, jump arms, G1 sign-off.

## What was built

| Task | Result |
|---|---|
| 1. Developer keys | Off in the built app, on from source, `FOLD_DEV_KEYS=1/0` overrides. Esc needs two presses within 2 s when off, on every screen. |
| 2. Two-column node map | Chart left; abilities with live chrono costs, modifiers n/6 and artifacts right. A full 9-item build fits. |
| 3. Health carry-over | Already done in the G1 session |
| 4. Build | `./build/build_mac.sh` works; the app runs on the GPU with developer keys off |
| Extra | `tools/route_stats.py`; the Windows CI workflow; Esc checked in the real game loop |

**One spec deviation:** node map item names use the small font, not the main one. In the main font, 9 items can't fit 800×600.

## Found

**Holes are a good bet, not a risk.**
- An average hole is worth +2.5 stability: 50% × +15 against 50% × −10.
- A white hole fully heals integrity; a black hole costs 1 and never drops you below 1.
- A thoughtful player should take every hole, which undercuts "entering is a committed risk".

Easiest knobs, all in `constants.py`, none changed:
- `BLACK_HOLE_STABILITY_COST` (10): at 15, holes are break-even.
- `WHITE_HOLE_STABILITY_RESTORE` (15).
- `RUN_MAP_WHITE_HOLE_CHANCE` (0.5).
- `INTEGRITY_FLOOR_BETWEEN_ROOMS` (1).

**Route shape (500 seeds):**
- A route has 1–8 combat rooms (mean 4.5), 0–7 holes (mean 2.9) and 0–5 rests (mean 0.6).
- 26% of runs offer a route with no holes; 9% offer an all-combat route (8 rewards).

**If runs feel too hard** now that integrity carries over:
- `REST_FULL_HEAL_MAX_PRESSURE` (0.6): later full heals.
- `RUN_MAP_REST_CHANCE` (0.15): more rests.
- `FOLD_STABILITY_INTEGRITY_COST` (15): cheaper deaths.

## Verified

- Tests for every developer key with the switch on and off, the Esc window, reward keys with developer keys off, the 0-, 3- and 9-item layouts, and that the cost on screen equals what the room charges.
- The real `main()`:
  - With developer keys off, a lone Esc didn't quit and two quick presses did.
  - The star chart drives correctly, both headless and in a real GPU window.
- The built app runs its normal GPU loop and logs "Developer keys off".

## Not checked

- **The puppet in play inside the built app.** I couldn't send keys to it; the rig files are bundled.
- **The Windows workflow.** It has never run, and won't until it's pushed and started.
- **How any of it plays.**

## Next session

You play: pick the preset, decide room turn, judge G1 and the hole odds → lock-in session (preset, room turn, any hole tuning, rebuild the app) → run the Windows build and smoke test → M4 playtest.
