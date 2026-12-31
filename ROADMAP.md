# The Fold: Roadmap

Written 2026-10-31 after a repo review. Estimates are rough and assume one ~3 hr session per week. Overnight Claude Code runs can compress them.

## Vision
A retrofuturistic 1962 roguelite platformer where you bend gravity and time, and every black/white hole is a committed gamble. Powers weaken as you near the singularity. Physics never changes, so players can master it.

## Status review (as of 2026-11-01)

**Where the project actually is:** solid physics foundation, Player entity with two resources, one ability (Time Dilation), three levels. Not yet a game — no enemies, no combat, no win/lose loop.

| Area | State |
|---|---|
| Module 1 Physics (4 gravity orientations, coyote, variable jump, 60hz timestep) | Done |
| Module 2 Level architecture (JSON levels, moving platforms, 3 levels, boundary system) | Done |
| Module 3 Camera (follow, bounds, shake, re-centre on rotate) | Done |
| Stability infra (crash handler, 3 logs, watchdog, level fallback, entity caps) | Done |
| src/entities/player.py (Player dataclass, chrono_reserve, serialisable) | Done |
| Time Dilation ability (E key, freezes platforms 3s, costs 25 CR) | Done |
| Module 13 Sprite/animation (~70%) | 3 player sprites. Helmet sprites absent. No `EXOSKELETON_GLOW_PATH` |
| Modules 4-12, 14-19 | Not started |
| Tests | 289 passing (2026-11-01) |

## Strategy
Stop building by layer. Build **thin vertical slices**, each ending in something playable, and put a go/no-go "is the loop fun?" gate after the first full run (M4). Content breadth (items, enemies, procgen, polish) comes only after that gate.

## Current milestone
**M4 gate — external playtest** (next). Every milestone since M4 was built before the "is it fun?" gate ran. Tech-art and engine foundations are now done; nothing else should start until 2–3 outside players have played a full run. (Rewind/Audio sit behind this gate.) **Two exceptions, approved 2026-12-30:** the movement session and the anomaly no-repeat fix run first, because poor jump feel or a repeated puzzle room would muddy the "is it fun?" answer.

**M4: First Run**

## Milestones

**M0. Re-baseline** ✅ Done 2026-10-31

**M1. Feel** ✅ Done 2026-11-01
- Fixed 60hz timestep with accumulator ✅
- C2: unified bounds into collision system via boundary_rects() ✅
- C3: fixed fallback rect swap for horizontal gravity ✅
- Rotation flash overlay ✅
- animation.py split under 300 lines (helmet.py extracted) ✅
- levels 02 and 03 require rotation to solve ✅
- TAB level cycling ✅
- QA checklist updated and ticked ✅

**M2. First Toy** ✅ Done 2026-11-01
- Player dataclass refactor, serialisable to dict ✅
- `chrono_reserve` resource with movement-driven regen (15/s moving, 0/s idle) ✅
- Time Dilation ability — E key, 3s platform freeze, 25 CR cost, 2s cooldown ✅
- Amber glow overlay driven by `chrono_reserve` — deferred to art update (needs `EXOSKELETON_GLOW_PATH`)
- level_04 "Frozen Gate": 640px gap + speed-10 moving platform — unsolvable without Time Dilation ✅
Done when: a level exists that cannot be solved without dilating something. ✅

**M3. First Fight** ✅ Done 2026-11-01
- Temporal Echo patrol placeholder ✅
- `anchor_integrity` 3-hit pool, fall damage ✅
- Hit detection, knockback, i-frames (`src/systems/combat.py`) ✅
- Integrity 0 → level resets (winnable + losable) ✅
- Time Dilation freezes enemy ✅
Done when: an arena room is winnable and losable, and dilation changes how you fight. ✅

**M4. First Run** (8-12 sessions): the make-or-break slice
- M4a — fold_stability resource + RunState + start screen (in progress)
  - [x] `RunState` dataclass (fold_stability, node, seed, is_active) ✅
  - [x] `fold_stability` depletes 20/death; run ends at 0 ✅
  - [x] Fold tint: red overlay, alpha scales 0→110 as stability drops below 80 ✅
  - [x] Start screen ("THE FOLD / Press ENTER to begin") ✅
  - [x] `game_state` machine: "start" / "playing" ✅
- M4b — node map, hole encounters, death/win screens
  - [x] 5-node run: combat → hole → combat → hole → singularity ✅
  - [x] Node map screen (text list, current node highlighted) ✅
  - [x] Hole encounter resolve screen (phase 1 neutral, phase 2 reveals black/white) ✅
  - [x] White hole: +5 fold_stability, restore anchor_integrity ✅
  - [x] Black hole: -15 fold_stability, -1 anchor_integrity ✅
  - [x] Death screen with nodes/deaths/stability stats ✅
  - [x] Win screen (singularity reached) ✅
Done when: a ~10 min run from start to singularity or death is completable. **Gate:** external playtest. Is it fun? Go / redesign / cut.

**M5. Content Alpha** (in progress)
- M5a — Run Build System ✅ Done 2026-11-01
  - [x] EventBus + AbilitySlot framework (zero behaviour change) ✅
  - [x] 6 modifiers, 3 artifacts, 3 resonances in JSON ✅
  - [x] ItemManager — subscribes owned items to event bus, internal cooldowns, resonance detection ✅
  - [x] Reward flow — pick-1-of-3 after combat rooms and white holes, seeded offers, Paradox artifacts ✅
  - [x] Session 4 tuning pass ✅ — white hole no longer gives reward screen (resource restore is the reward); PARADOX_OFFER_CHANCE 25% → 15%
- M5b — Fold Predator enemy ✅ Done 2026-11-01
- M5c — Anomaly rooms ✅ Done 2026-11-02 — 3 hand-authored rooms (physics gate, RIGHT-gravity navigation, UP-gravity overhead), seeded picker, wired into hole node flow; expanded to 6 rooms post-M8 (3 added in commit 47d360d)
- M5d — HUD ✅ Done 2026-11-01 — integrity pips + chrono bar + dilation status; gravity label removed from production HUD
- M5e — The Anchored enemy ✅ Done 2026-11-01 — wander/stutter AI, frozen by Time Dilation, no-op on gravity rotate
- Audio v1 — deferred

**M6. Polish Beta** ✅ Done 2026-11-02
- Variable gravity: singularity pressure + per-level multiplier ✅
- Gravity zones: local fields that snap direction or scale strength ✅
- Gravity drain + snap-back: chrono drains off-default gravity, snaps back at 0 ✅
- Hard landing damage: impact above threshold costs 1 integrity ✅
- VFX pass: rotation burst, hit spark, landing dust (visual tuning deferred — see Needs revisit) ✅
- Rotation cinematic: zoom-in → hold → zoom-out (1.08× / 0.18s) ✅

**M7. Ship prep** ✅ Done 2026-11-02
- M7a: Save + meta-progression — `SaveManager`, `MetaProgress` dataclass, atomic write, corruption recovery ✅
- M7b: Second character (The Archivist) — deferred to backlog
- M7c: Mac + Windows PyInstaller builds — `build/the_fold.spec`, `build/build_mac.sh`, `build/build_windows.bat` ✅

**M8 — Playtest Pass** ✅ Done 2026-11-02
- M8a: Stability rebalance — death cost 20→15, black hole 15→10, white hole restore 5→15 ✅
- M8b: Enemy data pass — EnemyDef in level JSON; Temporal Echo back in combat rooms; varies by node ✅
- M8c: Extend run to 9 nodes — 4 combat + 4 hole + singularity; 4 new level files (05-08); pressure curve validated ✅

**M8-post. Bug fixes + audit (between M8 and M9)** ✅ Done 2026-11-05
- Adversarial game-dev audit — 12 bugs fixed (AbilitySlot chrono floor, knockback gravity-aware, animation walk/land fixes, moving platform float precision, rotation cooldown constant). Tests in `tests/test_audit_fixes.py`. ✅
- AIR_DECEL increased 0.1 → 0.25 — reduces floaty lateral drift ✅
- Hard landing visual feedback — directional camera punch + red impact flash on HARD_LAND_VELOCITY hit ✅
- Death cause tracked and shown on death screen ✅
- 3 additional anomaly rooms added (now 6 total) ✅
- Test suite refactored — `test_core.py` split into 6 focused domain files; 2 redundant duplicate test classes removed ✅
- `JUMP_ANTICIPATION` dead animation state deleted — enum value and sprite loading removed (closes adversarial audit item 6) ✅
- `TIME_DILATION_COOLDOWN` renamed to `TIME_DILATION_POST_EFFECT_WAIT` + `total_recharge` property added to `AbilitySlot` (closes adversarial audit item 12) ✅
- Ability combination test coverage filled — 7 new tests in `TestAbilitySlotCombinations` (closes adversarial audit item 13) ✅

**TA — Tech Art Pipeline** ✅ Built 2026-11-05 (TA-0–TA-7; TA-8 optional/post-launch). Vertical-slice sign-off pending Matt's in-game review.

## This sprint (max 3 tasks)
- [x] (signed off by Matt 2026-11-07, see `qa_checklist.md`) QA pass on the GPU build: play a full run against the qa_checklist sections added 2026-11-05 (TA-2…TA-7, Engine Sessions 1–3). Done = every item ticked or filed as a bug; vertical slice signed off or rejected.
- [x] (done 2026-12-30) Decision + data cleanup: decide crush damage; fix levels 05–08 spawn y 790→772. Done = decisions logged, navigability tests green, no respawn nudge needed (test: spawn valid without correction).
- [ ] **Movement session (Celeste reference).** Built 2026-12-30, waiting for Matt to pick a preset (J switches while playing; results in `SUMMARY.md`). Brief: `MOVEMENT_SESSION_BRIEF.md`. Three parts:
  - Retune the jump. `PEAK_GRAVITY_MULT` is 2.5, so gravity gets *stronger* at the peak; Celeste halves it there while jump is held. A full jump lasts about 1.65 s. Halving peak gravity alone would stretch it to about 2.4 s, so retune gravity, `JUMP_SPEED` and `MAX_MOVE_SPEED` together. Hold jump height near the current ~223 px so existing rooms stay close to solvable.
  - Add jump corner correction: clipping a corner with the head nudges the player around it, in all 4 gravity orientations.
  - Recheck all 14 rooms (8 levels, 6 anomaly) against the new arc, including `HARD_LAND_VELOCITY` damage.

  No dash: gravity rotation is the signature move. Done = Matt signs off the feel in play, all 14 rooms confirmed solvable, tests green.

### Up next (in order)
- [x] (done 2026-12-30) **Anomaly no-repeat fix.** `pick_anomaly_room` picked with repeats allowed, so about 72% of runs showed the same room twice (4 slots, 6 rooms). Done = a seeded run never repeats an anomaly room while unused rooms remain; determinism test still passes.
- [ ] **Playtest build.** Brief: `PLAYTEST_BUILD_BRIEF.md`. Run after the movement session and its follow-up. Developer keys off in the built app, Esc needs two presses, two-column node map (decided 2026-11-07), health carries over between rooms (decision 12), fresh app build. Done = Matt plays a full run in the built app.
- [ ] M4 playtest run (kit written 2026-12-30: `docs/playtest/`): clear the build blockers in `run-guide.md`, then 2–3 external testers on a built .app/.exe. Done = notes in docs/, go / redesign / cut decision logged.

### After the M4 gate (only if it's a go, in order)
1. **Time-immune platforms.** A per-platform flag for movers that Time Dilation can't freeze, with a clear visual marker. Reference: Braid's objects that ignore rewind.
2. **More anomaly rooms:** 6 → 15–20, following the Puzzle Room Rules in `CLAUDE.md`. Test whether rotating a room 90° preserves its solution; if it does, use rotations as cheap variety. Don't assume mirrored rooms work, because R only turns gravity counter-clockwise.
3. **Enemy spawn slots in combat rooms.** Levels mark slots with allowed enemy types; the run seed fills them from a difficulty budget set by node position.

## TA milestone track (tech art pipeline)

Full plan in `docs/tech-art-plan.md`. Runs alongside the M-series. Each TA module is one autonomous session.

| Module | Description | Status |
|---|---|---|
| TA-0 | GPU backend foundation (ModernGL context, software fallback, triangle) | ✅ Done |
| TA-1 | Sprite batch + atlas loader | ✅ Done |
| TA-2 | Parallax layer system (5 FBOs, per-layer scroll) | ✅ Done |
| TA-3 | 2D light buffer (ambient + point/spot lights per level) | ✅ Done |
| TA-4 | Post-processing stack v1 (bloom, vignette, grain, LUT) | ✅ Done |
| TA-5 | Fold distortion + gravity flip (screen-space warp, rotation bend) | ✅ Done |
| TA-6 | Feel framework (hitstop, sprite flash, squash/stretch, accessibility toggle) | ✅ Done |
| TA-7 | GPU particles (instanced quad draw, visual upgrade) | ✅ Done |
| TA-8 | Normal maps + emissive mask (optional, post-launch candidate) | — |

**Vertical slice acceptance (end of TA-5):** level_01 renders with 5 parallax layers, 3 point lights, bloom, vignette, grain, Fold distortion on rotation. 60fps on dev Mac. Software fallback passes all existing tests unchanged.
**Status 2026-11-05:** all items built. GPU frame ≈3ms on the dev Mac; 723 tests pass. Deviations: bloom is threshold-based (no emissive mask until TA-8); foreground layer empty (no art). Rotation-cinematic zoom now works on the GPU path. Awaiting Matt's in-game review.

**Open decisions (see `docs/tech-art-plan.md` §5):**
- Q3: Is the software renderer CI-only or a user-facing option for older/no-GPU machines?
- Q4: Normal map authoring — hand-painted or algorithmically generated from sprites?
- ~~Q5: CRT/halation pass~~ — decided: toggle wired in TA-4, shader is a pass-through stub
- ~~Q6: Parallax art for TA-2 testing~~ — decided: procedural split (see Decisions log)

## Needs revisit
- ~~Engine audit (2026-11-05)~~ all 3 follow-up sessions ✅ done (`docs/engine-audit-2026-11-05.md`, `SUMMARY.md`). Remaining: playtest the feel changes (input now applied at next 60 Hz step).
- ~~VFX particles visual tuning~~ — done in TA-7 (specs in constants.py `VFX_*`); give them a look in play

## Known bugs / open items
- ~~level_08 "The Threshold" cannot be finished (goal walled in, about half of all runs unwinnable)~~ fixed 2026-12-30: slab shortened to open the goal chamber
- level_04 can be solved without Time Dilation (M2 says it can't) | puzzle doesn't teach what it should | design decision in `DECISIONS_NEEDED.md`
- Up/W doubles as move and jump in horizontal gravity | annoying, may cause unintended jumps | deliberately left as is for now (see Decisions log)
- Helmet sprite files referenced in constants.py do not exist | cosmetic (placeholder renders)
- Amber glow overlay not implemented | deferred — needs `EXOSKELETON_GLOW_PATH` art asset (glow reference image showing exoskeleton path on black background)
- level_06 RIGHT gravity zone has no enemies — enemy patrol is x-axis only so wall-crawl placement isn't viable without y-patrol support. Deferred; fix when enemy AI supports directional patrol.
- ~~Levels 05–08 spawn at y=790, 18px inside the floor~~ fixed 2026-12-30 (now 772)
- Unused imports in 8 untouched modules | harmless | one-minute cleanup
- Parallax placeholder ghosting (Matt QA 2026-11-07): the procedural split of background.png puts the ship in both the blurred sky layer and the sharp far layer, which drift apart as the camera moves | looks like a separate layer | **deferred until layered art exists**: drop separate sky / far (ship on transparent) / mid (pipework on transparent) PNGs into `assets/backgrounds/layers/` (already supported, no code change). Interim option if it bothers testers: render background.png as one sharp layer (~15 min)
- ~~Penrose Diagram + Event Horizon never worked (stale RunState ref)~~ fixed 42e2d50
- ~~Crush fallback could point into the previous level (stale last_safe)~~ fixed 42e2d50
- ~~`JUMP_ANTICIPATION` dead animation state~~ — deleted (commit e8ca580; closes adversarial audit item 6)
- ~~`AbilitySlot.cooldown` naming confusion~~ — resolved: constant renamed `TIME_DILATION_POST_EFFECT_WAIT`, `total_recharge` property added (commit 9aa35f6; closes adversarial audit item 12)
- ~~Ability combination test coverage incomplete~~ — 7 new tests added in `TestAbilitySlotCombinations` (commit 63c331d; closes adversarial audit item 13)
- ~~level_01.json and anomaly_01.json both named "The Dividing Wall"~~ fixed: anomaly_03 renamed to "The Overhang"
- ~~No controls hint on start screen~~ fixed — first-time players see no key mapping
- ~~Death screen shows stats but not cause of death~~ fixed (commit 0a01be2 — death cause tracked and displayed)
- ~~Hard landing damage (HARD_LAND_VELOCITY = 13.0) has no visual feedback~~ fixed (commit 47ae69c — directional camera punch + red impact flash)
- ~~AIR_DECEL = 0.1 may read as floaty~~ fixed (commit b031882 — increased to 0.25)

## Risks
1. **Cadence.** 19 modules at 3 hr/week is multi-year. The M4 gate exists to avoid sinking that time into an unproven loop.
2. **Art pipeline.** AI-generated painterly sprites must stay consistent across animation frames. Use placeholders for everything non-player until M4.
3. **Determinism.** Time dilation and the Closed Loop rewind need a fixed-step, snapshot-able simulation. ~~Locked in at M1/M2~~ (it wasn't, per the engine audit). **Actually done 2026-11-05 (Engine Session 3):** `World.step` + `snapshot()/restore()`, verified by determinism and replay tests.
4. **Procgen.** "Valid in 2+ gravity orientations" is the hardest algorithmic piece. Hand-authored templates first. Scope cut 2026-12-30: generation covers combat rooms and the choice and order of puzzle rooms, never puzzle layouts.

## Backlog (parked, not commitments)
Cult enemies (Witness, Ordained, Architect); Archivist and Diplomat characters; Closed Loop rewind ultimate; spatial audio; controller rumble; Steam integration; Codex; amber glow overlay (needs `EXOSKELETON_GLOW_PATH` art asset); node map visual upgrade (star chart glyphs instead of text list); more anomaly rooms (currently 6); **level pathfinding validator** — BFS/flood-fill that simulates player movement (all 4 gravity orientations, jump arcs, moving platform positions) from spawn to goal for each level file; currently we use geometry-only checks (option 2, `tests/test_level_navigability.py`) which verify reachable positions exist but do not trace the navigation path — needed when procedural level generation (M11) ships.

### Pre-ship platform work (native Mac + Windows from one codebase)
Decided 2026-11-05: develop on Mac in a single codebase and defer packaging. Keep code portable meanwhile (`os.path.join` paths, no Mac-only libraries, GLSL 3.30 core shaders, software renderer kept green).
- **Save/log location:** frozen builds write `save.json` and `logs/` next to the executable, which on Mac is inside the `.app`. That breaks with code signing or a read-only app location. Move them to `~/Library/Application Support/The Fold` (Mac) and `%APPDATA%\The Fold` (Windows). About 15 lines, isolated.
- **Packaging session:** native arm64 Python environment (current Anaconda is Intel, so builds are x86_64 and macOS shows an "Intel support ending" warning; update CLAUDE.md's environment rule to match). GitHub Actions builds for Windows x64 + macOS arm64 (optionally Intel Mac). Switch the Windows build from a single `.exe` to a folder for Steam. Mac code signing.
- **Checkpoint:** one Windows smoke test (CI-built `.exe` on a real PC) before the M4 external playtest, so Windows-only issues surface early.

### Design ideas parking lot (unscoped, not committed)
- **Chrono degradation across levels** — cumulative chrono use degrades the reserve cap or regen rate across subsequent levels, making runs harder as the player burns more resource. Creates a "spend now vs. protect for later" arc across the run, not just within a level.
- **Environmental black holes / disrupted pixels** — levels seeded with small black holes that visually corrupt nearby pixels and geometry, creating additional hazard layers. Thematically grounded (singularity proximity warps space). Could be cosmetic-only at first, then gain gameplay consequences (disrupted platforms, suppressed abilities in radius).

- **Cross-room consequences** — what the player does in one anomaly room alters a later node. From a design friend's note on Braid "messing with future levels"; ask which moment in Braid they meant before scoping. Would need per-run flags on `RunState`.

## Decisions needed from Matt
1. ~~Re-order to vertical slices?~~ Decided: yes.
2. ~~Launch scope.~~ Decided: lean v1.0.
3. ~~Horizontal-gravity controls.~~ Decided: no change for now.
4. ~~Art strategy through M4.~~ Decided: placeholders for everything except the player sprite and existing background.
5. **TA Q3 — Software renderer scope:** CI-only fallback, or exposed as a user option for older/no-GPU machines? (Recommendation: CI-only now, revisit on a compatibility report.)
6. **TA Q4 — Normal map authoring:** Hand-painted per sprite, or algorithmically generated from painted surface? (Recommendation: generated via SpriteIlluminator or similar; upgrade hero sprites if quality is insufficient.)
7. ~~**TA Q5 — CRT/halation pass:**~~ Decided 2026-11-05: stub toggle in TA-4. In scope for TA-4, or stub and defer post-vertical-slice? (Recommendation: stub the toggle in TA-4, leave shader empty; decide after seeing full post stack on real art.)
8. ~~**TA Q6 — TA-2 parallax art:**~~ Decided 2026-11-05: procedural split. Does TA-2 need painted layered backgrounds, or test with procedural tinted copies of `background.png`? (Recommendation: procedural split for TA-2 testing; real layers when art pipeline produces them.)
9. ~~**Crush damage**~~ Decided 2026-11-07 (Matt): yes, costs 1 integrity like a fall; death cause "crushed".
10. ~~**Refused rotation feedback**~~ Decided 2026-11-07 (Matt): keep (no cost + tiny shake).
11. ~~**Levels 05–08 spawn JSON 790→772**~~ Done 2026-12-30: spawns now rest on the floor; the engine's correction stays as a safety net.

12. ~~**Health between rooms**~~ Decided 2026-12-30 (Matt): carry over; chrono still refills. Built in `PLAYTEST_BUILD_BRIEF.md` Task 3. Background: `Player.reset()` refills integrity to 3 whenever a room loads. That wipes the white hole's heal and the black hole's −1 integrity, so holes only affect fold stability. Carrying it over puts health at stake in the hole gamble. It makes runs harder, so check a run is still winnable.
13. **Does the room turn, or the player?** Prototype built 2026-12-31: the room turns by default, V switches while playing. Matt leans toward the room turning with the background staying still. Decide after playing both, before the M4 playtest. If the room turns: make it the default, remove the switch, and update Core Mechanic 2 in `CLAUDE.md` to say the background stays put.

## Decisions log
- 2026-10-31: roadmap drafted.
- 2026-10-31: re-ordered around vertical slices; Audio, UI, Save and most Phase 2/3 work sit behind the M4 go/no-go gate.
- 2026-10-31: v1.0 scope is lean: 1 character, 3 enemy types, 3 abilities, 3 modifiers, 3 artifacts. Cult enemies, extra characters and the rewind ultimate are post-launch.
- 2026-10-31: art through M4 is placeholders (colored shapes) for enemies, platforms, holes and UI; real art only for the player and the existing background.
- 2026-10-31: controls unchanged for now (Space/Up/W jump in every orientation). Option on the table if revisited: Space always jumps plus an orientation-aware arrow jump (Down gravity: Up/W; Up: Down/S; Right: Left/A; Left: Right/D), built as a switchable constant and A/B tested.
- 2026-11-01: amber glow overlay deferred — requires `EXOSKELETON_GLOW_PATH` (a reference image showing the exoskeleton lit against black, used to define glow coordinates). Will be implemented in a dedicated art-update session once the asset exists.
- 2026-11-01: fold_stability cost per integrity-0 death = 20 (5 deaths end a run). Leaves budget for hole encounters and node timers in M4b.
- 2026-11-01: fold tint starts at stability 80, max alpha 110 at stability 0. Red overlay only — shader distortion deferred to M6.
- 2026-11-01: M3 anchored state simplified — integrity 0 = immediate level reset. No anchored timer. Fold stability cost paid on reset.
- 2026-11-02: The Archivist (second character) deferred to backlog. M7b skipped; game ships with one character (The Navigator) in v1.0.
- 2026-11-02: fold-playtester built as a sibling project (../fold-playtester/), never shipped in the binary. Visual agent using Claude computer-use. Run with `python run_playtest.py` from that directory.
- 2026-11-02: 28-item design assessment via code review. Core finding: hole uncertainty non-functional, enemies identical every run, 5-node run too short for build system or pressure curve to land. M8 sprint pivoted to playtest fixes. Steam deferred indefinitely — game needs art before Steam is relevant.
- 2026-11-02: Proposed stability rebalance: death cost 20→15, black hole 15→10, white hole restore 5→15. Makes holes feel like calculated risk rather than a penalty worse than dying twice. Pending implementation in M8a.
- 2026-11-05: Tech art plan approved (`docs/tech-art-plan.md`). Resolution strategy: stay at 800×600 world units, upscale to display (TA Q1). Art pipeline first, art second — build TA-0 through TA-5 with current placeholders, swap real art later (TA Q2).
- 2026-11-05: Adversarial game-dev audit completed. 12 bugs fixed across GPU, physics, resources, combat, animation, and input systems. All 3 remaining open items closed same session: JUMP_ANTICIPATION deleted, cooldown rename + total_recharge property, ability combination tests added.
- 2026-11-05: TA-2 parallax: placeholder layers are procedural splits of `background.png` (TA Q6). Painted art drops in as `assets/backgrounds/layers/{sky,far,mid}.png` with no code change. Foreground layer allocated but left empty until there is art for it. Per-level scroll overrides via optional `"layers"` key in level JSON; the play layer is locked to 1.0.
- 2026-11-05: TA-3 lighting: only levels with a `"lights"` key are lit (level_01 for now; others render as after TA-2). Lit layers are mid + play; sky/far stay self-lit. Player carries a warm amber point light in lit levels. Light buffer is half-float, capped at 2.0 for mild overbright.
- 2026-11-05: TA-4 post stack. Bloom keys off a brightness threshold, not an emissive mask (masks are TA-8). Grade contrast pivots at 0.18, not 0.5, because the art is mostly below 0.1 luminance and a 0.5 pivot crushed it. Grain is scaled down in shadows for the same reason. HUD and fold tint skip post. Build fix: numpy un-excluded and `shaders/` bundled in the PyInstaller spec (a full build has not been run to confirm).
- 2026-11-05: TA-5 Fold distortion. The ripple fires on the rising edge of Time Dilation (so Kerr Ring's free activation ripples too), not on the E key. The bend fires on every `_do_gravity_rotation` (R key, gravity zones, chrono snap-back). Distortion runs after bloom and before grade/vignette/grain, so the glow warps but the screen-fixed effects don't.
- 2026-11-05: TA-6 feel framework. Hitstop zeroes the time fed to the physics accumulator (an exact freeze; overlapping hitstops take the longest). Reduced-effects mode = intensity 0.3 on every effect, including the full-screen flashes, and skips the rotation zoom. `feel.shake` keeps Camera's intensity/duration shake (no trauma model: that would be a Camera refactor). Squash compensates area only partly (1/sqrt), because full preservation looked too cartoony. Sprite flash and squash are GPU-only; the software renderer gets hitstop, shake, punch and intensity.
- 2026-11-05: TA-7 particles. Found that the GPU path drew no particles at all (since TA-1) and that particle motion was per-frame, not per-second. Particles now use an exact constant-acceleration step plus exponential drag, so they match at any frame rate (the naive step drifted ~8% between 30 and 120 fps). The instanced renderer is its own module (`gpu/particles.py`), not in `sprite_batch.py`, which is already over 300 lines. Particles draw into the play layer, so they are lit; an unlit fx layer could come later. Hit sparks now also fire on enemy hits.
- 2026-11-05: Refactor session (no behaviour change). `hud.py` 437→197 lines: menus moved to `rendering/screens.py`. `sprite_batch.py` 387→252: playfield drawing moved to `gpu/world_draw.py`, shader loading to public `gpu/shader_source.py`. Over-long functions split. Verified by 474 pixel-identical before/after reference renders plus the test suite. Not done: `main()` is still far over 40 lines (orchestrator; needs its own session), and the menu screens still use inline colour/position literals.
- 2026-11-05: 28-item design assessment (separate from adversarial audit) drove the M8 sprint: hole uncertainty non-functional, enemies identical every run, 5-node run too short. All three addressed in M8a-c.

- 2026-11-05: Debug overlay moved backquote → F3 (Matt). level_01 lighting brightened after review (Matt).
- 2026-11-05: Cross-platform: one codebase, native Mac + Windows packaging deferred to ship prep.
- 2026-11-05: Engine foundation (audit → 3 sessions): gravity capped 5×, collision sub-stepped, rotation refused when no room, render interpolation + vsync, World.step owns all simulation on the fixed step, input buffered to the step, snapshot/restore. Rewind remains post-launch per 2026-10-31 scope.
- 2026-12-30: Design feedback from a game designer friend reviewed and adopted (Matt). (1) Randomize the run, author the puzzles; Module 11 scope cut to match. (2) Anomaly rooms stay hand-built, one idea each, no repeats within a run. (3) Enemies in combat rooms move to seeded spawn slots; none are randomly placed in puzzle rooms. (4) Celeste is the movement reference, without the dash. (5) Braid is the time-mechanics reference; time-immune platforms come first, rewind stays post-launch.
- 2026-12-30: Movement session and anomaly no-repeat fix go ahead of the M4 playtest, as exceptions to the gate rule (Matt).
- 2026-12-30: Integrity carries over between rooms (Matt). Chrono still refills each room. New runs and respawns after a death start at 3; white holes restore 3; black holes take 1 but never below 1.
- 2026-12-30: level_08's slab shortened (x 740 → 900) so the room can be finished (Matt).

## Last session
Date: 2026-11-05
Did: TA-2→TA-7 tech art; F3 overlay; lighting tuned; PyInstaller spec fixed (numpy, shaders); cross-platform strategy; render-module refactor; engine audit + physics hardening, smoothness, World/determinism (main() 633→38 lines). Found+fixed: Penrose/Event Horizon dead, stale last-safe.
State of tests: 814 passing. All committed and pushed (d4424bb).
Next up: QA pass on the GPU build → crush/spawn decisions → M4 external playtest.
