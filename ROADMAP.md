# The Fold: Roadmap

**What to build next, and what not to build yet.** This is the source of truth for scope and status. If `CLAUDE.md` and this file disagree about the current phase, this file wins. If this file and the code disagree, trust the code and say so.

- Finished work and the full dated decision history are in `CHANGELOG.md`.
- How the code is put together is in `ARCHITECTURE.md`.
- How agents should work is in `AGENTS.md`.

Estimates assume one ~3 hr session per week. Overnight Claude Code runs can compress them.

## Vision

A retrofuturistic 1962 roguelite platformer where you bend gravity and time, and every black/white hole is a committed gamble. Powers weaken as you near the singularity. Physics never changes, so players can master it.

**v1.0 scope (lean, decided 2026-10-31):**
- 1 character (The Navigator)
- 3 enemy types
- 3 abilities, 3 modifiers, 3 artifacts. The modifier pool was later widened to 6 so pick-1-of-3 offers vary.
- Mac + Windows on Steam, one-time purchase.

Everything else is backlog.

## Strategy

Build **thin vertical slices**, each ending in something playable. A go/no-go "is the loop fun?" gate sits after the first full run (M4). Content breadth (items, enemies, procgen, polish) comes only after that gate.

## Where the project is (2026-12-31)

A complete 9-node run is playable from start screen to win or "RUN OVER", routed through a painted star chart. The playtest build's code is done (developer keys off, Esc confirm, two-column node map). Nothing has been played by outside players yet, and most recent work is waiting on Matt's play session.

| Area | State |
|---|---|
| Physics: 4 gravity orientations, coyote time, jump buffer, variable jump, corner correction, fixed 60 Hz step | Done |
| Simulation: `World.step(InputFrame)`, snapshot/restore, determinism tests | Done |
| Levels: 8 combat levels, 6 anomaly rooms, gravity zones, moving platforms. Every room has a scripted solve test. | Done |
| Run loop: star chart route choice (G1), optional hole encounters, rest points, reward pick-1-of-3, death/win screens, save + meta-progression | Done; G1 awaiting Matt's play |
| Resources: `anchor_integrity` (carries over between rooms, built 2026-12-31), `chrono_reserve`, `fold_stability` | Done |
| Enemies: Temporal Echo, Fold Predator, The Anchored (fixed in level JSON) | Done |
| Items: 1 ability (Time Dilation), 6 modifiers, 3 artifacts, 3 resonances (JSON) | Done |
| GPU renderer: parallax, lights, post stack, distortion, feel framework, particles. A software fallback is kept green. | Done |
| Player animation: cut-out puppet (idle, walk, jump, land) | Works; arm poses still being tuned |
| Node map: two-column layout, build panel, Bonestell Descent look (placeholder) | Built 2026-12-31; waiting for Matt's play |
| Playtest build: developer keys off in the built app, Esc needs two presses | Built 2026-12-31 |
| Room-turn presentation (the room turns, gravity always points down on screen) | Prototype, on by default, decision 13 open |
| Jump feel presets (Today / Gentle / Middle / Snappy, J to switch) | Built, waiting for Matt's pick |
| Audio (Module 12), Steam (Module 19) | Not started |
| Tests | 974 passing (2026-12-31) |

## Current milestone

**M4 gate: external playtest.** Every milestone since M4 was built before the "is it fun?" gate ran. Nothing new starts until 2–3 outside players have played a full run.

**Approved exceptions (2026-12-30):** the movement session and the anomaly no-repeat fix run first. Poor jump feel or a repeated puzzle room would muddy the answer.

**Approved exception (2026-12-31):** G1 star chart routes, so testers can judge the hole gamble as a real choice. Built the same day.

**Approved exception (2026-12-31, Matt):** a placeholder node map look. Matt picked direction 01, Bonestell Descent, from the design exploration, and asked for it to be built next. Built the same day (`src/rendering/bonestell.py`). The other directions are filed in `docs/art/node-map-directions/` to resume later.

## This sprint (max 3 tasks)

- [ ] **1. Matt's play session (one sitting, about an hour, from source: `python main.py`).** Everything built in December waits on this. Play two or three full runs and decide:
  - **Jump preset:** Today, Gentle, Middle or Snappy (J switches while playing).
  - **Decision 13:** does the room turn or the player (V switches)?
  - **G1 star chart:** is choosing a route interesting? Do you take holes on purpose? Keep or change the defaults in `constants.py` ("Star chart routes", "Rest points").
  - **Hole odds:** should holes be riskier? Today the average hole is worth +2.5 stability (see Decisions needed).
  - **Node map look:** approve the Bonestell Descent placeholder or ask for changes.
  - **Jump arms:** approve style B (`assets/data/animations/player_puppet.json`) or ask for another.

  Done = each item has an answer (write them in chat; Claude logs them).
- [ ] **2. Lock-in session (Claude, after task 1).** Apply every answer in one go:
  - make the chosen preset the default and remove the J switch; apply any level edits Matt approves (if Snappy: The Overhang needs an edit or a shorter rotation cooldown);
  - room turns: remove the V switch and update Core Mechanic 2 in `CLAUDE.md`; player turns: delete `src/rendering/room_view.py` and its tests;
  - any hole, route or rest tuning in `constants.py`;
  - node map or arm pose changes.

  Done = all switches gone, all 14 rooms solvable (solve tests green), full suite green.
- [ ] **3. Rebuild the app and play it (Matt).** `./build/build_mac.sh`, then one full run in `dist/The Fold.app`. Done = Matt finishes a run in the built app. This closes the playtest build.

## Up next (in order)

1. **Display scaling (suggested 2026-12-31; needs Matt's go).** Matt: "the screen is too small." The window is a fixed 800×600 with no scaling, though the standing decision says the 800×600 frame is upscaled to the display. Scale the finished frame to fill a resizable window or fullscreen (F11 / Alt+Enter), letterboxed to keep 4:3, in both renderers. Game logic, levels and tests stay at 800×600. About 1 session; can run before or after the lock-in. It doesn't settle Art Bible conflict 3 (1920×1080 internal).
2. **Windows smoke test.** The GitHub Actions workflow (`.github/workflows/build-windows.yml`) is committed but not pushed. Push, start it from the Actions tab, then run the `.exe` on a real PC before testers see it.
3. **M4 playtest run.** Kit: `docs/playtest/` (`run-guide.md`, `tester-brief.md`, `observation-sheet.md`). 2–3 external testers on a built `.app`/`.exe`. Done = notes in `docs/`, go / redesign / cut decision logged in `CHANGELOG.md`.

## After the M4 gate (only on a logged "go", in order)

1. **Time-immune platforms.** A per-platform flag for movers that Time Dilation can't freeze, with a clear visual marker. Reference: Braid's objects that ignore rewind.
2. **More anomaly rooms:** 6 → 15–20, following the Puzzle Room Rules in `CLAUDE.md`.
   - Test whether rotating a room 90° preserves its solution. If it does, use rotations as cheap variety.
   - Never assume a mirrored room works: R only turns gravity counter-clockwise.
3. **Enemy spawn slots in combat rooms.** Levels mark slots with allowed enemy types; the run seed fills them from a difficulty budget set by node position.

Audio v1 and rewind also sit behind the gate.

## Decisions needed from Matt

- **Jump preset:** Today, Gentle, Middle or Snappy (sprint task 1).
- **13. Room turns or player turns** (sprint task 1). Matt leans toward the room turning with the background still.
- **Hole odds (found 2026-12-31).** Holes are a good bet, not a risk. The average hole gains +2.5 stability (50% × +15, 50% × −10); a white hole fully heals and a black one costs 1 integrity and never drops you below 1. So the smart play is to enter every hole. Simplest lever: `BLACK_HOLE_STABILITY_COST` 10 → 15 makes holes break-even. Other levers: `WHITE_HOLE_STABILITY_RESTORE`, `RUN_MAP_WHITE_HOLE_CHANCE`, `INTEGRITY_FLOOR_BETWEEN_ROOMS`.
- **Display scaling** (Up next 1): go or not.
- **level_04 doesn't need Time Dilation.** It can be solved without it, so it doesn't teach the ability as M2 intended. Redesign it, or accept it? Details in `DECISIONS_NEEDED.md`.
- **Art Bible vs code and `CLAUDE.md` (found 2026-12-31).** `docs/art/ART_BIBLE.md` disagrees with what's built in several places. Until you decide each one, agents keep the code as it is and don't build toward either side.
  1. **Amber exoskeleton glow.** `CLAUDE.md` makes amber suit glow the health/chrono display. The Art Bible says the Agent has no glow and amber means threat only. The player also carries a warm amber light today (`PLAYER_LIGHT_COLOR`). Biggest conflict: it decides how resources are shown.
  2. **Fold stability tint.** It's red today (`FOLD_TINT_*`). The Art Bible reserves warm hues for threats and makes the Fold cyan-white.
  3. **Resolution and Agent size.** The Art Bible plans 1920×1080 internal and a ~200 px Agent. The game renders 800×600 world units (decided 2026-11-05) with a 90 px player.
  4. **"Heavy, not floaty: fast fall, no long hang time."** This bears on the jump preset pick. Snappy fits it best; Today (1.67 s air time) fits it least.
  5. **Animation export.** The Art Bible says to export frames from Spine/DragonBones. The game now poses the rig at runtime (puppet). Suggest updating the Art Bible to match.
  6. **Asset folders.** The Art Bible says `assets/game/`; the code uses `assets/sprites/` and `assets/backgrounds/`. Suggest updating the Art Bible.
  7. **Screen shake.** The Art Bible specifies trauma-based shake. The camera uses intensity/duration shake (a TA-6 decision). Low priority.
- **TA Q3: software renderer scope.** Is it a CI-only fallback, or a user-facing option for older/no-GPU machines? Recommendation: CI-only now; revisit on a compatibility report.
- **TA Q4: normal map authoring.** Hand-painted, or generated from sprites? Recommendation: generated, upgrading hero sprites if quality falls short. Only matters if TA-8 happens.

## Standing decisions (constraints on all future work)

The full history with dates is in `CHANGELOG.md`. These still bind:

- **Scope**
  - Vertical slices.
  - Lean v1.0.
  - The second character (The Archivist), cult enemies and the rewind ultimate are post-launch.
- **Art through M4:** placeholders for enemies, platforms, holes and UI. Real art only for the player (puppet rig) and the existing background.
- **Run structure: randomize the run, author the puzzles.**
  - Seeds pick and order anomaly rooms; they never generate puzzle layouts.
  - No repeated anomaly room in a run while unused rooms remain.
  - Module 11 is scoped to combat rooms plus puzzle selection.
- **Movement:** Celeste is the reference, without a dash. Gravity rotation is the signature move.
- **Time mechanics:** Braid is the reference. One time idea per room; time-immune platforms come before rewind.
- **Resources**
  - Integrity carries over between rooms; chrono refills each room.
  - New runs and respawns after a death start at 3 integrity.
  - White holes restore 3 integrity; black holes take 1 but never below 1.
  - Crushing costs 1 integrity, like a fall.
  - Death costs 15 fold stability, black holes −10, white holes +15.
- **Spawns:** the player always starts resting on the surface the starting gravity points at. A "start falling" opt-out for narrative levels is not built.
- **Refused rotation:** no cost plus a tiny shake.
- **Controls:** Space/Up/W jump in every orientation in player-turn mode. The room-turn prototype removes the Up/W overlap.
- **Rendering**
  - 800×600 world units, upscaled to the display.
  - GLSL 3.30 core.
  - The software renderer must keep passing tests.
- **Cross-platform:** one codebase, developed on Mac. Native Mac + Windows packaging is deferred to ship prep (see Pre-ship). Keep code portable.
- **Steam:** deferred until the game has art.

## Known bugs and open items

- **Up/W doubles as move and jump** in horizontal gravity (player-turn mode only). Deliberately left as is; goes away if the room turns.
- **Helmet sprite files** referenced in `constants.py` don't exist. Cosmetic; placeholders render.
- **Amber exoskeleton glow** isn't implemented. Needs the `EXOSKELETON_GLOW_PATH` reference art (exoskeleton lit on black). With the puppet rig, the path must follow the parts.
- **level_06's RIGHT-gravity zone has no enemies.** Enemy patrol is x-axis only. Fix when enemy AI supports directional patrol.
- **Parallax placeholder ghosting.** The ship appears in both the blurred sky layer and the sharp far layer and drifts apart.
  - Deferred until layered art exists: drop `sky`/`far`/`mid` PNGs into `assets/backgrounds/layers/` (no code change).
  - Interim option: render `background.png` as one sharp layer (~15 min).
- **Run balance after G1 (unplayed).** A combat-only route can earn up to 8 rewards (was 4), a route can skip every hole, and integrity now carries over (harder). Check runs are still winnable and tense.
- **Enemy balance under faster presets.** Enemies keep their speed while the player gets faster, and knockback was not retuned.
- **Size budget**
  - `src/rendering/camera.py` is 324 lines (over the 300 cap).
  - `main.py` is 728 lines: allowed as orchestrator, but it still holds some flow logic.
- **Unused imports** in 8 untouched modules. Harmless; one-minute cleanup in a refactor session.
- **`dist/` app was rebuilt 2026-12-31** before the node map look. Rebuild after the lock-in (sprint task 3).
- **Built app writes its save and logs inside the `.app`.** Fine for testers; fixed in pre-ship work.

## Risks

1. **Cadence.** 19 modules at 3 hr/week is multi-year. The M4 gate exists to avoid sinking that time into an unproven loop.
2. **Art pipeline.** AI-generated frames drifted between poses. The puppet rig solves this for the player. Enemies and environments still need a consistent approach.
3. **Procgen.** "Valid in 2+ gravity orientations" is the hardest algorithmic piece. Hand-authored templates first; puzzle layouts are never generated.
4. **Untested fun.** Everything since M4 was built ahead of the gate. Playtest results may invalidate some of it.

## Backlog (parked, not commitments)

- **Characters and enemies**
  - Cult enemies (Witness, Ordained, Architect).
  - Archivist and Diplomat characters.
  - Closed Loop rewind ultimate.
- **Audio:** audio engine; spatial audio.
- **Platform:** controller rumble; Steam integration.
- **Meta-progression:** Codex.
- **Visuals**
  - Amber glow overlay.
  - Puppet Session B: gravity-rotation brace, ability, hit and death clips.
  - Node map visual upgrade: an animated journey from ship or planet surface out into space. Bonestell Descent (01) is the current placeholder. Resume from `docs/art/node-map-directions/` (README lists every direction and evolution with costs; Claude's pick was 04a Painted Well with 04b's echo trail and 01c's crease, and 08c Journey Strip as the long-term journey).
- **Tooling:** level pathfinding validator. A BFS that simulates movement (4 gravities, jump arcs, moving platforms) from spawn to goal. Needed when combat-room generation ships. Scripted solve tests cover authored rooms today.
- **TA-8:** normal maps and emissive mask (post-launch candidate).

### Pre-ship platform work (native Mac + Windows from one codebase)

- **Save/log location.** Frozen builds write `save.json` and `logs/` next to the executable, which on Mac is inside the `.app`. Move them to:
  - `~/Library/Application Support/The Fold` on Mac;
  - `%APPDATA%\The Fold` on Windows.

  About 15 lines, isolated.
- **Packaging session.**
  - Native arm64 Python environment. The current Anaconda is Intel, so builds are x86_64 and macOS warns "Intel support ending". Update `CLAUDE.md`'s environment rule when this changes.
  - GitHub Actions builds for Windows x64 and macOS arm64.
  - Windows build as a folder, not a single `.exe` (for Steam).
  - Mac code signing.

### Design ideas parking lot (unscoped)

- **Chrono degradation across levels.** Cumulative chrono use lowers the reserve cap or regen rate for later levels, creating a spend-now vs. protect-for-later arc.
- **Environmental black holes / disrupted pixels.** Small holes corrupt nearby pixels and geometry. Cosmetic first, gameplay consequences later.
- **Cross-room consequences.** What you do in one anomaly room alters a later node (a design friend's Braid note). Ask which Braid moment they meant before scoping. Needs per-run flags on `RunState`.

## Last session

- **Date:** 2026-12-31
- **Did:**
  - Playtest build code: developer keys off in the built app, Esc confirm, two-column node map with the build panel, Mac app rebuilt, route stats tool, Windows CI workflow (not pushed).
  - Node map design exploration (10 directions, 15 evolutions, filed in `docs/art/node-map-directions/`); Matt picked 01 Bonestell Descent as the placeholder and it's built.
  - Earlier the same day: G1 star chart routes, health carry-over, agent docs.
- **Tests:** 974 passing.
- **Not pushed:** 6 commits, including the Windows workflow.
- **Next up:** Matt's play session → lock-in → rebuild and play the app → Windows smoke test → M4 playtest. Display scaling can slot in any time Matt says go.
