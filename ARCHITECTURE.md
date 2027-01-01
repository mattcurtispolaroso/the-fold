# The Fold: Architecture

How the code is put together today, and the rules that keep it that way. Read this before any structural change. The intended final module map (Modules 1–19) is in `CLAUDE.md` under "Full Module Architecture". This file describes what actually exists.

Snapshot: 2027-01-01 (after the HD frame, pygame-ce and the in-game menu).
- `src/`: ~9,200 lines.
- `main.py`: 919 lines.
- `constants.py`: 506 lines.
- Tests: 1017.

## 1. Big picture

```
            ┌──────────── main.py (orchestrator) ────────────┐
 keyboard → │ events → InputBuffer → World.step × N → StepEvents │
            │                    │                    │        │
            │            flow (GameState)     presentation    │
            │                                (camera, feel,    │
            │                                 particles, anim) │
            │                                         │        │
            │                       render: GPU path or software path
            │                       → Display: 1920×1080 frame letterboxed into the window
            └──────────────────────────────────────────────────┘
```

**Units and frames (HD frame, 2026-12-31).** Three sizes, never mixed:
- **World units** (physics, levels, camera): 2× the original 800×600 ruler (`WORLD_SCALE`). The player is 128×192; tiles are 80. `tools/scale_levels.py` converted the level files; `tests/test_world_scale.py` replays golden recordings (`tests/data/golden_x1.json`) to prove play is unchanged.
- **View**: the camera shows `VIEW_WIDTH × VIEW_HEIGHT` = 2133×1200 world units (16:9). GPU world passes (parallax, lights, post, particles, sprite batch) are sized to the view; software draws the world onto a view-sized surface and scales it. Rooms narrower than the view are centred and the space past their edges is drawn as hull (`LevelRenderer.outside()`, never collided).
- **Frame** (menus, HUD): 1920×1080, the HD reference; UI layout numbers are frame pixels. `FRAME_PER_UNIT` = 0.9 maps world to frame.

**Display scaling** (`src/rendering/display.py`). The frame is letterboxed (16:9) into any window size; only this last step knows the window. The window is resizable and opens at the largest 1/8 step of the frame that fits the desktop (min half size); F11 or Alt+Enter toggles fullscreen (GPU: `Window.set_fullscreen(desktop=True)` / `set_windowed()` on pygame-ce; software: `pygame.display.toggle_fullscreen`. On plain pygame 2.6 the SDL2 window calls segfaulted, one reason for pygame-ce). GPU: `Display.apply_gpu_viewport` clears the window and points the screen framebuffer's viewport at the letterbox, so every pass ending with `ctx.screen.use()` lands inside it. Software: draw into `Display.frame`, then `present_software` smooth-scales it. Opaque surfaces (`Display.frame`, the menu and world surfaces) are 24-bit: a plain Surface copies the macOS window's junk alpha channel, which broke sprite blending and made GPU menus far too dark. High-DPI (2026-12-31): the project uses **pygame-ce**. The GPU path opens a `pygame.Window(opengl=True, allow_high_dpi=True)` (`gpu/context.open_gl_window`), so a Retina Mac draws at its real pixels; `Display` converts window points to drawable pixels with the pixel ratio measured at startup. That window sets no display mode, so images go through `loader.prepare` instead of `convert()`, and vsync is set through pygame-ce's own SDL (`gpu/context.enable_vsync`; PyInstaller renames `.dylibs` to `__dot__dylibs` in the bundle). The software path still uses `display.set_mode`. World buffers stay 2133×1200 and menus 1920×1080, upscaled on a Retina panel (native-size buffers are a suggested next step).

Three ideas carry the whole design:

1. **Simulation is separate from presentation.**
   - `World` (in `src/systems/world.py`) owns every piece of gameplay state and only changes it inside `World.step(InputFrame)`.
   - Everything visual reads that state and reacts to the `StepEvents` that `step()` returns.
   - Presentation never writes back into the simulation.
2. **Fixed 60 Hz step, variable render rate.**
   - `main()` accumulates real time, capped at 0.05 s per frame, and runs as many `PHYSICS_DT` steps as fit.
   - It then renders at `alpha = accumulator / PHYSICS_DT` through `RenderInterpolator`.
   - Hitstop works by feeding zero time to the accumulator (`Feel.physics_time`).
3. **Determinism.**
   - The same snapshot plus the same `InputFrame` sequence gives the same state at any frame rate.
   - `World.snapshot()/restore()` (in `world_snapshot.py`) is tested by determinism and replay tests.
   - Seeds drive every random choice in a run.
   - This is what makes rewind (post-launch) and scripted solve tests possible.

## 2. Directory map

```
main.py               entry point and game loop: events → simulate → present → render
constants.py          every tunable value (physics, resources, feel, render, presets)
levels/               level JSON: level_01–08 (combat), anomaly_01–07 (puzzle rooms)
assets/
  data/items/         modifiers.json, artifacts.json, resonances.json
  data/animations/    player_puppet.json (puppet clips)
  sprites/players/player_1/rig/   puppet part PNGs + rig.json (generated, don't hand-edit)
  source/player_1/rig/            base.jpg + rig_def.json (the rig's source of truth)
  backgrounds/        background.png; layers/{sky,far,mid}.png drop-in slots
shaders/              GLSL 3.30 core: sprite, light, particle, post passes
src/
  physics/            gravity, collision, movement, validation, feel_presets
  levels/             level_data (load + validate JSON), level_renderer, light_data
  entities/           player, enemy (Temporal Echo), fold_predator, anchored
  systems/            world, world_phases, world_snapshot, input_frame, game_state,
                      events, combat, spacetime, level_generator, rest, dev_keys, logging_manager,
                      items/ (registry, manager, effects, offers)
  data/               run_state, run_map (star chart + its seeded generator), save_manager, items
  rendering/          camera, interpolation, animation, puppet, puppet_anim, helmet,
                      hud, screens, star_chart, build_panel, bonestell (painting primitives in `paint.py`), vfx, room_view, sprite_sheet, loader
  rendering/gpu/      context, atlas, sprite_batch, world_draw, layer, layer_images,
                      light_buffer, post_stack, lut, feel, feel_effects, particles,
                      shader_source, debug_overlay
tests/                unittest suites, discovered by test_game.py, run headless
tools/                rig_import, pose_guides, level_helper, atlas_packer, shader_watch, route_stats
build/                PyInstaller spec + build_mac.sh / build_windows.bat
.github/workflows/     build-windows.yml: manual CI build of the Windows .exe (tests first)
docs/                 engine audit, tech-art plan, playtest kit, art prompt workbook
```

`src/levels/` exists but isn't in `CLAUDE.md`'s layout tree. It is the Module 2 home and stays.

## 3. The simulation (`src/systems/`)

**`World`** holds:
- the player;
- the current level (`LevelRenderer`);
- enemies and `RunState`;
- Time Dilation and the `ItemManager`;
- cooldowns and gravity zones.

`World.step(inp)` runs the phases in `world_phases.py`, in order:

1. `tick_timers`
2. `update_zones`: gravity zones snap direction or scale strength
3. `apply_input`: jump, rotate (`try_rotate`, refused if there's no room), ability, held movement and facing
4. `integrate`: accelerate, then move and collide (sub-stepped, swept), then ground bookkeeping
5. `snap_back`: off-default gravity drains chrono and snaps back at 0
6. `hazards`: enemy hits, crush, falling out, goal

**`StepEvents`** reports what happened:
- `rotated`, `rotation_blocked`;
- `jumped`, `landed`, `hard_landed`;
- `hit`, `crushed`;
- `died` (cause), `run_over`;
- `goal`;
- `gravity_clamped`, `violations`.

`main.py` turns these into camera shake, hitstop, particles, screen changes and logs.

**Input:**
- `InputBuffer` collects key presses between steps. Each step consumes one `InputFrame` (held axes, `jump_held`, edge presses).
- Edge presses are never lost, even when several render frames pass between steps.

**Flow:**
- `GameState` (START, NODE_MAP, PLAYING, REWARD, HOLE_ENCOUNTER, REST, DEAD, WIN, PAUSED) is a small state machine held in `main.py`'s `Flow`.
- **In-game menu** (2027-01-01): Esc in PLAYING or NODE_MAP opens it (`GameState.PAUSED`). `src/systems/pause_menu.py` holds the state (selection, the screen to return to) and turns `MenuCommand`s into `MenuAction`s; `src/rendering/pause_screen.py` draws the build-forward pause screen (approach E, Matt), built to the mockup's numbers (`MENU_*` / `PLATE_*` in `constants.py`): the held frame drained to grey (GPU: `PostStack.set_desaturate` in the final copy pass plus greyscale copies of the HUD and menu surfaces; software: a greyscale copy of the frame), RESUME / QUIT in Jost, and every ability, modifier and artifact as an outlined plate with one short Courier Prime line (the item's `summary`) and rank rivets. Fonts live in `assets/fonts/` (Jost, Courier Prime, OFL); font sizes are calibrated because pygame renders them ~7-10% smaller than a browser at the same px size. BUILD is listed greyed out and skipped (`MENU_DISABLED`).
- **Fonts everywhere** (2027-01-01): `loader.load_font` defaults to Jost Medium (`FONT_PATH`); `Gfx` also carries `mono_font` (Courier Prime: data, key hints, HUD labels), `title_font` and `hero_font` (Jost Bold). Screen draw functions take optional `mono=` and `title=` fonts and fall back to the body font. Neither face has → ◄ ►; UI text uses › » « instead. `build_panel.py` now only holds the shared build data (`item_entries`, `BuildItem`, `NodeMapInfo`) and word wrapping. While paused nothing simulates; resuming zeroes the physics accumulator and drops queued presses.
- `World` simulates only in PLAYING.

**Run structure (star chart, G1):**
- `RunState` (in `src/data/run_state.py`) tracks fold stability, the depth reached (`current_node_idx`), the seed, the chart (`run_map`) and the route (`path`, one lane per depth).
- `RunMap.generate(seed)` (in `src/data/run_map.py`) builds 8 depths × 3 lanes of `MapNode`s (combat, hole or rest), then the singularity. Each node links straight up and sometimes to a neighbouring lane, so every node is reachable and links never cross. Combat nodes carry their level (tier follows depth); hole nodes carry their hidden white/black outcome.
- On the node map the player picks among `RunState.choices()` (A/D, ENTER). `choose()` raises on an unreachable lane. The run is always 9 nodes long, so `singularity_pressure` is unchanged.
- Hole nodes load an anomaly room from `level_generator.pick_anomaly_room(seed, hole_slot)`, where the slot is how many holes this route has entered. Rooms are shuffled once per seed, so none repeats while unused ones remain.
- Rest nodes heal through `systems/rest.py` (full early, +1 from pressure 0.6), then show the REST screen.
- **Integrity carries over between rooms** (`World.load_level` keeps it; new run and death respawn restore it). Chrono refills every room.

**Items:**
- `items/registry` loads the JSON.
- `ItemManager` subscribes owned items to the `EventBus`.
- `items/effects` holds the effect handlers.
- `items/offers` builds the seeded pick-1-of-3 rewards.
- To add an item: add a JSON entry, plus an effect handler only if the effect type is new.

**Developer keys:** `dev_keys.dev_keys_enabled()` decides once at startup (`Flow.dev_keys`): on from source, off in the built app, `FOLD_DEV_KEYS=1/0` overrides. When off, `main._on_dev_key` is never reached and Esc needs two presses (`ESC_CONFIRM_WINDOW`).

**Events:** `EventBus` (`events.py`) decouples items from the systems they react to. Emit `GameEvent`s; don't call across systems directly.

## 4. Physics (`src/physics/`)

- **Gravity** is a direction vector (`GravityDir`) in 4 orientations. R rotates counter-clockwise only.
- **Facing** is computed in the character's own frame (`FACING_AXIS`, `faces_right_when_moving`), so walking reads correctly on walls and ceilings.
- **Collision** is swept and sub-stepped, so nothing tunnels at any speed. `corner_nudge` gives jump corner correction (12 px) in all orientations. Moving platforms carry riders via `prev_rect`/`delta`.
- **Validation** (`validation.py`):
  - `find_safe_position`;
  - `try_rotate` (never rotates into geometry);
  - `ground_along_gravity` (puts spawns on the start-gravity surface);
  - `validate_player` (NaN guard, ejection, crush detection).
- **Bounds:** gravity strength is capped at 5×. All tunables live in `constants.py`.
- **Feel presets** (`feel_presets.py`): Today / Gentle / Middle / Snappy jump parameter sets. Player physics, hard landings and walk-animation speed read the active preset.

**Physics never imports from rendering, systems or data.**

## 5. Rendering (`src/rendering/`)

**Two renderers draw the same frame.**

- **GPU path** (ModernGL, `rendering/gpu/`), used when available:
  - `layer.py`: 5 parallax FBOs.
  - `world_draw.py`: draws the playfield into the play layer through `SpriteBatch` (one batched draw call; textured and solid quads) and the runtime atlas.
  - `light_buffer.py`: lights the mid and play layers.
  - `particles.py`: instanced particles.
  - `post_stack.py`: bloom → Fold distortion → LUT grade → vignette → grain (CRT stub) → upscale to the display.
  - HUD and fold tint skip post.
- **Software path:** plain pygame, kept as a fallback and for headless tests. It gets hitstop, shake, punch and intensity, but no sprite flash, squash or lighting. **It must keep passing tests.**

**Presentation helpers:**
- `camera.py`: follow with a dead zone, bounds, smooth shake, punch, rotation zoom.
- `interpolation.py`: draws between physics steps.
- `gpu/feel.py`: hitstop, flash, squash, reduced-effects intensity.
- `vfx.py`: CPU particle pool, recycled, never allocated mid-play.
- `room_view.py` (prototype, on by default): turns the room so gravity always points down on screen. Presentation and controls only.

**Player animation:**
- `PlayerAnimator` (`animation.py`) uses the **cut-out puppet** when a rig exists, and falls back to sprites otherwise.
- **The rig:** cut by `tools/rig_import.py` from one base image into parts (torso, upper_arm, forearm, thigh, shin, foot).
- **Kinematics:** `puppet.py` does forward kinematics in base-image coordinates. Each part rotates about its pivot, then its parent's transform applies.
- **Screen mapping:** facing mirror, squash with feet planted, gravity rotation, then scale to `PLAYER_SPRITE_HEIGHT`.
- **Far limbs** reuse the near-limb art, drawn behind the body and tinted darker.
- **Clips:** `puppet_anim.py` plays clips from `player_puppet.json`. Keyframed joint angles are eased, cross-faded over 0.12 s, and grounded so the lowest foot stays on the floor.
- **Angle convention:** positive means counter-clockwise on screen, which swings a hanging limb forward. Knees are negative; a forward torso lean is negative.

**Menus and HUD:** `hud.py`, `screens.py`, `star_chart.py` and `build_panel.py` (the two-column node map) are pure draws. The node map's values (carried integrity, next room's chrono, ability costs) arrive as a `NodeMapInfo` built in `main._node_map_info`; Time Dilation's cost comes from `spacetime.dilation_cost(pressure)`, the same formula the room charges. Pass values in; never import systems or data. `star_chart.py` reads run state duck-typed and draws the chart into a rectangle, so a later two-column layout can reuse it. Its look comes from `bonestell.py` (placeholder, 2026-12-31): a procedural painted backdrop cached per size, node sprites cached per kind and state, curved route arcs and the black hole. To change the look, replace `bonestell.py`; `star_chart.py` only decides positions and states.

## 6. Data and content

- **Levels:** `levels/*.json`.
  - Keys: `name`, `gravity_start`, `spawn`, `tile_size`, `level_width`, `level_height`, `goal`, `static_platforms`, `moving_platforms`. A moving platform may set `"time_immune": true`: Time Dilation doesn't freeze it, and it draws steel with dark bars instead of cyan.
  - Optional keys: `enemies`, `lights`, `gravity_zones`, `layers`, `gravity_multiplier`.
  - `level_data.py` validates on load; a bad file logs and falls back.
  - The spawn must rest on the start-gravity surface (`tests/test_spawn_grounding.py`).
  - Every room needs a scripted solve in `tests/test_room_solutions.py`.
- **Items:** `assets/data/items/*.json`. Each item has a `description` (reward screen) and a short `summary` (about 30 characters, the pause screen's one line; a test checks it fits).
- **Animation:** `assets/data/animations/player_puppet.json`. Tuning an animation means editing numbers here; it needs no new art.
- **Save:** `SaveManager` writes `MetaProgress` atomically (temp file, then rename). A corrupt save is backed up and the game starts fresh.
- **Logs:** `logs/` holds `game_log.txt`, `performance_log.txt` and `crash_log.txt`, with 10 MB rotation. The crash handler in `main()` writes player state and the last 50 physics frames.

## 7. Dependency rules

Target, from `CLAUDE.md`:
- Physics imports nothing from rendering, systems or data.
- Rendering imports nothing from systems or data.
- Entities import physics and rendering only.
- Systems import entities, physics and data.
- Data imports nothing.
- `main.py` imports systems only.

**Actual state (checked 2026-12-31):**

| Package | Imports from | Matches the rule? |
|---|---|---|
| physics | physics | yes |
| data | nothing | yes |
| levels | levels | yes |
| entities | physics | yes |
| systems | data, entities, levels, physics, systems | yes (levels is the Module 2 home) |
| rendering | entities, levels, physics, rendering | yes, no systems/data imports |
| main.py | data, entities, physics, rendering, systems | **no**: it wires everything up directly |

`main.py` importing rendering and data directly is a known, accepted deviation. As orchestrator it builds the renderer and services. Don't add business logic there. Leftover flow helpers (hole consequences, offer application, debug grants) are candidates to move into `systems/` in a refactor session.

## 8. Testing architecture

- **Runner:** `python test_game.py` discovers every `tests/test_*.py` (unittest) and runs headless (`SDL_VIDEODRIVER=dummy`). GPU tests skip without an OpenGL context; on the Mac they run.
- **Kinds of test:**
  - Unit tests per module.
  - Determinism and replay (`test_world.py`).
  - Fuzzing: random physics inputs, 1,000-rotation stress, corner-correction scenes.
  - **Scripted room solves** under every jump preset (`test_room_solutions.py`). These are the proof that a layout is beatable.
  - Spawn grounding.
  - Navigability geometry.
  - Pixel/visual checks for GPU modules.
- **Rule:** a bug fix gets a regression test that fails on the old code.

## 9. Extension points

| To add | Do this |
|---|---|
| A level or anomaly room | Add a JSON file in `levels/`, register it (`LEVELS` in `main.py` / `ANOMALY_LEVELS` in `level_generator.py`), add a scripted solve test, and follow the Puzzle Room Rules in `CLAUDE.md` |
| A modifier, artifact or resonance | Add a JSON entry in `assets/data/items/` (with a short `summary`); add an effect handler in `items/effects.py` only for a new effect type |
| An enemy type | Add a class in `src/entities/` (patrol/detect/chase state machine, `on_gravity_rotate`, Time Dilation response), plus a type name for level JSON in `world.spawn_enemies` |
| An animation clip | Add a clip in `player_puppet.json`, mapped in `puppet_anim.STATE_CLIPS` |
| A node type on the star chart | Add a `NodeType`, a roll in `run_map._layer_kinds`, a sprite in `bonestell._node_sprite` (and a legend entry in `star_chart._LEGEND`), and a branch in `main._on_enter_key` |
| A tunable | Add it to `constants.py`; never a literal in logic |
| A post effect | Add a shader in `shaders/` and a pass in `post_stack.py`, with a reduced-effects intensity |
| Parallax art | Drop PNGs into `assets/backgrounds/layers/`; no code change |

## 10. Size and shape budget

- A logic file is at most 300 lines; a function at most 40.
- `main.py` is exempt from the line count, but not from the "no business logic" rule.
- Over budget now:
  - `src/rendering/camera.py` (324 lines);
  - several `main.py` helpers.
- Fix them only in a dedicated refactor session, never alongside feature work.
