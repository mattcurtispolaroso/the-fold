# Session Summary: G1 Star chart routes (2026-12-31)

Plan: `SESSION_PLAN.md`; design choices: `DECISIONS_NEEDED.md` → "G1 Star chart routes". All tasks done. 934 tests pass (was 885).

## Matt: do these

1. **Play a run and judge the route choice.** Do you ever take an anomaly on purpose? Checklist: `qa_checklist.md` → "G1 Star chart routes".
2. **Approve or change the defaults** (all constants in `constants.py`, "Star chart routes" and "Rest points"):
   - 3 lanes × 8 depths;
   - combat 50%, hole 35%, rest 15%;
   - rest heals fully, +1 from depth 6.
3. **Approve the ROADMAP update** proposed at the end of this session.

## What changed for the player

| Before | Now |
|---|---|
| Fixed order: combat, hole, combat, hole… | A star chart: pick your route among reachable nodes |
| Holes were forced | Holes are an optional, blind risk |
| No rest | Rest points heal integrity (less near the singularity) |
| Integrity refilled every room | Integrity carries over; holes and rests now matter |
| Text list node map | Chart with shapes, travelled route, reach-ahead highlight, node description |

## Found along the way

- **Health carry-over (decision 12) was never built.** The roadmap and changelog said it was; `Player.reset()` still refilled integrity on every room load. It's built now (Task 0), and `PLAYTEST_BUILD_BRIEF.md` Task 3 is marked done.
- **Information Paradox at the floor:** with the new "black hole never below 1" rule, it could heal. It now restores exactly what was lost.

## Verified

- Unit tests:
  - chart generation over 300 seeds: everything reachable, real choices, no crossing links;
  - route state;
  - selection;
  - rest;
  - carry-over, mutation-checked.
- A full route from start to win screen through `main`'s flow functions.
- The real `main()` driven with scripted keys, both headless (software renderer) and in a real GPU window: start → D → ENTER plays the chosen node.
- The chart screen was rendered and inspected; it fits 800×600.

## Not checked

- **How it plays.** Route choice, holes and rest were measured, not played.
- **Balance.** A combat-heavy route can now earn up to 8 rewards (it was 4), and a route can skip every hole. Integrity carrying over makes runs harder. Whether runs are still winnable and tense needs a play.
- **How the room-turn mode and jump presets interact with the chart:** no interaction expected, but not played.

## Next session

Matt plays G1 and picks a jump preset → lock-in session (preset, room turn) → playtest build (`PLAYTEST_BUILD_BRIEF.md` Tasks 1–2; Task 2's left column is now the chart).
