# Session Summary: Movement Session (2026-12-30)

Brief: `MOVEMENT_SESSION_BRIEF.md`. All tasks done. **No final preset chosen: that's Matt's call.** The game still starts on Today's feel.

## Matt: do these

1. **Pick a preset.** In a level, press J to switch (changed from F4 on 2026-12-31).
2. ~~Decide on level_08.~~ Fixed after the session: see below.
3. ~~Run `python test_game.py` on the Mac.~~ The 46 GPU tests skipped here were run on 2026-12-31 with a software OpenGL driver: all pass.

## What was built

| Task | Result |
|---|---|
| 0. Spawns | Levels 05-08 spawn on the floor; decision 11 closed |
| 1. Solve tests | Scripts for 13 rooms; level_08 proven unsolvable (since fixed and scripted) |
| 2. Peak gravity | Separate multipliers for held and released jumps |
| 3. Presets | Today, Gentle, Middle, Snappy; F4 to switch |
| 4. Corner correction | Slides up to 12 px around a corner, all 4 orientations |
| 5. Room recheck | Tables below |

**Changes to Today's feel:** corner correction is on, and a jump tapped just before landing is now a short hop (it was a full jump). The jump arc itself is unchanged.

## Presets as measured in the game

| | Today | Gentle | Middle | Snappy |
|---|---|---|---|---|
| Full jump height | 231 px | 232 px | 232 px | 231 px |
| Air time | 1.67 s | 1.32 s | 1.12 s | 0.88 s |
| Running jump distance | 500 px | 498 px | 502 px | 488 px |
| Quick tap height | 62 px | 86 px | 94 px | 106 px |

Taps go higher in the faster presets. If small hops feel hard to control, lower `JUMP_CUT_MULTIPLIER`.

## Rooms by preset

Scripted solutions, enemies removed. "-1" means one integrity lost, always to a hard landing.

| Room | Today | Gentle | Middle | Snappy |
|---|---|---|---|---|
| level_01 The Dividing Wall | solved, -1 | solved, -1 | solved, -1 | solved, -1 |
| level_02 Flip Up | solved, -1 | solved, -1 | solved, -1 | solved, -1 |
| level_03 Side Step | solved, -1 | solved, -1 | solved, -1 | solved |
| level_04 The Frozen Gate | solved | solved | solved | solved |
| level_05 The Inverter | solved, -1 | solved, -1 | solved, -1 | solved, -1 |
| level_06 The Fault Line | solved, -1 | solved, -1 | solved, -1 | solved, -1 |
| level_07 Convergence Point | solved | solved | solved | solved |
| level_08 The Threshold (after the fix) | solved, -1 | solved, -1 | solved, -1 | solved, -1 |
| anomaly_01 Maintenance Crawlway | solved | solved | solved | solved |
| anomaly_02 Orbital Approach | solved | solved | solved | solved |
| anomaly_03 The Overhang | solved | solved | solved | solved, tight |
| anomaly_04 The Undercroft | solved | solved | solved | solved |
| anomaly_05 The Crossing | solved | solved | solved | solved |
| anomaly_06 The Wall | solved | solved | solved | solved |

With live enemies, an automated search also beat all 13 rooms under every preset without taking a hit. Each room was then rerun at the latest node it can appear, where gravity is stronger. The only problem was The Overhang.

**The Overhang gets tighter with faster presets.** Roughly how much of the ceiling works as a starting point for the double-tap:

| Node | Today | Gentle | Middle | Snappy |
|---|---|---|---|---|
| 2 (first anomaly) | 300 px | 310 px | 280 px | 50 px |
| 8 (last anomaly) | 280 px | 210 px | 140 px | none |

On Snappy at node 8 the room can still be beaten, but only with extra jumps. Snappy would need a shorter rotation cooldown or an edit to this room. Today, Gentle and Middle need no level edits.

**level_08 was impossible** when this session ran: its goal was walled in, and about half of all runs drew it at node 7. Matt approved the fix the same day (slab starts at x=900 instead of 740). At node 7 gravity the simple scripted route costs 2 integrity in hard landings, but a search with live enemies found routes on every preset that cost none.

## Did any puzzle get easier?

- **Rotation puzzles hold.** An exhaustive search found no way through level_02, anomaly_01 or anomaly_03 without rotating, under any preset. level_01 and level_06 found none within the search time, which is weaker evidence.
- **level_04 never needed Time Dilation,** even before this session. The roadmap says it does. See `DECISIONS_NEEDED.md`.
- Eight rooms could already be finished without pressing R: levels 03, 04, 05 and 07, and anomalies 02, 04, 05 and 06.

## Not checked

- How it feels. All of this was measured, not played.
- GPU rendering and the F4 key in a real window.
- Enemy balance. Enemies keep their speed while the player gets faster, so the faster presets probably make fights easier. Knockback was not retuned.

## Next session

Lock in the chosen preset, remove the switcher, make any level edits Matt approves, then run `PLAYTEST_BUILD_BRIEF.md`.
