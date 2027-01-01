# The Fold: Changelog

What was built, fixed and decided, newest first.
- **Built** lists finished work.
- **Fixed** lists bugs.
- **Decided** is the decision log. It used to live in `ROADMAP.md`. Decisions that still constrain work are also summarized under "Standing decisions" in `ROADMAP.md`.

Detail lives elsewhere:
- **Per-session notes:** `SESSION_LOG.md`.
- **Plans and specs:** `DECISIONS_NEEDED.md` and the `*_BRIEF.md` files.
- **Commit history:** `git log`.

**How to add an entry:** at the end of a session, add or extend the dated section at the top. Keep entries to one line each. Name the decision-maker for anything decided ("Matt"). Note the test count.

---

## 2027-01-01: Fonts everywhere, BUILD greyed out

**Built**
- Jost and Courier Prime on every screen (Matt): Jost for titles (Bold 84; THE FOLD at 140), headings, names and prompts; Courier Prime for data and key hints (controls, Press ENTER, run stats, reward descriptions, star chart header and prompt, HUD labels, toasts). The start screen lists Menu: Esc.
- BUILD is back in the pause menu, greyed out and skipped by W/S (Matt).

**Fixed**
- Reward offers overlapped their descriptions with the taller font (spacing now follows each font's line height); → ◄ ► aren't in either font (now › and » «, the ◄ ► were already broken); thin Courier text raised to about 4:1 contrast on black.

**Design review:** `docs/art/fonts-review/` (before and after sheets of every screen).

Tests: 1019.

## 2027-01-01: Pause screen rebuilt to mockup fidelity

**Built**
- The pause screen now matches mockup E (numbers ×1.2 to 1920×1080): held frame drained to grey and dimmed; RESUME / QUIT in Jost with the cyan bar; "YOUR RUN · n OF 6 MODIFIERS"; outlined plates with one short lowercase typewriter line and rank rivets. Removed: title card, stats line, headings, empty bays, two-line descriptions.
- Jost and Courier Prime added to `assets/fonts/` (OFL, licences included). Font sizes calibrated against the mockup (pygame renders ~7-10% smaller).
- Items have a `summary` field (short line for the pause screen); `description` stays for the reward screen.
- GPU: `PostStack.set_desaturate` drains the final image under the pause screen.
- Self design review done: reference and final side by side in `docs/art/menu-directions/`.

Tests: 1018.

## 2027-01-01: Design fidelity rule

**Decided**
- Shipped visuals must match the fidelity of the mockup or example Matt approved; agents run a written self design review (side by side with the reference, at 1920×1080, empty / typical / full states) before calling visual work done, and report remaining deviations (Matt). Added to AGENTS.md (section 6 and the definition of done).
- Prompted by the build-forward pause screen, which shipped denser and rougher than its mockup; it gets a fidelity pass next.

## 2027-01-01: Build-forward pause screen (menu approach E)

**Built**
- The pause screen is the run (Matt picked approach E from the study): title card, RESUME / QUIT on the left; on the right a stats line (depth, integrity, chrono, Fold stability) and every ability, modifier and artifact as a same-shaped plate, with rank as cyan rivets, ability keys and current costs, and all six modifier bays always shown (empty ones dashed).
- The separate Build page and the BUILD item are gone (redundant); the unused column build panel drawing was removed.

Tests: 1017.

## 2027-01-01: Menu design study

**Built**
- `docs/art/menu-directions/`: twenty game menus analysed (discovery, opening, contents), six approaches drawn over The Fold, scored against the Art Bible; recommended "Mission Hold" (held, drained frame; Saul Bass card with mission counters; folder tabs; blueprint hardware sheet). Waiting for Matt's pick.

## 2027-01-01: In-game menu and build screen

**Built**
- **In-game menu** (Esc during play and on the star chart): Resume / Build / Quit, drawn as a Saul Bass-style title card over the frozen frame (Art Bible), with a Fold-cyan bar on the chosen item. The simulation is frozen while it's open; resuming owes no physics time and drops queued presses.
- **Build screen**: the build list on a blueprint sheet, reached from the menu.

**Decided**
- Node map approved as the placeholder; the screen looks sharp (Matt, in play).
- Time Dilation and gravity rotation combine already (checked in the simulation); no change (Matt).
- Esc opens the menu during play and on the star chart; elsewhere Esc keeps twice-to-quit.
- Agents keep the core docs (AGENTS.md, ROADMAP.md, ARCHITECTURE.md, CHANGELOG.md) current with every task, without asking (Matt). AGENTS.md updated: pygame-ce, player and developer keys, test count, locked movement.

Tests: 1017.

## 2026-12-31: Full-window node map, pygame-ce (Retina)

**Built**
- The node map uses the whole window; the build list moves to its own screen behind a future menu (logged in ROADMAP).
- **pygame-ce** replaces pygame: the GPU window is high-DPI, so a Retina Mac draws at its real pixels (3456×1944 in fullscreen on Matt's Mac, was 1728×972 stretched 2×). Vsync set through pygame-ce's SDL; images skip `convert()` when there's no display mode.

**Decided**
- pygame-ce (Matt). Choosing a route is interesting; star chart defaults kept (Matt).

Tests: 1002.

## 2026-12-31: Lock-in and HD frame

**Built**
- **Lock-in** (Matt): Glide is the movement tuning (constants); the room always turns; the J and V switches and the other presets are gone.
- **World ×2** (refactor): every world size, speed and level coordinate doubled (player 128×192, tiles 80). `tools/scale_levels.py` converted the levels; a golden test replays every room's recorded solve run and every enemy patrol at double scale.
- **16:9 1920×1080 frame**: menus and HUD laid out at 1920×1080 (fonts 50/36); the camera shows 2133×1200 world units; letterboxed 16:9.
- **Node map rebuilt after the Bonestell mockup**: the route runs left to right toward a black hole with a tilted accretion disk, a planet limb bottom-left, a leader-line caption at the selected node, choice brackets and a current-position ring; new `src/rendering/paint.py` (soft glows, gradients, shaded spheres, supersampling).
- **Puzzle rooms in 16:9**: centred, with hull drawn past their walls (no gameplay change).

**Fixed**
- GPU menus were far too dark: the menu surface copied the macOS window's junk alpha channel. Opaque surfaces are now 24-bit.
- The camera pinned rooms narrower than the view to the left edge.

**Decided**
- Glide locked, room turns (Matt). HD approach 2 (Matt). Native-size buffers deferred until Retina output is decided (pygame 2.6 can't request a high-DPI window).

Tests: 1002.

## 2026-12-31: Display scaling

**Built**
- **Display scaling** (`src/rendering/display.py`). The window is resizable and opens at the largest 0.25 step of 800×600 that fits the desktop (1200×900 on a 1080p screen). F11 or Alt+Enter toggles fullscreen. The 800×600 frame is letterboxed to 4:3 in both renderers; logic, levels and tests are unchanged. Menu and HUD text scale smoothly (linear filtering).

**Fixed**
- Software renderer on macOS drew black boxes around translucent node sprites: the frame copied the window's alpha channel. The frame is now 24-bit.
- **Two Clocks was unbeatable by hand** (Matt). The scripted test passed only by moving on the exact frame the striped door opened; a person got about 0.6 s. Retuned: 100 px opening, striped door twice the speed over twice the distance (same cycle, so the doors still never open together). Now about 1 s to catch the cyan door open and 1.6–2.7 s to walk through. New tests freeze early or late with a human reaction delay, and require at least 1.5 s to walk through (the old layout fails it).
- Not shipped: the SDL2 window fullscreen API segfaulted when returning to windowed inside the game; `toggle_fullscreen` is used instead.

**Decided**
- Display scaling go (Matt). Windows smoke test deferred to ship prep (Matt); the outside playtest runs on Mac.

Tests: 1003.

## 2026-12-31: Time-immune platforms and Two Clocks

**Built**
- **Time-immune platforms.** A moving platform with `"time_immune": true` ignores Time Dilation and keeps carrying whoever stands on it. Marked steel with dark bars (cyan still means "the Fold can freeze this"), in both renderers. Braid is the reference.
- **Two Clocks** (`levels/anomaly_07.json`), the 7th puzzle room: a plain and a striped door that are never open together. Freeze the plain one open and wait for the striped one.
- Moving platforms now draw under walls and floors, so a door sliding into the floor disappears into it.

**Fixed**
- A platform sinking away from the player's feet dragged them 1 px into the floor they stood on; validation then ejected them outside the level, counted as a fall.

**Decided**
- In-game feature order after the gate (Matt): content, then meta-progression, then singularity pressure v2. Merchant, abilities 2–3 and the ultimate, and readable holes postponed; first-run teaching near the end, once the end state is known.
- Meta-progression unlocks give new options only, never permanent power (Matt).
- Time-immune platforms built before the gate as an approved exception (Matt).

Tests: 988.

## 2026-12-31: Node map look, Bonestell Descent placeholder

**Built**
- **Painted node map** (`src/rendering/bonestell.py`): a procedural sky in the Art Bible palette (nebula wash, dry-brush texture, stars, a rim-lit planet at the bottom-left), generated from a fixed seed and cached. Combat nodes are dark moonlets with an amber light, holes are lensing rings (white and black identical), rests are stations with a ring; route arcs curve; the black hole with a cyan accretion disk sits at the top. The build column sits on a dark plate.
- Routes: travelled solid white, arcs leaving the selected node dashed cyan, further open routes dashed steel, the rest faint.
- The backdrop and sprites are warmed at startup (`star_chart.warm_node_map`, 11 ms).
- `tests/test_bonestell.py` (12): fixed painting, background value band, no warm colour in the sky, amber only on combat, white and black holes draw identically.
- Design exploration filed: `docs/art/node-map-directions/` (10 directions, 15 evolutions).

**Decided**
- Matt: direction 01 Bonestell Descent as the placeholder node map look; keep the rest for later.
- The chart stays vertical (depth runs up to the black hole) because the build column keeps the right side at 800×600. Layout, keys and texts unchanged.

Tests: 974.

## 2026-12-31: Playtest build (Matt away; ran ahead of the sprint order)

**Built**
- **Developer keys switch** (`src/systems/dev_keys.py`): on from source, off in the built app, `FOLD_DEV_KEYS=1/0` overrides. Off means Tab, F, F3, J, V and the number toggles do nothing. `DEBUG_ITEMS` removed.
- **Esc confirmation:** with developer keys off, Esc needs two presses within 2 s on every screen. Closing the window still quits at once.
- **Two-column node map:** the star chart on the left; on the right the build panel (`src/rendering/build_panel.py`) with abilities and their current chrono costs, modifiers n/6 and artifacts, each wrapped to 2 lines. The header shows what the next room starts with.
- **One cost formula:** `spacetime.dilation_cost(pressure)` is used by both the room and the screen.
- **Mac app rebuilt** (`dist/The Fold.app`); it launches on the GPU with developer keys off.
- **`tools/route_stats.py`:** measures what routes the star chart offers.
- **`.github/workflows/build-windows.yml`:** a manual CI build of the Windows `.exe` for the smoke test (not pushed).

**Decided**
- Node map item names use the small font too: 9 items in the main font can't fit 800×600 (deviation from the 2026-11-07 spec).

**Found (for Matt)**
- Holes are a favourable bet: +2.5 stability expected per hole, white fully heals, black costs 1 integrity (never below 1).

Tests: 962 passing.

## 2026-12-31: G1 Star chart routes

**Built**
- **Star chart** (`src/data/run_map.py`): each run is a seeded chart of 8 depths × 3 lanes, then the singularity. Nodes are combat, anomaly (hole) or rest; links run straight up and sometimes to a neighbouring lane, never crossing. The run is still 9 nodes, so the pressure curve is unchanged.
- **Route choice:** the node map is now the chart (`src/rendering/star_chart.py`). A/D pick among reachable nodes, ENTER commits. Holes are now an optional, blind risk instead of fixed slots.
- **Rest points** (`src/systems/rest.py`): restore integrity fully, or +1 near the singularity (pressure ≥ 0.6). Never restore fold stability.
- **Integrity carries over between rooms** (decision 12, finally built). New runs and death respawns restore 3; black holes never drop below 1.
- Combat level difficulty follows depth; a route never plays the same level twice in a row. Anomaly rooms are dealt per hole the route enters, so the no-repeat rule holds for any route.

**Fixed**
- Integrity was refilled on every room load, wiping white-hole heals and black-hole damage. The docs wrongly said carry-over was built.
- Information Paradox could heal at the integrity floor; it now restores exactly what the black hole took.

**Decided**
- G1 built ahead of the M4 playtest (Matt), so testers can judge the hole gamble as a real choice.
- Chart shape, node mix, rest heal and combat tiers: conservative defaults, listed in `DECISIONS_NEEDED.md` for Matt to change.

Tests: 934 passing.

## 2026-12-31: Room-turn prototype

**Built**
- `src/rendering/room_view.py`: the room (platforms, enemies, lights, particles) turns in 0.3 s so gravity always points down on screen. Background and HUD stay still. Presentation and controls only: physics, levels and solve scripts are untouched.
- In room-turn mode, left/right always mean screen left/right and Up/W only jumps.
- The room turns by default. V switches modes; J cycles jump presets. Both show an on-screen message.

**Fixed**
- F4 and F5 never reached the game on macOS. They were replaced by J and V.

- Project docs for agents:
  - `AGENTS.md`, `ARCHITECTURE.md` and this changelog added.
  - `ROADMAP.md` restructured to look forward only; history moved here.
  - Art Bible copied to `docs/art/ART_BIBLE.md`.

**Decided**
- Decision 13 opened: room turns vs player turns. Matt to decide after playing both.
- Art Bible conflicts with the code and `CLAUDE.md` logged in `ROADMAP.md` for Matt to decide.

Tests: 885 passing.

## 2026-12-30: Movement session, playtest prep

**Built**
- **Solve tests:** scripted `World.step` solutions for all 14 rooms, run under every jump preset (`tests/test_room_solutions.py`).
- **Peak gravity:** separate peak-gravity multipliers for held and released jumps. A jump tapped just before landing now gives a short hop.
- **Jump presets:** Today / Gentle / Middle / Snappy (`src/physics/feel_presets.py`). Default is Today (the arc is unchanged).
- **Corner correction:** up to 12 px around a corner when moving against gravity, in all 4 orientations (`collision.corner_nudge`).
- **Anomaly picker:** `pick_anomaly_room` shuffles once per seed and deals without repeats.
- **Health carry-over:** decided and specced (`PLAYTEST_BUILD_BRIEF.md` Task 3). It was not actually built until 2026-12-31 (G1 session).
- **Playtest kit and briefs**
  - Playtest kit in `docs/playtest/`.
  - `PLAYTEST_BUILD_BRIEF.md`.
  - `MOVEMENT_SESSION_BRIEF.md`.

**Fixed**
- level_08 "The Threshold" could not be finished (goal walled in, ~half of runs unwinnable). Slab x 740 → 900.
- Levels 05–08 spawned 18 px inside the floor (y 790 → 772).

**Decided**
- **Design feedback adopted (Matt, from a designer friend):**
  - Randomize the run, author the puzzles.
  - Anomaly rooms are hand-built with one idea each and no repeats.
  - Combat enemies move to seeded spawn slots.
  - Celeste is the movement reference (no dash).
  - Braid is the time reference (time-immune platforms first; rewind post-launch).
  - Module 11 scope cut to match.
- **Gate exceptions (Matt):** the movement session and the no-repeat fix go ahead of the M4 playtest.
- **Decision 12, health between rooms (Matt):** integrity carries over and chrono refills.
  - New runs and respawns after a death start at 3.
  - White holes restore 3.
  - Black holes take 1 but never below 1.
- **Decision 11 closed:** level spawn data rests on the floor with no engine correction.
- **level_08 slab shortened** (Matt).

Tests: 872 passing at session end.

## 2026-11-08 / 11-09: Cut-out puppet animation (Session A)

**Built**
- **Puppet rig:** the player is a cut-out puppet built from one Gemini base image.
  - `tools/rig_import.py` keys the magenta background, cuts the parts and repaints hidden areas.
  - `src/rendering/puppet.py` does forward kinematics and screen mapping.
  - `src/rendering/puppet_anim.py` plays clips from `assets/data/animations/player_puppet.json` (idle, walk, jump rising/peak/falling, land).
- **Drawing:** both renderers draw the puppet; the GPU path adds `SpriteBatch.draw_quad`.
- **Asset tools**
  - `tools/pose_guides.py`: mannequin pose guides for AI generation.
  - `docs/art/the_fold_art_prompts.xlsx`: art and audio prompt workbook, partly superseded by the puppet.
- **Jump arms:** tried a compact tuck, then switched to a running split (style B). Not yet signed off.

**Fixed**
- **Walk ran backwards ("moonwalk")** on the ceiling in both directions and on walls in one. Facing is now decided in the character's frame for every gravity (`FACING_AXIS`, `faces_right_when_moving`).
- **Pale "hip wedge" during walk:** the near leg is now drawn in front of the torso.

**Decided**
- Frame-by-frame AI sprite generation abandoned for the player (pose drift, invented limbs, safety refusals). Cut-out puppet adopted (Matt chose option 2).

Tests: 848 passing.

## 2026-11-07: QA pass, spawns, crush damage

**Built**
- Spawn rule: `ground_along_gravity()` puts every spawn on the surface the start gravity points at. Levels without such a surface fail `tests/test_spawn_grounding.py`.
- The Overhang (anomaly_03) got a ceiling. Intended solution: walk the ceiling, double-tap R. Proven by a scripted test.
- Crushing costs 1 integrity (death cause "crushed").

**Fixed**
- A room spawned the player upside down with nothing to stand on, causing endless death.
- anomaly_02/04 started the player mid-air.

**Decided**
- QA pass signed off (Matt): vertical slice accepted.
- Decision 9 (Matt): crushing costs 1 integrity, like a fall.
- Decision 10 (Matt): keep the refused-rotation feedback (no cost, tiny shake).
- Parallax placeholder ghosting deferred until layered art exists.
- Spawns rest on the start-gravity surface. A "start falling" opt-out for narrative levels is saved for later.
- Node map rework: two columns, with nodes on the left and items with descriptions on the right (spec in `DECISIONS_NEEDED.md`). The long-term vision is an animated journey map.

Tests: 823 passing.

## 2026-11-05: Tech art pipeline and engine foundation

**Built**
- **TA-0/TA-1:** ModernGL context with software fallback, sprite batch, runtime atlas.
- **TA-2:** parallax layer system (5 FBOs). Placeholder layers are procedural splits of `background.png`.
- **TA-3:** 2D light buffer (ambient plus point/spot lights per level; player amber light).
- **TA-4:** post stack (bloom, distortion slot, LUT grade, vignette, grain, CRT stub).
- **TA-5:** Fold distortion ripple on Time Dilation, gravity-flip bend on rotation.
- **TA-6:** feel framework (hitstop, sprite flash, squash/stretch, reduced-effects mode).
- **TA-7:** instanced GPU particles with frame-rate-independent motion.
- **Rotation cinematic:** zoom on the GPU path.
- **Debug overlay:** moved to F3.
- **Refactor (no behaviour change):**
  - `hud.py` was split into `screens.py`.
  - `sprite_batch.py` was split into `world_draw.py` and `shader_source.py`.
  - Verified by 474 pixel-identical renders.
- **Engine audit** (`docs/engine-audit-2026-11-05.md`), then three sessions:
  - **Physics hardening:** gravity capped at 5×, sub-stepped collision, rotation refused when there's no room, crush detection.
  - **Smoothness:** render interpolation, vsync, smooth camera follow and shake.
  - **World and determinism:** `World.step(InputFrame)` owns all simulation and returns `StepEvents`. Input is buffered to the step; `snapshot()/restore()` added. `main()` went from 633 to 38 lines.
- **Earlier the same day**
  - Hard-landing feedback (camera punch and red flash).
  - 3 more anomaly rooms (6 total).
  - `AIR_DECEL` 0.1 → 0.25.
  - Death cause shown on the death screen.
  - Test suite split into domain files.

**Fixed**
- **Adversarial audit:** 12 bugs, including the AbilitySlot chrono floor, gravity-aware knockback, walk/land animation, moving platform float precision, and the rotation cooldown constant.
- **Penrose Diagram and Event Horizon never worked** (stale `RunState` reference).
- **Crush fallback could point into the previous level** (stale last-safe position).
- **The GPU path drew no particles** at all.
- **`JUMP_ANTICIPATION`:** the dead animation state was removed.
- **Time Dilation naming:** `TIME_DILATION_COOLDOWN` renamed to `TIME_DILATION_POST_EFFECT_WAIT`.

**Decided**
- **Tech art plan approved** (`docs/tech-art-plan.md`). Stay at 800×600 world units and upscale (Q1); pipeline first, art second (Q2).
- **TA-2:** placeholder parallax is procedural (Q6). Painted layers drop into `assets/backgrounds/layers/` with no code change; the play layer is locked to 1.0.
- **TA-3:** only levels with a `"lights"` key are lit; sky/far layers stay self-lit; the light buffer is half-float, capped at 2.0.
- **TA-4:**
  - Bloom keys off a brightness threshold, since emissive masks wait for TA-8.
  - The grade pivots at 0.18.
  - HUD and fold tint skip post.
  - The CRT pass is a stub toggle (Q5).
- **TA-5:**
  - The ripple fires on the rising edge of Time Dilation; the bend fires on every gravity rotation.
  - Distortion runs after bloom, before grade.
- **TA-6:**
  - Hitstop zeroes the time fed to the physics accumulator.
  - Reduced effects means intensity 0.3 on everything and no rotation zoom.
  - Squash preserves area only partly.
  - Flash and squash are GPU-only.
- **TA-7:** the particle renderer is its own module; particles draw into the lit play layer.
- **Cross-platform (Matt):** one codebase, native Mac + Windows packaging deferred to ship prep.
- **Level_01 lighting** brightened (Matt).

Tests: 814 passing.

## 2026-11-01 → 11-03: Milestones M1–M8

**Built**
- **M1 Feel:**
  - Fixed 60 Hz physics accumulator.
  - Bounds unified into collision.
  - Rotation flash.
  - Levels 02–03 require rotation.
  - TAB level cycling.
- **M2 First Toy:**
  - `Player` dataclass.
  - `chrono_reserve` with movement-driven regen.
  - Time Dilation (E, freezes platforms 3 s, 25 chrono).
  - level_04 "Frozen Gate".
- **M3 First Fight:**
  - Temporal Echo.
  - `anchor_integrity` 3-hit pool and fall damage.
  - Hit detection, knockback, i-frames (`combat.py`).
- **M4 First Run:**
  - `RunState`, `fold_stability`, fold tint.
  - Start screen and game-state machine.
  - Node map.
  - Hole encounters (neutral reveal).
  - Death and win screens.
- **M5 Content Alpha:**
  - EventBus and AbilitySlot.
  - Item system in JSON: 6 modifiers, 3 artifacts, 3 resonances.
  - `ItemManager`.
  - Seeded pick-1-of-3 rewards with Paradox artifacts.
  - Fold Predator and The Anchored enemies.
  - 3 anomaly rooms with a seeded picker.
  - HUD.
- **M6 Polish Beta:**
  - Singularity pressure and per-level gravity multiplier.
  - Gravity zones.
  - Gravity drain with snap-back.
  - Hard landing damage.
  - VFX pass.
  - Rotation cinematic.
- **M7 Ship prep:**
  - `SaveManager` and `MetaProgress` with atomic writes and corruption recovery.
  - PyInstaller specs for Mac and Windows.
- **M8 Playtest pass:**
  - Stability rebalance.
  - Enemies defined in level JSON.
  - Run extended to 9 nodes (levels 05–08 added).
- **Jump buffer:** 10-frame input queue.

**Fixed**
- **Rotation near boundaries:** gravity rotation near a boundary made the player disappear, including on rapid rotation.
- **Fall detection** now works in all gravity directions.
- **level_01 geometry:** goal and wall gap corrected.
- **TemporalEcho:** missing update arguments and gravity hook.
- **Duplicate level name:** fixed.
- **Controls hint** added to the start screen.

**Decided**
- **Fold stability start:** 20 per death; the fold tint starts at 80 stability (11-01).
- **Integrity 0 resets the level immediately** (no anchored timer).
- **White hole rewards:** white holes give no reward screen, because the resource restore is the reward. Paradox offer chance 25% → 15%.
- **The Archivist deferred:** the game ships with The Navigator only (11-02).
- **fold-playtester:** built as a sibling project (`../fold-playtester/`) and never shipped.
- **28-item design assessment:** hole uncertainty didn't work, enemies were identical every run, and 5 nodes was too short. The M8 sprint was pivoted to fix these.
- **Steam deferred** until there is art.
- **Stability rebalance:** death 20 → 15, black hole 15 → 10, white hole +5 → +15.

## 2026-10-31: Re-baseline (M0)

**Built**
- `ROADMAP.md`.
- The `/pm` skill.
- Sprite sheet support.
- Gravity-aware helmet overlay.

**Decided**
- **Vertical slices:** re-ordered around vertical slices, with a "is it fun?" gate after M4. Audio, UI, Save and most Phase 2/3 work go behind the gate.
- **Lean v1.0:** 1 character, 3 enemies, 3 abilities, 3 modifiers, 3 artifacts. Cult enemies, extra characters and rewind are post-launch.
- **Art through M4:** placeholders, except the player and the existing background.
- **Controls unchanged** (Space/Up/W jump everywhere). The fallback option, if revisited, is an orientation-aware arrow jump, A/B tested.

## 2026-03-30 → 04-02: Prototype and foundation

**Built**
- Initial prototype: player and gravity rotation.
- Movement polish, sprite loading, background, QA checklist.
- **Module 2:** JSON level system with renderer.
- **Module 3:** camera (follow, bounds, shake, zoom) with 32 tests.
- **Module 1:** physics extracted from `main.py` into `src/physics/`.
- **Stability infrastructure:** crash handler, 3 logs, watchdog, level fallback, entity caps.

**Fixed**
- Code quality audit: removed a 0.5 px hack.
- C3: the physics rect swaps in horizontal gravity.
- C1: `on_ground` is recomputed after rotation.
