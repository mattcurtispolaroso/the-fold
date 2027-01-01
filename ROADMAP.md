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

## Where the project is (2027-01-01)

A complete 9-node run is playable from start screen to win or "RUN OVER", routed through a painted star chart, in a sharp 16:9 HD frame (Retina via pygame-ce), with an in-game menu and build screen. The playtest build is rebuilt and waiting for Matt's run in the built app; then the outside playtest. Nothing has been played by outside players yet.

| Area | State |
|---|---|
| Physics: 4 gravity orientations, coyote time, jump buffer, variable jump, corner correction, fixed 60 Hz step | Done |
| Simulation: `World.step(InputFrame)`, snapshot/restore, determinism tests | Done |
| Levels: 8 combat levels, 7 anomaly rooms, gravity zones, moving platforms, time-immune platforms. Every room has a scripted solve test. | Done; time-immune platforms and Two Clocks built 2026-12-31, waiting for Matt's play |
| Run loop: star chart route choice (G1), optional hole encounters, rest points, reward pick-1-of-3, death/win screens, save + meta-progression | Done; routes approved by Matt 2026-12-31 |
| Resources: `anchor_integrity` (carries over between rooms, built 2026-12-31), `chrono_reserve`, `fold_stability` | Done |
| Enemies: Temporal Echo, Fold Predator, The Anchored (fixed in level JSON) | Done |
| Items: 1 ability (Time Dilation), 6 modifiers, 3 artifacts, 3 resonances (JSON) | Done |
| GPU renderer: parallax, lights, post stack, distortion, feel framework, particles. A software fallback is kept green. | Done |
| Player animation: cut-out puppet (idle, walk, jump, land) | Done; arm pose approved 2026-12-31 |
| Node map: full window, Bonestell Descent look after the mockup (placeholder) | Approved by Matt 2027-01-01 |
| In-game menu (Esc): build-forward pause (approach E, Matt's pick from `docs/art/menu-directions/`): the whole build as plates beside Resume / Quit | Rebuilt to mockup fidelity 2027-01-01 (self design review: `docs/art/menu-directions/review_E_*.png`); waiting for Matt's play |
| Playtest build: developer keys off in the built app; app rebuilt 2027-01-01 | Waiting for Matt's run in the built app |
| Room-turn presentation (the room turns, gravity always points down on screen) | Locked 2026-12-31 (Matt); V switch removed |
| Jump feel | Glide locked 2026-12-31; presets and J switch removed |
| Audio (Module 12), Steam (Module 19) | Not started |
| Display: resizable window, fullscreen (F11 / Alt+Enter), 1920×1080 16:9 frame letterboxed; world units ×2; Retina via pygame-ce | Done; sharp (Matt, 2027-01-01) |
| Tests | 1017 passing (2027-01-01) |

## Current milestone

**M4 gate: external playtest.** Every milestone since M4 was built before the "is it fun?" gate ran. Nothing new starts until 2–3 outside players have played a full run.

**Approved exceptions (2026-12-30):** the movement session and the anomaly no-repeat fix run first. Poor jump feel or a repeated puzzle room would muddy the answer.

**Approved exception (2026-12-31):** G1 star chart routes, so testers can judge the hole gamble as a real choice. Built the same day.

**Approved exception (2026-12-31, Matt):** a placeholder node map look. Matt picked direction 01, Bonestell Descent, from the design exploration, and asked for it to be built next. Built the same day (`src/rendering/bonestell.py`). The other directions are filed in `docs/art/node-map-directions/` to resume later.

**Approved exception (2026-12-31, Matt):** the HD frame (Up next 2) runs before the outside playtest, so testers see the game at full sharpness.

**Approved exception (2026-12-31, Matt):** time-immune platforms are the next Claude session ("add this to the next session"). They don't depend on the play session answers.

## This sprint (max 3 tasks)

- [ ] **1. Matt's play session (one sitting, about an hour, from source: `python main.py`).** Everything built in December waits on this. Play two or three full runs and decide:
  - ~~**Jump preset:**~~ **Answered 2026-12-31: Glide** (locked; J switch removed).
  - ~~**Decision 13:**~~ **Answered 2026-12-31: the room turns.**
  - ~~**G1 star chart:**~~ **Answered 2026-12-31: choosing a route is interesting.** Defaults kept.
  - ~~**Node map look:**~~ **Answered 2027-01-01: the rebuilt node map looks better** (approved as the placeholder).
  - **Time-immune platforms:** does Two Clocks teach the idea? Does the striped marker read? (Reach it through holes; it's one of 7 rooms.)
  - ~~**Display scaling:**~~ **Answered 2027-01-01: the screen looks sharp** (HD frame + pygame-ce).
  - ~~**Jump arms:**~~ **Answered 2026-12-31: current pose style approved.**

  Done = each item has an answer (write them in chat; Claude logs them).
- [x] **2. Lock-in session (Claude).** Done 2026-12-31 for the preset and room turn (route/rest tuning waits for Matt's star chart answer). Apply every answer in one go:
  - make the chosen preset the default and remove the J switch; apply any level edits Matt approves (if Snappy: The Overhang needs an edit or a shorter rotation cooldown);
  - room turns: remove the V switch and update Core Mechanic 2 in `CLAUDE.md`; player turns: delete `src/rendering/room_view.py` and its tests;
  - any route or rest tuning in `constants.py` (hole tuning is postponed, see Later);
  - node map or arm pose changes.

  Done = all switches gone, all 14 rooms solvable (solve tests green), full suite green.
- [ ] **3. Rebuild the app and play it (Matt).** `./build/build_mac.sh`, then one full run in `dist/The Fold.app`. Done = Matt finishes a run in the built app. This closes the playtest build.

## Up next (in order)

0. ~~**Time-immune platforms**~~ **Built 2026-12-31** (approved exception). Movers with `"time_immune": true` ignore Time Dilation; steel with dark bars, both renderers. New room Two Clocks (`anomaly_07`). Matt: try it in the play session (hole rooms are picked at random; Two Clocks is one of 7).
1. ~~**Display scaling**~~ **Built 2026-12-31** (Matt's go). Resizable window that opens sized to the desktop, F11 / Alt+Enter fullscreen, the 800×600 frame letterboxed to 4:3 in both renderers. Logic, levels and tests unchanged. Matt: check it in the play session.
2. ~~**HD frame: approach 2**~~ **Built 2026-12-31 (a, b, d; c deferred).** Follow the HD hand-drawn norm (Hollow Knight, Cuphead): a 1920×1080 16:9 reference frame, world units separate from pixels, rendered at the display's real resolution. Fixes the pixelated fullscreen and gives the node map room to match the mockup. Plan and checks in `DECISIONS_NEEDED.md`. About 5–6 sessions, each ending playable; refactor sessions carry no features.
   - **a. World ×2 (refactor).** Every size, speed and level coordinate doubles (tiles 40 → 80, player 64×96 → 128×192). Camera still shows the same world, so it plays identically. A golden test replays every room's solve run and checks each position is exactly double.
   - **b. 16:9 frame at 1920×1080.** Menus, HUD and the node map laid out at 1920×1080 with fonts at full size; the node map rebuilt toward the mockup. The camera shows 2133×1200 world units (same height as today, a third wider). Display letterboxes 16:9 (thin bars on 16:10 Macs).
   - **c. Native resolution.** Retina output done (pygame-ce, 2026-12-31). Suggested next: size the world buffers (2133×1200) to the window's real pixels, and draw menus at 2× (today 1920×1080, stretched 1.8× in fullscreen on a Retina Mac). About 1–2 sessions; the light and distortion passes need their world-to-pixel mapping reworked.
   - **d. Rooms for the wider view.** Widen the 7 puzzle rooms so you can't see past their walls; check the 8 combat rooms; every solve test green; rebuild the app.
   - Needs first: the jump preset pick (else all four presets are converted), then the lock-in.
   - Costs: delays the outside playtest by the same 5–6 sessions.
3. ~~**In-game menu with a build screen**~~ **Built 2027-01-01.** Esc in play or on the star chart: Resume / Build / Quit; Saul Bass-style title card over the frozen frame, blueprint build sheet. Matt: check the look in play. Was: The build list (abilities with costs, modifiers, artifacts) left the node map so the chart gets the whole window. It needs its own screen, reached from a menu (pause menu on Esc / a menu key, on the node map and in play). The panel drawing already exists (`src/rendering/build_panel.py`, `PANEL_RECT`). Scope: menu with Resume / Build / Quit, the build screen, and keeping Esc-twice-to-quit working. About 1 session. Needs: should the playtest build have it (testers can no longer see their items)?
4. **M4 playtest run.** Kit: `docs/playtest/` (`run-guide.md`, `tester-brief.md`, `observation-sheet.md`). 2–3 external testers on the built Mac `.app` (Windows waits for ship prep, Matt 2026-12-31, so testers need a Mac). Done = notes in `docs/`, go / redesign / cut decision logged in `CHANGELOG.md`.

## After the M4 gate (only on a logged "go", in order)

Order set by Matt on 2026-12-31. Estimates are ~3 hr sessions.

### 1. Content (G6), ~10–14 sessions, can interleave with 2 and 3

- [ ] **6a. Anomaly rooms 6 → 15–20**, about 3 rooms per session (~4 sessions). Puzzle Room Rules in `CLAUDE.md` apply: one idea per room, one intended solution, a scripted solve test, no random enemies. Ideas to draw from: time-immune platforms, dilation timing, rotation order, gravity zones, crushing hazards. Done = each new room has a passing solve test and the picker still never repeats a room while unused ones remain.
- [ ] **6b. Rotated rooms as variety** (1 session). Test whether each room rotated 90° still passes its solve test; add the ones that do to the picker. Never assume a mirrored copy works (R only turns counter-clockwise). Done = a list of which rooms rotate, with tests for each rotated copy used.
- [ ] **6c. Enemy spawn slots** (2 sessions). Combat levels mark slots (position, allowed enemy types); the run seed fills them from a difficulty budget set by depth. Today's fixed enemies become slots. Done = same seed gives the same enemies, budget rises with depth, no enemy ever spawns off a slot, determinism tests green.
- [ ] **6d. More combat rooms** (2–3 sessions). 8 → 12–16 so a run rarely repeats one. Done = `COMBAT_LEVELS_PER_TIER` pools widened, each room reachable in play, solve tests green.
- [ ] **6e. Second biome** (2–3 sessions, needs Matt's art direction first). A new backdrop and tile set for the back half of the run. Done = depths 5–8 use the new biome in both renderers.

### 2. Meta-progression that matters (G7), ~4–5 sessions

Today `save.json` only keeps stats (runs, wins, best stability, best depth), and every item has an `unlocked_by` field that is always null.

- [ ] **7a. Unlocks into the item pool** (2 sessions). Some items start locked; conditions live in the item JSON (`unlocked_by`: e.g. "reach depth 5", "win a run", "enter 3 holes"). Offers only draw from unlocked items. The run-over screen announces new unlocks. Save version 1 → 2 with migration so old saves keep their stats. Done = a fresh save offers only the starter pool, meeting a condition unlocks the item for the next run, old saves load.
- [ ] **7b. Run history and the Fold Watch across runs** (1 session). A records screen from the start menu: past runs, best depth, how each ended. Done = screen shows the last 10 runs, persists across launches.
- [ ] **7c. Codex** (1–2 sessions, text from Matt). Entries appear as you first meet enemies, holes, items and rooms, with short Rovelli-flavoured notes. Done = entries unlock on first encounter and persist.
- Decided (Matt, 2026-12-31): unlocks give new options only, never permanent power, so the physics stays the same every run.

### 3. Singularity pressure v2 (proposed 2026-12-31, ~2–3 sessions)

Matt: powers should weaken in every room as the run nears the singularity. Much of this already exists: `singularity_pressure` (0 at the first node, 1 at the last) cuts chrono regen to 33%, doubles Time Dilation's cost, raises gravity to 1.5×, and limits rest heals late. v2 makes it a designed, visible system:

- [ ] **Pressure curve as data.** A per-depth table in `constants.py` instead of a straight line, so the early run feels expansive and the last two depths feel desperate.
- [ ] **More levers.** Time Dilation lasts less, gravity rotation costs more, off-default gravity drains faster. Every future ability gets a pressure factor by default, so new abilities inherit the rule.
- [ ] **Make it felt and seen.** Powers visibly weaker (shorter dilation ripple, strained rotation), and the node map shows how strong powers will be at the next depth. Fixed by depth and always shown, never random, so the Physics Rule holds.
- [ ] **Solve tests at full pressure.** Gap found 2026-12-31: solve tests run at pressure 0, but late rooms play at 1.5× gravity. Every room that can appear late must pass at the pressure it can appear at.
- Done = curve and levers tunable in one place, every room's solve test passes at its worst-case pressure, Matt confirms late runs feel constrained.
- The singularity node itself (pressure at its peak) could later get a dedicated finale room; parked.

### Later (postponed by Matt 2026-12-31, not ordered yet)

- **Merchant and run currency.** Earn currency through risk, spend on items or healing. Wanted, later in the roadmap.
- **Abilities 2 and 3 + the ultimate** (Gravity Anchor, Fold Burst, Dead Reckoning). Open question first: can the player ever defeat an enemy? Risk: new abilities may open shortcuts in puzzle rooms built before them (solve tests prove the intended solution works, not that nothing else does), so recheck every room when they land.
- **Readable holes and hole odds.** Matt isn't sure how to handle holes yet. The odds finding stays in Decisions needed.
- **First-run teaching** (one of the last modules). Build it once the game's end state is known, so we know how much to show and how much to leave for players to discover.

Audio v1 and rewind also sit behind the gate.

## Decisions needed from Matt

- **Hole odds (found 2026-12-31; postponed by Matt the same day).** Holes are a good bet, not a risk. The average hole gains +2.5 stability (50% × +15, 50% × −10); a white hole fully heals and a black one costs 1 integrity and never drops you below 1. So the smart play is to enter every hole. Simplest lever: `BLACK_HOLE_STABILITY_COST` 10 → 15 makes holes break-even. Other levers: `WHITE_HOLE_STABILITY_RESTORE`, `RUN_MAP_WHITE_HOLE_CHANCE`, `INTEGRITY_FLOOR_BETWEEN_ROOMS`.
- **level_04 doesn't need Time Dilation.** It can be solved without it, so it doesn't teach the ability as M2 intended. Redesign it, or accept it? Details in `DECISIONS_NEEDED.md`.
- ~~**Retina output**~~ **Done 2026-12-31 (Matt: "let's do pygame-ce").** The project now uses pygame-ce; the GPU window draws at the screen's real pixels (2880×1620 windowed, 3456×1944 fullscreen on Matt's Mac).
- **Puzzle rooms in 16:9:** they're framed (hull past the walls), not widened. Widen any you'd like to feel roomier; each needs its solve test rechecked.
- **Game-wide fonts (found 2027-01-01):** no main font file exists, so most screens use pygame's default face. Use Jost / Courier Prime (now in `assets/fonts/`) everywhere? Recommendation: yes, one pass with the design review. Details in `DECISIONS_NEEDED.md`.
- **Art Bible vs code and `CLAUDE.md` (found 2026-12-31).** `docs/art/ART_BIBLE.md` disagrees with what's built in several places. Until you decide each one, agents keep the code as it is and don't build toward either side.
  1. **Amber exoskeleton glow.** `CLAUDE.md` makes amber suit glow the health/chrono display. The Art Bible says the Agent has no glow and amber means threat only. The player also carries a warm amber light today (`PLAYER_LIGHT_COLOR`). Biggest conflict: it decides how resources are shown.
  2. **Fold stability tint.** It's red today (`FOLD_TINT_*`). The Art Bible reserves warm hues for threats and makes the Fold cyan-white.
  3. ~~**Resolution and Agent size.**~~ **Decided 2026-12-31 (Matt): approach 2,** a 1920×1080 16:9 reference frame, world ×2 (player 128×192 units). Built 2026-12-31; Retina output still open.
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
- **Meta-progression:** unlocks add new options (items into the pool, Codex), never permanent power (decided 2026-12-31).
- **Spawns:** the player always starts resting on the surface the starting gravity points at. A "start falling" opt-out for narrative levels is not built.
- **Refused rotation:** no cost plus a tiny shake.
- **Controls:** Space/Up/W jump in every orientation in player-turn mode. The room-turn prototype removes the Up/W overlap.
- **Rendering**
  - World units 2× the original 800×600 ruler; camera shows 2133×1200 units; menus and HUD in a 1920×1080 frame; letterboxed 16:9 to the display (HD frame, 2026-12-31).
  - GLSL 3.30 core.
  - The software renderer must keep passing tests.
- **Cross-platform:** one codebase, developed on Mac. Native Mac + Windows packaging is deferred to ship prep (see Pre-ship). Keep code portable.
- **Steam:** deferred until the game has art.

## Known bugs and open items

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
- **Solve tests ignore singularity pressure.** They run at pressure 0, but rooms late in a run play at up to 1.5× gravity. Fixed as part of Singularity pressure v2.
- **Validation can eject the player outside the level.** When the player is stuck in geometry, the nearest free spot it finds can lie past the level edge, which then counts as a fall. Seen once while building Two Clocks (the trigger is fixed). Worth bounding the search to the level in a refactor session.
- **Software renderer: other plain surfaces may carry the macOS window's alpha.** The display frame is fixed (24-bit); `surfaces["world"]` (rotation zoom) and the turned-room surface in `main.py` are still plain Surfaces. Check in the software renderer on a Mac if ever user-facing (TA Q3).
- **`dist/` app rebuilt 2026-12-31** with pygame-ce; launched and ran.
- **First launch of the built app takes ~30 s** (Rosetta translating the Intel build's new libraries); later launches ~2 s. Goes away with the native arm64 build (Pre-ship packaging).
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
  - **Windows smoke test** (deferred to ship prep, Matt 2026-12-31). The manual workflow `.github/workflows/build-windows.yml` is already pushed but has never run: start it from the Actions tab, then run the build on a real PC.
  - Windows build as a folder, not a single `.exe` (for Steam).
  - Mac code signing.

### Design ideas parking lot (unscoped)

- **Chrono degradation across levels.** Cumulative chrono use lowers the reserve cap or regen rate for later levels, creating a spend-now vs. protect-for-later arc.
- **Environmental black holes / disrupted pixels.** Small holes corrupt nearby pixels and geometry. Cosmetic first, gameplay consequences later.
- **Cross-room consequences.** What you do in one anomaly room alters a later node (a design friend's Braid note). Ask which Braid moment they meant before scoping. Needs per-run flags on `RunState`.

## Last session

- **Date:** 2027-01-01
- **Did:**
  - In-game menu (Esc in play and on the star chart): Resume / Build / Quit, Saul Bass-style title card, blueprint build screen. App rebuilt.
  - Checked Matt's report that dilation and rotation can't combine: they do in every case (likely chrono running out); no change, per Matt.
  - Core docs brought up to date (AGENTS.md: pygame-ce, keys, test count; standing rule to keep the core docs current).
  - Before that (2026-12-31): lock-in, HD frame, full-window node map, pygame-ce.
- **Tests:** 1017 passing.
- **Pushed:** up to the roadmap update after pygame-ce; the menu and doc updates are committed locally.
- **Next up:** Matt's run in the built app (menu, build screen, Two Clocks, level_04) → M4 playtest (Mac testers). Native resolution (Up next 2c) suggested for after the playtest, waiting for Matt's answer.
