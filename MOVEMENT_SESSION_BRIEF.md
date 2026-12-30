# Movement Session Brief: Celeste-style feel

**For:** one Claude Code autonomous session, then a short follow-up after Matt picks a preset
**Read first:** `CLAUDE.md` (Movement Reference, Physics Rule, Autonomous Session Rules), `ROADMAP.md` ("This sprint")
**Ready to start:** Matt signed off the GPU build on 2026-11-07 (`qa_checklist.md`)
**Approval:** this brief is the approved plan for the files listed in each task. Still copy the plan into `DECISIONS_NEEDED.md`.

## Goal

Make jumping feel responsive and forgiving, using Celeste as the reference, without breaking any of the 14 rooms. Build three presets Matt can switch between while playing. Matt picks the final feel, not the agent.

## Why

| Today | Value |
|---|---|
| Full jump height | ~223 px |
| Full jump air time | ~1.65 s (floaty) |
| Peak gravity | 2.5× (Celeste uses 0.5× while jump is held) |
| Max flat jump reach | ~495 px |
| Corner correction | none |

Coyote time, jump buffering and variable jump height already work. Keep them.

## Three traps

1. **A normal jump will start dealing damage.** You land at roughly the speed you took off. `HARD_LAND_VELOCITY` is 13.0, and presets B and C land above it. Rescale it per preset so damage still starts at about a 620 px drop.
2. **Shorter air time shrinks jump reach.** At today's run speed, preset B reaches about 330 px instead of 495. Raise `MAX_MOVE_SPEED` (and acceleration to match) or some gaps become impossible.
3. **Rotation timing changes.** Players fall much further during the 0.4 s rotation cooldown. "The Overhang" (anomaly_03) needs a double-tap of R in mid-air, so check it first.

## Task 0: Spawn cleanup

Files: `levels/level_05.json` to `level_08.json`

- Change spawn y from 790 to 772 in all four (roadmap decision 11). The current value sits 18 px inside the floor.
- Spawns should now be valid without the engine's correction. Commit, and close decision 11 in `ROADMAP.md`.

## Task 1: Solve tests before touching physics

Files: `tests/test_room_solutions.py` (new)

- Write a scripted `World.step` solve test for each of the 14 rooms, on current physics. Follow the pattern in `TestOverhangIsSolvable` (`tests/test_spawn_grounding.py`).
- Drive scripts by player position and state, not fixed frame counts, so they survive a retune.
- Assert the goal is reached and the player never dies. Log any integrity lost.
- If a room can't be solved on current physics, log it in `DECISIONS_NEEDED.md` and carry on. Don't edit the level.
- Commit before Task 2.

## Task 2: Lighter gravity at the peak

Files: `src/physics/gravity.py`, `src/systems/world_phases.py`, `constants.py`, tests

- Apply the lighter multiplier only near the peak and only while jump is held. When it isn't held, use normal gravity (1.0×).
- `player.jumping` is close to "jump held", with one gap: a buffered jump sets it even if the key was released before landing. Track the held state properly (for example, `jump_held` on `InputFrame`) so a buffered tap gives a short hop.
- Must work in all 4 gravity orientations. `src/physics/` must not import from systems.

## Task 3: Three presets

Files: `constants.py`, `src/physics/`, `src/systems/`, `main.py`, tests

Starting points, calculated to keep the ~223 px jump height with 0.5× peak gravity and `PEAK_SPEED_THRESHOLD` at 2.0. Tune from here.

| | Today | A: Gentle | B: Middle | C: Snappy |
|---|---|---|---|---|
| Air time | 1.65 s | 1.3 s | 1.1 s | 0.9 s |
| Gravity (px/step²) | 0.136 | 0.38 | 0.506 | 0.768 |
| `JUMP_SPEED` | 8.0 | 13.1 | 15.2 | 18.8 |
| Run speed that keeps today's reach | 5.0 | 6.3 | 7.5 | 9.2 |
| `HARD_LAND_VELOCITY` | 13.0 | 21.7 | 25.3 | 30.7 |

- Keep today's feel as a fourth option for comparison.
- F4 cycles presets while the F3 debug overlay is open. Show the active preset's name in the overlay. If F4 is taken, use the next free F-key and log it.
- Presets are a development tool. A preset never changes by itself during a run, so the Physics Rule holds.
- `tests/test_core.py` pins gravity to an Earth-gravity formula and the peak multiplier to 2.5. Update those tests on purpose and record why in `SESSION_LOG.md`.
- Check `TERMINAL_VELOCITY`, the 5× gravity cap and singularity pressure (up to 1.5× gravity) with each preset.

## Task 4: Jump corner correction

Files: `src/physics/collision.py`, `constants.py`, tests

- When the player moves against gravity and clips a corner with their head, nudge them sideways around it if the overlap is small. Start at 12 px, as a constant.
- Only nudge into free space. Never push the player into a wall or a moving platform.
- Test both sides, all 4 orientations, and the case where the overlap is too big to correct.

## Task 5: Recheck all 14 rooms

- Run every solve test under presets A, B and C.
- Put a room × preset table in `SUMMARY.md`: solved, solved with damage, or failed (and why).
- Also flag puzzles that got **easier**: level_04 must still be unsolvable without Time Dilation, and rooms that require rotation must still require it.
- Don't edit levels to make a preset pass. List the edits each preset would need.

## Not in this session

- A dash, wall jump or any new ability
- Level edits beyond Task 0, enemy changes or art
- Choosing the final preset

## Done when

- [ ] Full test suite passes (`python test_game.py`)
- [ ] Today's feel plus three presets switch live in game
- [ ] Corner correction works in all 4 orientations
- [ ] The room × preset table is in `SUMMARY.md`
- [ ] `qa_checklist.md` has a movement section
- [ ] Each task is committed separately

Then stop. Matt plays the presets and picks one.

## Follow-up session (after Matt picks)

Make the chosen preset the default, remove the switcher and the unused presets, make any level edits Matt approves, and get all solve tests green.
