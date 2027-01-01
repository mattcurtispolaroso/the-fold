# Session Log — Stability Infrastructure

- [T1] Created src/systems/logging_manager.py — LoggingManager with game_log.txt, performance_log.txt, crash_log.txt. Rotation at 10MB. All file ops wrapped in try/except.
- [T2] Wrapped main game loop in try/except. Catches all exceptions, writes crash report with traceback + player state + last 50 physics frames. Graceful pygame shutdown in finally block.
- [T3] Physics watchdog — time.perf_counter() around physics step. Logs warning if >16ms, CRITICAL if 3 consecutive. PHYSICS_WATCHDOG_THRESHOLD_MS and PHYSICS_WATCHDOG_ENABLED in constants.py.
- [T4] Level load fallback — LevelData.load() wrapped in try/except. Malformed/missing JSON falls back to LevelData.fallback() (single flat platform). Added LevelLoadError exception class.
- [T5] Font infrastructure — FONT_PATH and FONT_SIZE in constants.py, _load_font() in main.py tries bundled font first, falls back to SysFont. assets/fonts/ directory created.
- [T6] Entity count limits — MAX_ENEMIES=20, MAX_PARTICLES=500, MAX_PROJECTILES=50, MAX_ACTIVE_ABILITIES=10 in constants.py.
- [T7] F-key audit — no F1-F12 usage found. Debug overlay correctly on backtick.
- [T8] tests/test_stability.py — 20 new tests covering logging, rotation, crash resilience, level fallback, watchdog constants, entity limits. 214/214 pass.
- [T9] main.py trimmed to 296 lines (<300). All files under limit. logs/ added to .gitignore.

## 2026-04-10 — Helmet Overlay Position Fix

### Audit Findings
- **Bug:** Helmet overlay appears at wrong position (feet/mid-body) in non-DOWN gravity.
- **Root cause:** `HelmetOverlay.draw()` applies HELMET_HEAD_OFFSET_X (0) and HELMET_HEAD_OFFSET_Y (-10) as fixed screen-space offsets from sprite centre. Only correct for gravity DOWN.
- Gravity UP: head at bottom, but offset pushes overlay upward (to feet area).
- Gravity LEFT: head at right, but offset pushes overlay upward (mid-body).
- Gravity RIGHT: head at left, but offset pushes overlay upward (mid-body).
- Placeholder path also hardcodes position at top of unrotated sprite, rotates surface shape but not draw position.
- **Fix:** Calculate head offset as `(-gravity_dir * HEAD_DIST)` — always opposite to gravity direction.
- Fixed HelmetOverlay.draw() — head position now computed via `head_position()` static method using gravity vector.
- Added HELMET_HEAD_DISTANCE constant (0.35 = fraction of sprite height from centre to head).
- Reset HELMET_HEAD_OFFSET_Y to 0 (was -10, which was a workaround for the old broken positioning).
- Added debug cyan dot at head position when backtick debug mode is active.
- Added 7 new tests for head positioning in all 4 gravity orientations + debug dot.
- All 253 tests pass.

[2026-11-01] M5a Session 2: Item system (no UI) — complete.
- Created src/data/items.py: ItemDef, OwnedItem, ResonanceDef dataclasses.
- Created assets/data/items/modifiers.json (6 modifiers), artifacts.json (3 artifacts), resonances.json (3 resonances).
- Created src/systems/items/registry.py: load_item_registry(), ItemRegistry — validates JSON on load, logs and skips invalid entries.
- Created src/systems/items/effects.py: 11 effect primitives in EFFECT_REGISTRY (add_chrono, grant_iframes, extend_active_ability, cancel_and_restore, phase_hit, modify_hole_outcome, add_reward_option, freeze_enemies_in_radius, trigger_ability, grant_iframes_on_phase, ctc_undo_integrity_loss).
- Created src/systems/items/manager.py: ItemManager subscribes owned items to event bus, tracks internal cooldowns, per-room charges, and resonances.
- Updated RunState: added owned_items, paradox_spent, extra_reward_options fields.
- Updated TemporalEcho: added frozen_timer field and Hawking Emitter freeze support.
- Wired ItemManager into main.py: load at startup, tick() each frame, F-key debug grant.
- Added MODIFIER_CAP, HAWKING_RADIUS, PARADOX_OFFER_CHANCE, DEBUG_ITEMS, artifact cost constants.
- 418 tests pass (46 new: registry validation, each effect primitive, resonance detection, cooldown management, physics invariance).

[2026-11-01] M5a Session 3: Reward flow — complete.
- Created src/systems/items/offers.py: Offer dataclass + generate_offers() with seeded RNG, domain pull, rank-ups, Paradox offers.
- Updated src/rendering/hud.py: draw_reward_screen() (text-only pick UI), draw_node_map() shows ITEMS line.
- Updated main.py: "reward" game_state, 1/2/3/S key handlers, _apply_offer() helper, _owned_item_list() helper. Combat clear and white hole now route through reward before node_map.
- Updated qa_checklist.md: "Build system" section added.
- 433 tests pass (15 new: offer generation, determinism, domain pull, _apply_offer, cap drop).

## 2026-11-05 — TA-2 Parallax Layer System
- Plan written to DECISIONS_NEEDED.md first (touches >3 files; spec pre-approved in docs/tech-art-plan.md).
- Added src/rendering/gpu/layer.py: parallax_offset(), resolve_scroll_factors(), LayerFBO, ParallaxStack (5 FBOs, image-layer draw, play-layer target, premultiplied composite, optional GPU timer queries).
- Added src/rendering/gpu/layer_images.py: sky/far/mid from assets/backgrounds/layers/<name>.png, else procedural split of background.png (blurred haze / luminance-keyed bright features / lower silhouette band).
- Added src/rendering/gpu/debug_overlay.py: per-layer ms block for the debug overlay.
- Added shaders/upscale.vert + upscale.frag: fullscreen quad with UV scroll and mirror wrap; used for both layer draws and the composite/upscale.
- gpu_draw_world no longer draws the background (moved into the parallax layers); `background` / `width` / `height` params removed.
- LevelData gains optional "layers" key → layer_scrolls (unknown/play names dropped, values clamped, malformed value → fallback level).
- main.py GPU playing path: begin_frame → image layers → play layer → composite → tint/HUD. Debug overlay now also draws on the GPU path.
- 659 tests pass (22 new in tests/test_gpu_layers.py, incl. a GPU readback test of sky vs playfield scroll). Real-window smoke test: no GL errors, ~0.7ms for all layers.
- Debug overlay toggle moved from backquote to F3 (Matt approved), matching CLAUDE.md and the tech-art plan. Applies to both renderers.

## 2026-11-05 — TA-3 2D Light Buffer
- Plan written to DECISIONS_NEEDED.md first (touches >3 files; spec pre-approved).
- Added src/levels/light_data.py: LightKind enum, LightDef, parse_lights() (clamps values, ≤1 ambient, ≤10 emitters, unknown types dropped with a warning).
- LevelData gains optional "lights" → lights (serialised only when non-empty).
- Added shaders/light.frag (ambient + quadratic-falloff point/spot lights in one pass; reuses upscale.vert) and src/rendering/gpu/light_buffer.py (pack_lights, make_player_light, LightBuffer with half-float FBO).
- upscale.frag + ParallaxStack.composite(target, light): mid/play multiplied by the light buffer; 1×1 white fallback bound to the light unit otherwise (fixes a macOS "unloadable texture" driver warning). ParallaxStack.timed() made public so main can time the light pass.
- main.py renders the light buffer each playing frame; F3 overlay shows a `light` line.
- level_01.json lit: ambient + 3 point lights.
- 683 tests pass (24 new in tests/test_gpu_lights.py incl. GPU readback of ambient, additive, capped, spot-cone, player-follow, lit composite). Window smoke: 10 lights + player ~0.53ms avg, no GL errors.
- Lighting too dark on first look (Matt): level_01 ambient raised (0.30,0.34,0.42) → (0.72,0.75,0.82); PLAYER_LIGHT_INTENSITY 0.7 → 0.85 so the player pool still reads over the brighter ambient.

## 2026-11-05 — TA-4 Post-Processing Stack v1
- Plan written to DECISIONS_NEEDED.md first. Q5 decided: CRT toggle wired, shader is a pass-through stub.
- Added src/rendering/gpu/post_stack.py (scene buffer → bloom/lut/vignette/grain/crt via ping-pong half-float targets → copy to screen; toggles, per-pass timing via ParallaxStack.timed) and src/rendering/gpu/lut.py (procedural grade LUT, 256×16 strip loader, 3D texture upload).
- Added shaders: post.vert, bloom_extract, blur, bloom_combine, lut, vignette, grain, crt (stub), copy.
- Debug overlay lists passes with [1]-[5] keys, ON/off and ms; main toggles them with F3 open.
- Added tools/shader_watch.py (compile/link watcher, --once for a one-shot check) and a test that runs it over every shader.
- First render crushed the dark art: contrast pivot moved 0.5 → 0.18, shadow tint made a lift, grain scaled down in shadows, bloom threshold 0.75 → 0.55.
- Build fix: requirements.txt gains numpy; build/the_fold.spec no longer excludes numpy and bundles shaders/. A full PyInstaller build has not been run.
- 703 tests pass (20 new). Window timing: post ≈1.0-1.15ms avg, whole GPU frame ≈2.7ms.

## 2026-11-05 — TA-5 Fold Distortion + Gravity Bend
- Plan written to DECISIONS_NEEDED.md first.
- Added src/rendering/gpu/feel.py: Feel (distortion(), gravity_bend(), track_dilation() rising-edge ripple, update(), reset(), distortion_params()), Ripple, DistortionParams, envelopes. No GL; runs in both renderers.
- Added shaders/distortion.frag (ripples, bend, chromatic aberration, offset cap) as post pass 2; PostStack.set_distortion(); the pass is skipped when idle. Keys 1-6 now.
- main.py: Feel created at startup, track_dilation + update each playing frame, passed into _do_gravity_rotation (3 call sites) which calls gravity_bend after the new direction is set.
- Updated 2 TA-4 tests (crt key index 5→6; idle distortion skipped by the timing hook).
- 723 tests pass (20 new in tests/test_gpu_feel.py incl. GPU readback of bend, ripple, aberration, offset cap). Distortion ≈0.2ms. One timing run showed a single 5.2ms post frame (likely query/compositor noise; avg 1.2-1.5ms).

## 2026-11-05 — GPU rotation-cinematic zoom
- Matt chose this over TA-6 (last vertical-slice gap). Plan noted in DECISIONS_NEEDED.md (5 files).
- upscale.frag: u_zoom scales sample UVs about the screen centre for both the layer and the light buffer; outside-frame samples are transparent (zoom < 1 parity with software's black border). layer.py: composite(..., zoom) with COMPOSITE_ZOOM_MIN guard; image-layer draws force zoom 1.
- feel.py: distortion_params(..., zoom) + zoomed_screen_point(), so ripples stay centred under zoom.
- main.py passes camera.zoom to composite and distortion_params.
- 729 tests pass (6 new: centre-scaling readback, identity at 1×, empty border at 0.5×, no zoom leak into image layers, ripple centre/radius under zoom).

## 2026-11-05 — TA-6 Feel Framework
- Plan written to DECISIONS_NEEDED.md first.
- Added src/rendering/gpu/feel_effects.py (Hitstop, SpriteFlash, Squash, squash_scale) composed by Feel. Feel gains intensity / reduced-effects mode, hitstop, flash, squash, shake/punch/rotation_cinematic forwarding to Camera, physics_time(), sprite_flash(), sprite_scale(), screen_flash_scale(); distortion amplitudes are intensity-scaled.
- Sprite shaders + SpriteBatch: a_flash vertex attribute (12 floats/vertex). gpu_draw_world takes feel: flash + squash with feet planted.
- main.py: physics accumulator fed via feel.physics_time; rotation shake/zoom and hard-landing punch routed through feel (no direct camera shake/punch calls remain); hooks on enemy hit, landings, both jump sites; feel.reset on level reset; full-screen flashes scaled; F3 + 0 toggles reduced effects (shown in overlay).
- Test caught an over-claiming docstring (squash "preserves area"): behaviour kept (partial compensation, deliberate), docstring + test corrected.
- 752 tests pass (23 new in tests/test_feel_framework.py incl. hitstop accumulator maths, intensity scaling of every effect, headless/no-camera safety, GPU silhouette flash readback).

## 2026-11-05 — TA-7 GPU Particles
- Plan written to DECISIONS_NEEDED.md first. Found: GPU path drew no particles; ParticlePool.update was per-frame (not dt-based); emitter values hard-coded; hit sparks only on hard landings.
- vfx.py: px/s velocities, acceleration + exponential drag with an exact constant-acceleration step (a test caught the naive integrator drifting ~8% between 30/120 fps), birth→death size, glow flag, effect specs from constants (VFX_ROTATION_BURST / VFX_HIT_SPARK / VFX_LANDING_DUST), write_instances() with in-place writes (no per-frame allocation). Pool 200 → 500 (MAX_PARTICLES).
- Added src/rendering/gpu/particles.py (ParticleRenderer: one instanced draw, draw_calls counter, capacity guard) and shaders/particle.vert/.frag (soft discs; glow = additive via alpha 0 under premultiplied blend). shader_watch pairs particle.frag with particle.vert.
- main.py: particles drawn into the play layer on the GPU path; hit sparks on enemy hits too, falling along the player's gravity.
- Visual pass: first render had near-invisible sparks; glow core widened (PARTICLE_GLOW_CORE) and glow sizes increased.
- Found while timing: nested ParallaxStack.timed() blocks raise GL_INVALID_OPERATION; timed() now runs nested blocks untimed. Test added.
- 770 tests pass (18 new). 500 particles: 1 draw call; CPU update + pack ≈1ms/frame (Python); no GL errors.

## 2026-11-05 — Refactor: split oversized render modules (no behaviour change)
- **Reason (written before restructuring, per CLAUDE.md):** two logic files break the 300-line rule. `src/rendering/hud.py` is 437 lines and `src/rendering/gpu/sprite_batch.py` is 387. Three functions break the 40-line rule: `gpu_draw_world` (66), `draw_reward_screen` (56), `draw_node_map` (49). Four GPU modules also import the private `_load_shader` from `sprite_batch`, coupling them to the sprite batch just to read a file.
- **Work is on branch `refactor/render-module-split`; `main` is untouched until it's verified.** Verification: the full test suite, plus pixel-identical reference renders of every menu screen, the HUD overlays, the software world draw and the GPU playfield, captured before and after.
- Done. `hud.py` 437→197 (menus → `src/rendering/screens.py`, 236). `sprite_batch.py` 387→252 (playfield → `src/rendering/gpu/world_draw.py`, 162; shader loading → `src/rendering/gpu/shader_source.py`; `__init__` split). The 4 GPU modules now import the public `load_shader`. Over-40-line functions split: `gpu_draw_world`, `draw_reward_screen`, `draw_node_map`, `SpriteBatch.__init__`. Death/win screens share stat helpers. Removed unused imports (`hud.py`: TheAnchored, FoldPredator, GRAVITY_LABELS; `sprite_batch.py`: constants, WHITE_FRAME, os). Inline GPU colour literals became named constants in `world_draw.py` (same values).
- Verification: 474 reference renders (all menus in multiple states, HUD variants, flash/tint/debug overlays, software world draw, GPU playfield with and without feel) captured before, confirmed deterministic, and identical pixel for pixel after. 770 tests pass. pyflakes is clean on every touched module. Real-window GPU smoke test: GL_NO_ERROR.
- Left alone: `main()` length; the pre-existing redundant local import in `_do_gravity_rotation` (pyflakes redefinition warning); menu colour/position literals.

## 2026-11-05 — Engine Session 1: Physics hardening (audit bugs 1–5)
- [1.1] MovingPlatform records prev_rect + actual per-step delta; riding_velocity probes the previous rect and returns the real displacement. Turnaround slip (8px) gone; vertical platforms carry the player at any speed.
- [1.2] push_out_of_movers(): platforms moving into the player push them along their motion. The side-push "pop 80px up" teleport is gone.
- [1.3] combined_gravity_mult() clamps level × zone × pressure to GRAVITY_MULT_MAX (5×), logged once per excursion. resolve_collisions sub-steps (≤ ½ the player's smallest side per pass), so there's no tunnelling at any speed (a 2px platform at 10× terminal velocity still lands). Normal speeds still take a single pass. Skipped the load-time JSON clamp (level_data.py at 295/300 lines; the runtime clamp covers every source).
- [1.4] find_safe_position() (exact nearest-fit search over solid edges) + try_rotate(). Rotation moves the player to the nearest spot where the rotated hitbox fits, or is refused (no chrono cost, no cooldown, small "blocked" shake). Zone/snap-back rotations retry naturally.
- [1.5] validate_player() after every physics step: NaN position → last safe spot; NaN velocity → zeroed; inside geometry → ejected (or last safe spot if crushed, no damage). Logged via LoggingManager.log_physics_violation.
- [1.6] tests/test_physics_hardening.py: regression tests for each audit repro + engine fuzz (2 × 12k random steps across random rooms, gravity up to 5×, rotations, long-fall launches). Mutation-tested: restoring each old behaviour makes the tests fail; the fuzz alone catches the old rotation and the missing sub-steps.
- [1.7] Cached collision rect list (no per-step allocation); EPSILON zero checks in collision; physics history stores a small dict (no per-step deep copy); main.py lint-clean (also removed 4 unused imports and a redundant local import); physics units documented in constants.py.
- Verified: 791 tests pass; 3,000 frames of scripted headless play through real main() → 0 physics violations logged.

## 2026-11-05 — Engine Session 2: Smoothness (audit items 6–7)
- [2.1] src/rendering/interpolation.py: RenderInterpolator records player/enemy positions at the start of each physics step; platforms reuse prev_rect. GPU draws player, enemies and moving platforms at lerp(prev, cur, alpha), alpha = accumulator / PHYSICS_DT. The software path interpolates the player. Camera, player light and particles follow the interpolated position. Snaps on level reset and on any jump > TELEPORT_SNAP_PX (respawns never streak). Verified: on a replay of the measured jittery frame times, interpolated on-screen speed is >5× steadier than raw, and motion at 120 fps is even although half the frames get no physics step.
- [2.2] vsync on the GPU window (clean fallback if unsupported); render cap MAX_RENDER_FPS=240 instead of 60; physics stays a fixed 60 Hz. Measured: macOS gives windowed OpenGL 60 Hz even on the ProMotion panel (120 Hz is Metal-only), so this Mac runs at 60; 120/144 Hz displays elsewhere now render at full rate. Removed the `FPS` import from main (physics constants still derive from it).
- [2.3] Camera: 1 − e^(−k·dt) follow and zoom (same path at 30/60/120 fps, within 0.5 px); window dead zone (no jolt at the edge); the post-rotation re-centre now truly centres; shake uses smooth time-based noise. A test caught my first frequencies (19/31 Hz) aliasing into jitter at 60 fps; now 8/13 Hz.
- Verified: 801 tests pass (10 new in tests/test_smoothness.py); real GPU game ran ~700 frames of scripted play cleanly with no crash or violation log lines.

## 2026-11-05 — Engine Session 3: World & determinism (refactor, branch refactor/world-determinism)
- **Reason (written before restructuring, per CLAUDE.md):** simulation state and timing are split between the fixed 60 Hz step and frame time, across a 633-line main(). Ability, item and cooldown timers run on frame time; input is applied at event time; hits, zones and falls are checked per frame. So identical inputs don't give identical results, hitstop doesn't freeze gameplay timers, and snapshot/rewind (Closed Loop) is impossible. Plan in DECISIONS_NEEDED.md. Also found and reproduced: the Penrose Diagram and Event Horizon never worked (stale RunState reference), fixed by World.new_run() updating in place.
- [3.1] src/systems/game_state.py: GameState enum; no string states remain in main.py.
- [3.2] src/systems/input_frame.py: InputFrame + InputBuffer. Jump, jump-cut, rotate and dilate are buffered and applied by the next physics step (never lost on step-less frames, never repeated).
- [3.3] src/systems/world.py + world_phases.py: World owns all simulation state; World.step(input) runs timers, zones, input, integration, snap-back, hazards and goal, all on PHYSICS_DT, and returns StepEvents. main.py reacts with presentation. main() went from 633 to 38 lines; the GameState flow, rendering and setup moved to small helpers in main.py.
- [3.4] src/systems/world_snapshot.py + ItemManager.snapshot_state/restore_state: in-place snapshot/restore (keeps bus, item context and cached-rect references valid); rejects cross-level restores.
- [3.5] tests/test_world.py drives the real World.step: determinism (1500 steps, 2 worlds), identical results at 30/60/144 fps, snapshot→replay round trips, fixed-step timers, and a 10.4k-step fuzz across all 8 levels. Session 1's random-geometry harness was kept as well (it covers geometry the shipped levels don't).
- Bugs found and fixed: (a) Penrose Diagram and Event Horizon never worked: ItemManager held a stale RunState after every run start. World.new_run updates in place. (b) Levels 05–08 spawn 18px inside the floor (the fuzz caught it): respawn now nudges to the nearest valid spot; level JSON left untouched (see DECISIONS_NEEDED). (c) Player.reset never refreshed last_safe_*, so the crush fallback could point into the previous level; respawn now sets it.
- Intentional tiny presentation change: HUD now draws over the rotation/impact flashes in both renderers (the GPU path had it under).
- Verified: 814 tests pass; 3,000 frames of scripted headless play and ~700 frames of the real GPU game ran cleanly with 0 crash/violation log lines. All new and rewritten modules are lint-clean (old unused imports remain in 8 untouched files).

## 2026-11-07 — QA fixes (during Matt's QA pass)
- Matt's QA: moving platforms pass. On Mac the debug overlay needs Fn+F3 (F3 is Mission Control); no code change.
- Bug (Matt): a room spawned the player upside-down with nothing to stand on → fell out of the level and died on every respawn. Root cause: anomaly_03 "The Overhang" started with UP gravity and had no ceiling. anomaly_02/04 also started the player mid-air.
- New rule (Matt): the player always starts resting on the surface the starting gravity points at. ground_along_gravity() in physics/validation.py; World.respawn uses it (this also lifts the 18px-sunk spawns in levels 05–08 onto the floor). A level with no surface in that direction is logged and fails tests/test_spawn_grounding.py. A "start falling" opt-out for narrative levels is deliberately not built yet.
- anomaly_03 (Matt chose: keep upside-down): added a full-width ceiling (y 0–40), spawn (100, 88). Intended solution, proven by a scripted World.step test: walk the ceiling over the pillar, double-tap R (up→left→down), land right of the pillar, walk to the goal.
- 821 tests pass (7 new).
- QA pass complete (Matt): "the rest looks fine for now". Vertical slice signed off; parallax ghosting deferred until layered art (ROADMAP known issue).
- Decisions (Matt): 9 = crushing costs 1 integrity like a fall (implemented: validate_player.crushed → hazards → take_fall_damage; death cause "crushed"; hit flash/shake); 10 = keep refused-rotation feedback. 823 tests pass.

## 2026-11-08 — Cut-out puppet animation, Session A (Matt chose option #2)
- Why: Gemini frame-by-frame generation was unreliable (repeated poses, invented limbs, outfit drift), even with pose guides; it also refused part-isolation edits (safety filter). So the parts are cut from ONE base image by code.
- assets/source/player_1/rig/: base.jpg (Matt's Gemini base pose, pasted JPEG) + rig_def.json (part polygons, pivots, occluders, fill regions, authored by inspecting the image with a coordinate grid).
- tools/rig_import.py: magenta key (soft edge + despill), cut parts, remove occluders (the arm in front of torso/hips), repaint hidden areas by numpy diffusion fill (no OpenCV), crop, store at 2× game size → assets/sprites/players/player_1/rig/*.png + rig.json.
- src/rendering/puppet.py: forward kinematics in base-image space (each part rotates about its pivot, then its parent applies); screen mapping with facing flip, squash (feet planted), gravity rotation; per-part quads for both renderers; software draw via rotozoom; far limbs reuse near art, tinted darker.
- src/rendering/puppet_anim.py + assets/data/animations/player_puppet.json: data clips: idle (breathing), walk (the pose-guide cycle; speed follows movement), jump rising/peak/falling, land; eased keyframes, 0.12s cross-fades, automatic foot grounding for on-ground clips.
- Integration: PlayerAnimator loads the puppet when a rig exists (sprites otherwise); SpriteBatch.draw_quad; world_draw puppet path (flash + squash + interpolation carry over); main adds rig parts to the atlas; atlas switched to linear filtering (2×-stored parts drawn rotated).
- Visual iterations: (1) a pale "hip wedge" showed during walk → near leg now drawn in front of the torso; (2) "zombie" jump arms → shoulders toned down. Mirroring verified numerically (facing left = exact mirror, diff 0.00).
- 846 tests pass (23 new in tests/test_puppet.py). Real GPU window run and 3,000 headless frames clean; puppet software draw ≈0.5 ms/frame.
- Bug (Matt asked to check): the walk ran backwards ("moonwalk") on the ceiling in both directions and on walls in one direction. Pre-existing (old sprites had it too): facing was only updated in floor/ceiling gravity and was applied in the character's own frame, which is upside down on the ceiling. Fix: physics FACING_AXIS + faces_right_when_moving(); world_phases sets facing in the character's frame for every gravity. Regression test drives all 4 gravities × 2 directions through World + puppet (mutation-checked: fails on the old logic), plus a test that FACING_AXIS matches the renderer's rotation convention. 848 tests pass.

## 2026-12-30: Anomaly no-repeat fix
- `pick_anomaly_room` now shuffles all rooms once per run seed and deals one per hole node, so a run never repeats a room while unused rooms remain. Existing seeds will show different anomaly rooms than before.
- 2 new tests in tests/test_core.py (the no-repeat test fails on the old picker). Suite green: 850 run, 804 passed, 46 skipped (headless Linux, no GPU). Re-run on the Mac to cover the skipped ones.

## 2026-12-30: Movement session
- [Task 0] Levels 05-08 spawn y 790 -> 772 (decision 11). New test: spawn data needs no engine correction. 851 tests run, green (46 GPU tests skipped, headless Linux).
- [Task 1] tests/test_room_solutions.py: scripted, state-driven solutions for 13 of 14 rooms on current physics. level_08 is walled off and unsolvable (expectedFailure test documents it). Enemies are removed in the scripts: they prove layouts. Hard landings cost 1 integrity in levels 01, 02, 03, 05 and 06. 854 tests run, green.
- [Task 2] Peak gravity now has a held and a released multiplier (both 2.5 for now, so today's arc is unchanged). InputFrame/InputBuffer carry `jump_held`. Behaviour fix: a jump tapped and released before landing gives a short hop; it used to give a full jump. New tests/test_jump_feel.py. 859 tests run, green.
- [Task 3] src/physics/feel_presets.py + JUMP_PRESETS in constants.py: Today / Gentle / Middle / Snappy. F4 cycles while the F3 overlay is open; the name shows bottom-left and in game_log.txt. Default is Today, which is unchanged, so the pinned gravity tests in test_core.py still hold and did not need editing. Jump speeds trimmed slightly from the brief (12.95 / 14.95 / 18.4) to match today's measured 231 px. Player physics, hard landings and walk-animation speed now read the active preset. 866 tests run, green.
- [Task 4] Jump corner correction: src/physics/collision.py `corner_nudge`, CORNER_CORRECTION_PX = 12. Only while moving against gravity, only into free space (walls and moving platforms count as solid), never when falling. New tests/test_corner_correction.py covers both sides, 4 orientations, the size limit, blocked slides and a 4,000-scene fuzz. Applies to every preset, including Today. 872 tests run, green.
- [Task 5] 873 tests run, green. Solve scripts now run under all 4 presets in the test suite. Also checked outside the suite: a search solver with live enemies (13/13 rooms, every preset, no hits taken), late-run gravity, and a random-input run at 5x gravity (no physics violations). The Overhang script now walks further before turning. Results in SUMMARY.md.
- [Follow-up] level_08 fixed (Matt approved): slab x 740 -> 900, width 1020 -> 860. The expected-failure test is gone; a script now covers the room under all 4 presets. Search with live enemies at node 7: solvable on every preset with no damage. 872 tests run, green (46 GPU tests skipped).

## 2026-12-31: Room turn prototype
- New src/rendering/room_view.py. With F3 open, F5 switches between turning the player (default, unchanged) and turning the room so gravity always points down. Presentation and controls only: physics, levels and solve scripts are untouched.
- The room (platforms, enemies, lights, particles, ripples) turns in 0.3 s; background layers and HUD stay still. The background scrolls by on-screen camera movement, so a turn never shifts it. Reduced-effects mode cuts instantly.
- In room-turn mode A/D and left/right always mean left/right on screen, and W/up only jumps (removes the overlap noted in Known bugs).
- The camera may show 80 px past a room's edge once turned, so the player isn't under the HUD.
- Works in both renderers (the software one skips the rotation zoom while turned). 13 new tests in tests/test_room_view.py. Full suite: 885 run, 0 skipped, green, including GPU tests under a software OpenGL driver.
- Follow-up: F4 and F5 never reached the game on Matt's Mac (no presses in game_log.txt; macOS likely intercepts them). Replaced with J (jump preset) and V (room turn), no overlay needed, with an on-screen message. The room now turns by default. Checked by driving the real main() with key events. 885 tests, green.

## 2026-12-31: G1 Star chart routes (Matt asked for G1)
- [Task 0] Health carries over (decision 12; it was decided but never built: Player.reset() refilled integrity on every room load). World.load_level keeps integrity (floor INTEGRITY_FLOOR_BETWEEN_ROOMS = 1); new run and death respawn restore 3; black holes never drop below 1. Information Paradox now restores exactly what the hole took (HOLE_RESOLVED carries integrity_lost), so at the floor it can't turn a black hole into a heal. tests/test_health_carryover.py (11, mutation-checked). 896 tests, green.
- [Task 1] src/data/run_map.py: NodeType (str enum), MapNode, RunMap.generate(seed): 8 depths × 3 lanes, straight link plus 50% neighbour link (never crossing), depth 1 all combat, later depths always mixed, ≤1 rest per depth in depths 3–7, combat level by depth tier, hidden 50/50 hole outcomes. G1 constants in constants.py. tests/test_run_map.py (17). Average chart: 13.5 combat, 8.5 hole, 2 rest nodes. 913 tests, green.
- [Task 2] RunState now holds run_map + path (lane per depth): choices(), choose() (raises on an unreachable lane), current_node, at_singularity, holes_entered_before_current(). combat_levels/hole_outcomes removed. pick_anomaly_room takes the route's hole slot, so no-repeat holds for any route. node_count and singularity_pressure unchanged (9 nodes). main auto-picks the first choice until Task 3 adds selection. Old fixed-sequence tests rewritten for the chart. 917 tests, green.
- [Task 3+4] Star chart screen and rest points (one commit: a rest node had to work before choosing nodes could ship). src/rendering/star_chart.py: vertical chart in a rect (start bottom, singularity top), shapes not text (diamond combat, ring anomaly, cross rest), travelled route drawn bright, nodes reachable from the highlighted one lit, header with integrity + fold stability, legend, two-line description of the highlighted node (holes: "No way to tell"). A/D or Left/Right move between reachable nodes (default straight ahead), ENTER commits. src/systems/rest.py: rest heals to 3, or +1 at pressure ≥ 0.6; GameState.REST + draw_rest_screen; ENTER advances. Node map functions moved out of screens.py; NODE_SEQUENCE removed. tests/test_star_chart.py (17, includes a full route start → win through main's flow). Real main() driven headless (software) and in a real GPU window: start → D → ENTER plays lane 3. 934 tests, green.
- [Task 5] Docs: ARCHITECTURE (run structure, star chart, rest), CHANGELOG (G1 entry; corrected the false carry-over claim), qa_checklist (G1 section), PLAYTEST_BUILD_BRIEF (Task 3 done, Task 2 left column = chart), SUMMARY. ROADMAP update proposed to Matt, not applied (needs approval). 934 tests, green.

## 2026-12-31: Playtest build (Matt away; ahead of the sprint order, see SESSION_PLAN.md)
- [Task 1] Developer keys: src/systems/dev_keys.py. Flow.dev_keys is on from source, off when frozen; FOLD_DEV_KEYS=1/0 overrides; logged at startup. Off: Tab, F, F3, J, V, number toggles do nothing (moved into _on_dev_key). DEBUG_ITEMS removed (F now also shows a toast). Esc with dev keys off: first press shows "Press Esc again to quit" for 2 s on any screen, second press inside the window quits; window close still quits at once. Toast timer now ticks on every screen and draws on menus. tests/test_dev_keys.py (18). 952 tests, green.
- [Task 2] Two-column node map. Left: star chart, one-row legend, selected-node description (small font), prompt. Right: src/rendering/build_panel.py — abilities with current chrono costs, modifiers n/6, artifacts; each item is name+rank (bright) running into its description (dim), small font (SMALL_FONT_SIZE 20), max 2 lines with an ellipsis. Deviation from the spec: names are in the small font, not the main one; at 28 px a full 9-item build can't fit 800×600. Header shows the next room's start: carried integrity, full chrono, stability. spacetime.dilation_cost(pressure) is now the one formula used by both the room and the screen (trap 1); NodeMapInfo carries the screen values (trap 2). Screenshots: docs/playtest/screens/node_map_{0,3,9}_items.png. tests/test_build_panel.py (8). Real GPU window drive clean. 960 tests, green.
- [Task 4] ./build/build_mac.sh succeeded (PyInstaller 6.22.3, 126 MB .app, still x86_64). Launched the built app: it runs the normal GPU loop (stack sample shows ModernGL draws and SDL GL swaps), logs "Developer keys off", rig/animation/shaders are bundled. Not checked: the puppet in play inside the built app (couldn't send keys to it). Logs and save land inside the .app (Contents/MacOS), the known pre-ship issue.
- [Task 5] tools/route_stats.py (+2 tests): over 500 seeds a route has 1–8 combat rooms (mean 4.5), 0–7 holes (mean 2.9), 0–5 rests (mean 0.6); 26% of runs offer a hole-free route, 9% an all-combat route. Finding for Matt: a hole is worth +2.5 stability on average, and white fully heals while black costs 1 integrity (never below 1), so holes are a favourable bet, not a risk. Not tuned (no difficulty changes this session). 962 tests, green.
- [Extra] Esc confirm verified in the real main() loop with FOLD_DEV_KEYS=0: a lone Esc didn't quit (ran 3 s), two quick presses did. Added .github/workflows/build-windows.yml (manual trigger: tests headless, then build_windows.bat, uploads the .exe) for the Windows smoke test. Committed, NOT pushed (pushing makes it live on GitHub); unverified until it runs on GitHub.
- [Close] ARCHITECTURE (dev keys, build panel, cost formula, route_stats, CI), CHANGELOG, qa_checklist, run-guide ticks, brief marked done, SUMMARY. ROADMAP diff proposed to Matt, not applied. 962 tests, green.

## 2026-12-31: Node map look (Matt picked Bonestell Descent as the placeholder)
- [Design] 10 node map directions, then 3 evolutions each for the 5 Matt kept, as a published page. Matt picked 01 Bonestell Descent (original) as the placeholder and asked to file the rest. Filed in docs/art/node-map-directions/ (page + README).
- [Build] src/rendering/bonestell.py: procedural painted backdrop (fixed seed, cached), node sprites per kind/state, curved arcs, singularity. star_chart.py now draws through it; layout, keys and texts unchanged; chart stays vertical at 800×600. Warmed at startup in main._build_gfx (11 ms). tests/test_bonestell.py (12; amber test mutation-checked). Real GPU loop drive clean. 974 tests, green.
- [Docs] ROADMAP (approved exception, sign-off task, parking note), CHANGELOG, ARCHITECTURE, qa_checklist, DECISIONS_NEEDED plan.

## 2026-12-31: In-game feature roadmap and time-immune platforms (Matt: "add this to the next session")
- [Roadmap] Matt set the in-game order: time-immune platforms next (approved exception); after the gate content → meta-progression (new options only, decided) → singularity pressure v2 (new module); merchant, abilities, holes postponed; first-run teaching last. Committed dca8e39.
- [Build] Moving platforms take "time_immune": true (level_data, level_renderer): they run at full speed whatever the world time scale, and still carry a rider while time is frozen. Marker: steel with dark bars across the short side (constants TIME_IMMUNE_*), both renderers. Movers now draw under static geometry so doors slide into floors.
- [Room] levels/anomaly_07.json "Two Clocks": a double door, plain and striped, never open together. Freeze the plain one open, wait for the striped one. Solve script in test_room_solutions (all presets, no integrity lost). Picker now has 7 rooms.
- [Fix] A mover sinking away from the player's feet no longer drags them down while static ground holds them. Found on Snappy: the 1 px drag put the player into the floor and validation ejected them outside the level (counted as a fall).
- [Tests] tests/test_time_immune.py (14): flag, behaviour, rider, sinking fix, marker, and Two Clocks (doors never open together, walking through fails, solution breaks if the striped door froze too). Real GPU loop driven into the room, frame checked. 988 tests, green.

## 2026-12-31: Display scaling (Matt: "yes")
- [Roadmap] Windows smoke test deferred to ship prep (Matt); playtest on Mac. Pushed.
- [Build] src/rendering/display.py: letterbox maths, starting window size from the desktop, fullscreen toggle, software present (smoothscale into the window), GPU viewport (clear whole window, then screen viewport = letterbox; every pass ends on ctx.screen.use()). main.py: resizable window at the starting size, VIDEORESIZE/WINDOWSIZECHANGED refit, F11 and Alt+Enter toggle on any screen (Alt+Enter is not a plain Enter). Overlay texture (menus, HUD) now linear-filtered.
- [Found] SDL2 Window.set_windowed segfaulted inside the game on the way back from fullscreen (isolated probes were fine); switched to pygame.display.toggle_fullscreen, which round-trips in both renderers. Software renderer black boxes round node sprites on macOS were pre-existing (frame copied the window's alpha channel); fixed with a 24-bit frame.
- [Checked] Real main() driven: GPU and software at 1200×900 start, resized to 1400×700 and 1000×963 (gameplay), four fullscreen toggles (1728×1084 GPU, 1496×935 software), no crash; frames inspected.
- [Tests] tests/test_display.py (15). 1003 tests, green.
- [Fix] Matt: Two Clocks isn't beatable. Cause: the solve script was frame-perfect; a person had ~0.6 s to walk through (40 frames). Retuned doors (opening 100 px; striped speed 2 over 264 px, cyan speed 1 over 132 px, same 264-frame cycle). Early/late freezes with a 0.33 s reaction now solve on every preset; at least 97 frames to walk through. Window test mutation-checked against the old layout (40 < 90). 1004 tests, green.
- [Build] Glide jump preset (Matt: "between Today and Gentle"): speeds scaled by 1.119, peak hang 1.5 held / 1.75 released (halfway), gravity 0.205 and jump speed 9.7 solved against the real sim for the same 231 px jump at 1.48 s air time (Today 1.67, Gentle 1.3). Every room's solve test passes under it. 1004 tests, green.

## 2026-12-31: Lock-in + HD frame (Matt: "Lock Glide. Implement the next steps.")
- [Task 0] Lock-in: Glide values are now the plain constants (gravity 0.205, jump 9.7, run 5.59, peak 1.5/1.75, hard landing 15.9); the other presets, the J switch and the HUD preset/turn labels are gone; the V switch is gone (room always turns; player-turn code kept for tests and as a fallback path, refactor later). CLAUDE.md Core Mechanic 2 and the movement reference updated. Preset-loop tests collapsed to Glide; all solve tests green. 998 tests, green.
- [Task a] World ×2 (refactor only). Golden recording first (tools/record_golden.py → tests/data/golden_x1.json: 15 solve runs + 8 enemy patrols). 55 world-space constants doubled (script, each printed), particle specs, PPM 50→100; src pixel literals (fall margin, boundary, zone outline, ground probe now GROUND_PROBE_DEPTH/INSET and one shared foot_probe); 15 level files via tools/scale_levels.py (whitelist, fails on unknown numeric fields). Rendering: camera shows VIEW 1600×1200 world units; GPU passes sized to VIEW (their output fills the frame viewport; overlay texture now sized to the uploaded surface); software draws the world at VIEW size and smooth-scales into the 800×600 frame; debug overlay scaled. Golden test (tests/test_world_scale.py): every room solves within ±2 steps and stays within 16 units of 2× the recording (pygame's int rounding moves edges by ≤ half an old unit); enemy patrols exact. 34 tests with hard-coded old-unit geometry updated (same meaning, doubled). Observation: with static platforms half as thick as any level uses (20 units), the fuzz test needed validation 3 times in 12k steps; at level-equivalent thickness it needs none. Real game driven (GPU + software): frame matches the pre-change frame. 1000 tests, green.
- [Task b] 16:9 frame: UI frame 1920×1080 (menus, HUD, toasts, debug overlay converted ×1.8; fonts 50/36); camera shows 2133×1200 world units; display letterboxes 16:9 (starting window in 1/8 steps, min half size: 1440×810 on this Mac). Node map rebuilt toward mockup 01: chart runs left→right toward a black hole with a tilted accretion disk, lanes drift down, planet limb bottom-left, leader-line caption at the selected node, choice brackets, current-position ring, build panel on a plate at right; new src/rendering/paint.py (numpy glows, gradients, shaded spheres, supersampled shapes, dashed curves); route arcs drawn at 2× and cached per route/selection. Found and fixed: GPU menus were far too dark (menu surface copied the window's junk alpha channel; now 24-bit, sky pixel (2,4,4) → (17,33,33)). Real game driven in GPU windowed and fullscreen: start, node map, gameplay. 1000 tests, green.
- [Task c] Deferred with a decision: the real remaining softness is Retina (pygame 2.6 draws at most 1728×1117 on a 3456×2234 panel; no high-DPI flag). Native-size buffers would change nothing on this Mac until that's solved. Written to DECISIONS_NEEDED.md (recommend pygame-ce at ship prep).
- [Task d] Puzzle rooms (1600 wide) in the 2133-wide view: space past the level edges drawn as hull in both renderers (LevelRenderer.outside(), never collided); camera now centres any room narrower than the view (it pinned them left: the old rule only centred when turned). Tests for both. App rebuilt and launched from the bundle (runs like the source version). 1002 tests, green.
- [Close] ARCHITECTURE (units and frames), CLAUDE.md (resolution conflict settled), ROADMAP (status, decisions: Retina, framed rooms; last session), CHANGELOG, qa_checklist, SUMMARY.

## 2026-12-31: Node map full window, pygame-ce (Matt)
- [Node map] Build panel removed from the node map; the chart uses the whole frame (CHART_RECT 1760×830, black hole radius 64). build_panel.py kept for a future build screen (PANEL_RECT); backdrop plate now optional. Screenshots: docs/playtest/screens/node_map.png and build_panel_{0,3,9}_items.png (old node_map_N_items removed). Menu + build screen logged in ROADMAP Up next 3. G1 answered: routes are interesting. 1002 tests, green.
- [pygame-ce] Probed in a side folder first: pygame.Window(opengl=True, allow_high_dpi=True) + core-profile attributes gives a 2× drawable that ModernGL draws into. Replaced pygame 2.6.1 with pygame-ce 2.5.6 in the base env; suite green unchanged. GPU path now opens that window (context.open_gl_window), Display works in real pixels (pixel ratio from the drawable), fullscreen via Window.set_fullscreen(desktop=True)/set_windowed (4 toggles clean, no segfault on ce), vsync via ctypes SDL_GL_SetSwapInterval on pygame-ce's own SDL, loader.prepare replaces convert(), WINDOWCLOSE quits. Real game: 2880×1620 windowed, 3456×1944 fullscreen letterbox. App rebuilt: runs; first launch ~28 s (Rosetta translating new Intel libraries), second ~2 s. 1002 tests, green.

## 2027-01-01: In-game menu (roadmap Up next 3; Matt: "start with the ingame menu")
- [Check] Matt: dilation and gravity can't be used together. Simulated every order at depth 0 and 7 in two rooms: both always fire; the likely cause is chrono running out (turned-gravity drain, dilation cost doubling late) with no feedback. Matt: no change.
- [Menu] src/systems/pause_menu.py (state, commands → actions), src/rendering/pause_screen.py (title card, blueprint build sheet), GameState.PAUSED, main wiring (Esc in PLAYING/NODE_MAP; frozen sim; resume zeroes the accumulator and drops queued presses; both renderers). Esc-twice tests moved to screens that keep it. tests/test_pause_menu.py (15). Real game driven on GPU and software: steps frozen while paused (48 for 110 frames), one step per frame after resume; screenshots docs/playtest/screens/menu.png and build_screen.png. 1017 tests, green.
- [Study] Menu design study (Matt: 20 best-in-class menus, approaches, recommendation per the Art Bible): docs/art/menu-directions/ and a published page. Recommended Mission Hold. No code changed.
- [Menu E] Build-forward pause (Matt picked E): pause_menu without pages (RESUME / QUIT), pause_screen plates (stats line; abilities with key and cost; all 6 modifier bays, empty dashed; artifacts), MenuFonts with 34/26 px plate fonts, veil 246. Removed draw_build_panel/PANEL_RECT and the blueprint page: superseded by the plates (reason logged here per CLAUDE.md); build_panel.py keeps NodeMapInfo, BuildItem, item_entries, wrap_runs. Real game on GPU and software: pause freezes, resume continues, Quit exits. 1017 tests, green.
- [Fidelity] Pause screen rebuilt to mockup E per the new AGENTS.md review: spec from the mockup's numbers (×1.2); Jost + Courier Prime (OFL) added; item `summary` field; drained frame (GPU copy-pass desaturate, greyscale HUD/menu surfaces; software greyscale copy). Review pass 1: fonts ~9% small, sentence case, hint over HUD → fixed; pass 2 matches (cap height 1.00). Images in docs/art/menu-directions/. Logged: game-wide fonts decision. 1018 tests, green.
- [Menu] BUILD back in the menu, greyed out and skipped (Matt). [Fonts] Jost + Courier Prime on every screen (Matt): loader default Jost Medium; Gfx mono/title/hero fonts; screens take mono=/title=. Review: pass 1 fixed reward overlap, missing → ◄ ► glyphs, weak title hierarchy, star chart header crowding; pass 2 raised thin mono text contrast. Sheets in docs/art/fonts-review/. 1019 tests, green.
