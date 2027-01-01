"""The Fold — entry point and game loop orchestrator.

The simulation lives in src/systems/world.py (World.step, fixed 60 Hz). This
file only orchestrates: it gathers input into an InputBuffer, steps the World,
reacts to the StepEvents it returns with presentation (camera, feel, particles,
animation), runs the screen flow (GameState), and renders.
"""
from __future__ import annotations

import math
import os
import sys
import time
from collections import deque
from dataclasses import dataclass, field

import pygame

from constants import (
    ANCHOR_INTEGRITY_MAX, BLACK_HOLE_STABILITY_COST, CHRONO_RESERVE_MAX, ESC_CONFIRM_TEXT,
    ESC_CONFIRM_WINDOW, FOLD_STABILITY_MAX, FONT_BOLD_PATH, FONT_MONO_PATH, GRAVITY_ROTATION_COST, HERO_TITLE_SIZE,
    MONO_FONT_SIZE, SCREEN_TITLE_SIZE, SMALL_FONT_SIZE,
    FOLD_TINT_MAX_ALPHA, FOLD_TINT_THRESHOLD, HARD_LAND_FLASH_DURATION, HARD_LAND_HITSTOP,
    HARD_LAND_PUNCH_DURATION, HARD_LAND_PUNCH_MAGNITUDE, HARD_LAND_SQUASH, HIT_FLASH_COLOR,
    HIT_FLASH_DURATION, HIT_HITSTOP, HIT_SHAKE_DURATION, HIT_SHAKE_INTENSITY,
    HOLE_ENCOUNTER_PHASE1_DURATION, HOLE_ENCOUNTER_PHASE2_DURATION, INTEGRITY_FLOOR_BETWEEN_ROOMS,
    JUMP_STRETCH, LAND_SQUASH,
    LUT_SIZE, MAX_RENDER_FPS, MODIFIER_CAP, PHYSICS_DT, PHYSICS_WATCHDOG_ENABLED,
    PHYSICS_WATCHDOG_THRESHOLD_MS, ROTATE_SHAKE_DURATION, ROTATE_SHAKE_INTENSITY,
    ROTATION_BLOCKED_SHAKE_DURATION, ROTATION_BLOCKED_SHAKE_INTENSITY, ROTATION_FLASH_DURATION,
    SCREEN_HEIGHT, SCREEN_WIDTH, VFX_POOL_SIZE, VIEW_HEIGHT, VIEW_WIDTH, VSYNC_ENABLED,
    WHITE_HOLE_STABILITY_RESTORE,
    TOAST_DURATION,
)
from src.data.items import OwnedItem
from src.data.run_map import NodeType
from src.data.save_manager import SaveManager
from src.entities.player import Player
from src.physics import gravity_is_vertical
from src.rendering.animation import PlayerAnimator, determine_player_state
from src.rendering.camera import Camera
from src.rendering.display import Display, desktop_size, starting_window_size
from src.rendering.gpu.atlas import RuntimeAtlas
from src.rendering.gpu.context import GPUContext, enable_vsync, open_gl_window, use_gpu_renderer
from src.rendering.gpu.debug_overlay import REDUCED_EFFECTS_KEY, draw_layer_timings, post_pass_for_key
from src.rendering.gpu.feel import Feel
from src.rendering.gpu.layer import LIGHT_TIMING_KEY, ParallaxStack
from src.rendering.gpu.layer_images import build_layer_images
from src.rendering.gpu.light_buffer import LightBuffer
from src.rendering.gpu.lut import load_lut
from src.rendering.gpu.particles import ParticleRenderer
from src.rendering.gpu.post_stack import PostStack
from src.rendering.gpu.sprite_batch import SpriteBatch
from src.rendering.gpu.world_draw import gpu_draw_world
from src.rendering.hud import (
    draw_debug_overlay, draw_flash_overlay, draw_fold_tint, draw_hud, draw_impact_flash,
    draw_toast, draw_world,
)
from src.rendering.interpolation import RenderInterpolator, step_alpha
from src.rendering.loader import load_background, load_font
from src.rendering.room_view import RoomView
from src.rendering.pause_screen import MenuFonts, build_plates, draw_menu_overlay, load_menu_fonts
from src.rendering.screens import (
    draw_death_screen, draw_hole_screen, draw_rest_screen, draw_reward_screen, draw_start_screen,
    draw_win_screen,
)
from src.rendering.build_panel import NodeMapInfo
from src.rendering.star_chart import draw_node_map, warm_node_map
from src.rendering.vfx import ParticlePool
from src.systems.dev_keys import dev_keys_enabled, esc_should_quit
from src.systems.events import EventBus, GameEvent
from src.systems.game_state import GameState
from src.systems.input_frame import InputBuffer
from src.systems.items import load_item_registry
from src.systems.items.offers import generate_offers
from src.systems.level_generator import pick_anomaly_room
from src.systems.pause_menu import MENU_DISABLED, MENU_ITEMS, MenuAction, MenuCommand, PauseMenu
from src.systems.logging_manager import LoggingManager
from src.systems.rest import apply_rest, rest_heal_amount
from src.systems.spacetime import dilation_cost
from src.systems.world import StepEvents, World

WIDTH, HEIGHT = SCREEN_WIDTH, SCREEN_HEIGHT    # UI frame: menus, HUD, overlays
VIEW = (VIEW_WIDTH, VIEW_HEIGHT)              # world units the camera shows (scaled into the frame)
FRAME_PER_UNIT = HEIGHT / VIEW_HEIGHT         # frame pixels per world unit
OPAQUE_DEPTH = 24                             # bits per pixel for surfaces with no transparency
WINDOW_TITLE = "The Fold"
JUMP_KEYS = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)
REWARD_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3}
REWARD_SKIP_KEYS = (pygame.K_s, pygame.K_0)
MAP_LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
MAP_RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)
SOFTWARE_ZOOM_EPSILON = 0.005  # software path only scales the world surface beyond this zoom

# When frozen by PyInstaller, _MEIPASS holds bundled read-only data (assets,
# levels, item JSONs). Writable files (save, logs) go next to the executable
# so they persist across relaunches and aren't lost when the temp dir clears.
if getattr(sys, "frozen", False):
    BASE_DIR: str = sys._MEIPASS                          # type: ignore[attr-defined]
    WRITABLE_DIR: str = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    WRITABLE_DIR = BASE_DIR

LEVEL_DIR = os.path.join(BASE_DIR, "levels")
LEVELS = [os.path.join(LEVEL_DIR, f"level_{i:02d}.json") for i in range(1, 9)]


@dataclass
class Flow:
    """Screen-flow and presentation timers (frame time; not simulation state)."""

    state: GameState = GameState.START
    debug_draw: bool = False
    accumulator: float = 0.0          # physics time owed (fixed-step accumulator)
    flash_timer: float = 0.0          # rotation flash overlay
    impact_flash_timer: float = 0.0   # hard-landing flash overlay
    toast: str = ""                   # message for a development switch
    toast_timer: float = 0.0
    hole_timer: float = 0.0
    hole_is_white: bool = False
    reward_offers: list = field(default_factory=list)
    pending_node_advance: bool = False
    map_lane: int | None = None       # lane highlighted on the star chart (None: default)
    rest_healed: int = 0              # integrity gained at the last rest point
    dev_keys: bool = True             # Tab, F, F3, number toggles (off in the built app)
    quit_confirm_timer: float = 0.0   # Esc pressed once; a second press inside this window quits
    current_level_idx: int = 0
    watchdog_strikes: int = 0
    render_alpha: float = 1.0
    draw_pos: tuple[float, float] = (0.0, 0.0)   # interpolated player centre
    player_state: object = None
    pause: PauseMenu = field(default_factory=PauseMenu)   # the in-game menu (GameState.PAUSED)


@dataclass
class Presentation:
    """Everything that reacts to the simulation but never drives it."""

    camera: Camera
    feel: Feel
    particles: ParticlePool
    animator: PlayerAnimator
    interp: RenderInterpolator
    logger: LoggingManager


# --- Small helpers -------------------------------------------------------------

def _held_axes(keys: object, view: RoomView | None = None) -> tuple[int, int]:
    """(move_x, move_y) from held keys: A/D or ←/→, and W/S or ↑/↓.

    When the room turns, left/right always means left/right on screen and W/↑ only jumps.
    """
    move_x = -1 if (keys[pygame.K_LEFT] or keys[pygame.K_a]) else (
        1 if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) else 0)
    if view is not None and view.enabled:
        return view.world_axes(move_x)
    move_y = -1 if (keys[pygame.K_UP] or keys[pygame.K_w]) else (
        1 if (keys[pygame.K_DOWN] or keys[pygame.K_s]) else 0)
    return move_x, move_y


def _physics_frame(player: Player) -> dict:
    """Lightweight per-step record for the crash log (no deep copy of the player)."""
    return {"px": player.px, "py": player.py, "vx": player.vx, "vy": player.vy,
            "on_ground": player.on_ground, "gravity_dir": player.gravity_dir}


def _owned_item_list(run_state: object) -> list:
    """Convert run_state.owned_items dicts to OwnedItem instances."""
    return [OwnedItem(id=e["id"], rank=e.get("rank", 1)) for e in run_state.owned_items]


def _apply_hole_consequences(run_state: object, player: object, is_white: bool) -> int:
    """Apply resource consequences of a resolved hole. Returns the integrity lost (0 or 1)."""
    before = player.anchor_integrity
    if is_white:
        player.anchor_integrity = ANCHOR_INTEGRITY_MAX
        run_state.fold_stability = min(
            FOLD_STABILITY_MAX, run_state.fold_stability + WHITE_HOLE_STABILITY_RESTORE)
    else:
        player.anchor_integrity = max(INTEGRITY_FLOOR_BETWEEN_ROOMS, player.anchor_integrity - 1)
        run_state.fold_stability = max(0.0, run_state.fold_stability - BLACK_HOLE_STABILITY_COST)
        run_state.deaths += 1
        run_state.last_death_cause = "black hole"
    return max(0, before - player.anchor_integrity)


def _apply_offer(offer: object, run_state: object, item_manager: object, item_registry: object) -> None:
    """Apply a picked offer to run_state and sync the item manager."""
    if offer.is_paradox:
        run_state.fold_stability -= offer.paradox_cost
        run_state.paradox_spent += offer.paradox_cost
        if run_state.fold_stability <= 0.0:
            run_state.last_death_cause = "paradox artifact"
    entry = {"id": offer.item_def.id, "rank": offer.target_rank}
    owned = list(run_state.owned_items)
    if offer.is_rank_up:
        owned = [entry if e["id"] == entry["id"] else e for e in owned]
    else:
        if offer.item_def.tier == "modifier":  # at the modifier cap, drop the oldest modifier
            mods = [i for i, e in enumerate(owned) if _is_modifier(item_registry, e["id"])]
            if len(mods) >= MODIFIER_CAP:
                owned.pop(mods[0])
        owned.append(entry)
    run_state.owned_items = owned
    item_manager.sync_owned(_owned_item_list(run_state))


def _is_modifier(item_registry: object, item_id: str) -> bool:
    """True if the item exists and is a modifier."""
    defn = item_registry.get_item(item_id)
    return defn is not None and defn.tier == "modifier"


def _grant_debug_items(run_state: object, item_manager: object, item_registry: object) -> None:
    """Grant one of each item at rank 1 for playtesting (developer key F)."""
    owned = [OwnedItem(id=defn.id, rank=1) for defn in item_registry.all_items()]
    run_state.owned_items = [{"id": o.id, "rank": o.rank} for o in owned]
    item_manager.sync_owned(owned)


# --- Presentation reacting to the simulation -----------------------------------

def _reset_presentation(world: World, pres: Presentation, flow: Flow) -> None:
    """After a level load or respawn: camera to spawn, no interpolation streak, effects cleared."""
    pres.interp.snap()
    pres.camera.set_bounds(world.level.level_width, world.level.level_height)
    pres.camera.x, pres.camera.y = world.level.spawn
    pres.camera.view.snap(tuple(world.player.gravity_dir))
    pres.feel.reset()
    _update_helmet(world, pres)
    flow.accumulator = flow.flash_timer = 0.0


def _update_helmet(world: World, pres: Presentation) -> None:
    """Helmet visor is up only in the default (down) gravity."""
    if world.player.gravity_dir == (0, 1):
        pres.animator.helmet.request_off()
    else:
        pres.animator.helmet.request_on()


def _present_step(ev: StepEvents, world: World, pres: Presentation, flow: Flow) -> None:
    """React to one simulation step: log violations, then camera / feel / particles."""
    p = world.player
    for issue in ev.violations:
        pres.logger.log_physics_violation("player", issue)
    if ev.gravity_clamped:
        pres.logger.log_physics_violation("gravity", f"combined multiplier clamped to {world.gravity_mult:.2f}")
    if ev.rotated is not None:
        pres.camera.on_gravity_rotate()
        pres.camera.view.turn_to(tuple(p.gravity_dir), instant=pres.feel.reduced_effects)
        pres.feel.rotation_cinematic()
        pres.feel.shake(ROTATE_SHAKE_INTENSITY, ROTATE_SHAKE_DURATION)
        pres.feel.gravity_bend(p.gravity_dir)
        pres.particles.emit_rotation_burst(p.px, p.py)
        _update_helmet(world, pres)
        flow.flash_timer = ROTATION_FLASH_DURATION
    if ev.rotation_blocked:
        pres.feel.shake(ROTATION_BLOCKED_SHAKE_INTENSITY, ROTATION_BLOCKED_SHAKE_DURATION)
    if ev.jumped:
        pres.feel.squash(JUMP_STRETCH)
    if ev.landed or ev.hard_landed:
        pres.animator.notify_landed()
        pres.particles.emit_landing_dust(p.px, p.py, p.player_w, p.player_h, p.gravity_dir)
    if ev.landed:
        pres.feel.squash(LAND_SQUASH)
    if ev.hard_landed:
        _present_hard_landing(world, pres, flow)
    if ev.hit or ev.crushed:
        pres.feel.hitstop(HIT_HITSTOP)
        pres.feel.flash(HIT_FLASH_COLOR, HIT_FLASH_DURATION)
        pres.feel.shake(HIT_SHAKE_INTENSITY, HIT_SHAKE_DURATION)
        pres.particles.emit_hit_spark(p.px, p.py, p.gravity_dir)


def _present_hard_landing(world: World, pres: Presentation, flow: Flow) -> None:
    """Sparks, a punch along gravity, a strong squash, a short hitstop and a red flash."""
    p = world.player
    gx, gy = p.gravity_dir
    pres.particles.emit_hit_spark(p.px, p.py, p.gravity_dir)
    pres.feel.punch(gx * HARD_LAND_PUNCH_MAGNITUDE, gy * HARD_LAND_PUNCH_MAGNITUDE,
                    HARD_LAND_PUNCH_DURATION)
    pres.feel.squash(HARD_LAND_SQUASH)
    pres.feel.hitstop(HARD_LAND_HITSTOP)
    flow.impact_flash_timer = HARD_LAND_FLASH_DURATION


# --- Simulation driving (fixed step) -------------------------------------------

def _simulate(world: World, pres: Presentation, flow: Flow, inputs: InputBuffer,
              history: deque, registry: object) -> None:
    """Run every physics step owed this frame, presenting each; handle death and goal."""
    keys = pygame.key.get_pressed()
    inputs.set_held(*_held_axes(keys, pres.camera.view), jump=any(keys[k] for k in JUMP_KEYS))
    while flow.accumulator >= PHYSICS_DT:
        pres.interp.begin_step(world.player, world.active_enemies)
        started = time.perf_counter()
        ev = world.step(inputs.take())
        _watchdog(flow, pres.logger, (time.perf_counter() - started) * 1000, world)
        history.append(_physics_frame(world.player))
        flow.accumulator -= PHYSICS_DT
        _present_step(ev, world, pres, flow)
        if ev.died is not None:
            _on_death(ev, world, pres, flow)
            return
        if ev.goal:
            _on_goal(world, flow, registry)
            return


def _watchdog(flow: Flow, logger: LoggingManager, step_ms: float, world: World) -> None:
    """Log slow physics steps; CRITICAL after 3 in a row (CLAUDE.md physics watchdog)."""
    if PHYSICS_WATCHDOG_ENABLED and step_ms > PHYSICS_WATCHDOG_THRESHOLD_MS:
        flow.watchdog_strikes += 1
        level = "CRITICAL" if flow.watchdog_strikes >= 3 else "WARNING"
        logger.log_performance(f"{level}: Physics step slow", step_ms,
                               len(world.level.collision_rects()))
    else:
        flow.watchdog_strikes = 0


def _on_death(ev: StepEvents, world: World, pres: Presentation, flow: Flow) -> None:
    """The World already charged stability and respawned (or ended the run)."""
    if ev.run_over:
        flow.state = GameState.DEAD
    _reset_presentation(world, pres, flow)


def _on_goal(world: World, flow: Flow, registry: object) -> None:
    """Room cleared: resolve the hole (anomaly rooms) or offer rewards (combat rooms)."""
    rs = world.run_state
    world.bus.emit(GameEvent.ROOM_CLEARED)
    if world.anomaly_pending:
        flow.hole_is_white = rs.current_hole_is_white()
        lost = _apply_hole_consequences(rs, world.player, flow.hole_is_white)
        world.bus.emit(GameEvent.HOLE_RESOLVED, is_white=flow.hole_is_white, integrity_lost=lost)
        flow.hole_timer = HOLE_ENCOUNTER_PHASE1_DURATION + HOLE_ENCOUNTER_PHASE2_DURATION
        world.anomaly_pending = False
        flow.state = GameState.HOLE_ENCOUNTER
    else:
        flow.reward_offers = generate_offers(
            registry, _owned_item_list(rs), rs.run_seed, rs.current_node_idx,
            getattr(rs, "extra_reward_options", 0))
        flow.pending_node_advance = True
        flow.state = GameState.REWARD
    flow.accumulator = flow.flash_timer = 0.0
    world.time_dilation.reset()


def _present_frame(world: World, pres: Presentation, flow: Flow, frame_dt: float) -> None:
    """Per-frame presentation after stepping: interpolation, camera, feel, animation, timers."""
    flow.flash_timer = max(0.0, flow.flash_timer - frame_dt)
    flow.impact_flash_timer = max(0.0, flow.impact_flash_timer - frame_dt)
    pres.particles.update(frame_dt)
    p = world.player
    flow.render_alpha = step_alpha(flow.accumulator, PHYSICS_DT)
    flow.draw_pos = pres.interp.player_pos(p, flow.render_alpha)
    pres.camera.update(*flow.draw_pos, frame_dt)
    pres.feel.track_dilation(world.time_dilation.is_active, p.px, p.py)
    pres.feel.update(frame_dt)
    flow.player_state = determine_player_state(
        p.on_ground, p.vx, p.vy, p.gravity_dir, p.move_input, pres.animator._land_timer)
    lateral_speed = p.vx if gravity_is_vertical(p.gravity_dir) else p.vy
    pres.animator.update(frame_dt, flow.player_state, lateral_speed)


# --- Screen flow (event-time UI, never simulation) ----------------------------

def _enter_level(world: World, pres: Presentation, flow: Flow, inputs: InputBuffer,
                 path: str, anomaly: bool = False) -> None:
    """Load a room and start playing it."""
    world.load_level(path, anomaly=anomaly)
    _reset_presentation(world, pres, flow)
    inputs.clear()
    flow.state = GameState.PLAYING


def _on_enter_key(world: World, pres: Presentation, flow: Flow, inputs: InputBuffer,
                  meta: object, save_manager: SaveManager) -> None:
    """ENTER advances the start / node map / end screens."""
    rs = world.run_state
    if flow.state is GameState.START:
        world.new_run()
        flow.state = GameState.NODE_MAP
        flow.accumulator = 0.0
    elif flow.state is GameState.NODE_MAP:
        if not rs.at_singularity and not rs.has_chosen:
            rs.choose(_selected_lane(rs, flow))
            flow.map_lane = None
        node_type = rs.current_node_type
        if node_type is NodeType.COMBAT:
            flow.current_level_idx = rs.combat_level_for_current_node()
            _enter_level(world, pres, flow, inputs, LEVELS[flow.current_level_idx])
        elif node_type is NodeType.HOLE:
            _enter_level(world, pres, flow, inputs,
                         pick_anomaly_room(rs.run_seed, rs.holes_entered_before_current()),
                         anomaly=True)
        elif node_type is NodeType.REST:
            flow.rest_healed = apply_rest(world.player, rs.singularity_pressure)
            flow.state = GameState.REST
        elif node_type is NodeType.SINGULARITY:
            flow.state = GameState.WIN
    elif flow.state is GameState.REST:
        rs.advance_node()
        flow.state = GameState.NODE_MAP
    elif flow.state in (GameState.DEAD, GameState.WIN):
        meta.record_run(won=flow.state is GameState.WIN, fold_stability=rs.fold_stability,
                        nodes_reached=rs.current_node_idx)
        save_manager.save(meta)
        flow.state = GameState.START
        rs.is_active = False
        flow.current_level_idx = 0
        world.load_level(LEVELS[0], announce=False)


def _selected_lane(rs: object, flow: Flow) -> int | None:
    """The highlighted star-chart lane: the player's pick, else straight ahead, else the middle."""
    if rs.at_singularity:
        return None
    choices = rs.choices()
    if flow.map_lane in choices:
        return flow.map_lane
    if rs.path and rs.path[-1] in choices:
        return rs.path[-1]
    return choices[len(choices) // 2]


def _on_map_key(key: int, rs: object, flow: Flow) -> None:
    """A/D or Left/Right move the highlight between the reachable nodes."""
    lane = _selected_lane(rs, flow)
    if lane is None:
        return
    choices = rs.choices()
    step = -1 if key in MAP_LEFT_KEYS else 1 if key in MAP_RIGHT_KEYS else 0
    flow.map_lane = choices[max(0, min(len(choices) - 1, choices.index(lane) + step))]


def _on_reward_key(key: int, world: World, flow: Flow, registry: object) -> None:
    """1-4 pick an offer (if takeable), S/0 skip; either returns to the node map."""
    skip = key in REWARD_SKIP_KEYS
    picked = REWARD_KEYS.get(key)
    if not skip and (picked is None or picked >= len(flow.reward_offers)):
        return
    if not skip:
        offer = flow.reward_offers[picked]
        if offer.takeable(world.run_state.fold_stability):
            _apply_offer(offer, world.run_state, world.item_manager, registry)
    if flow.pending_node_advance:
        world.run_state.advance_node()
    flow.state = GameState.NODE_MAP
    flow.reward_offers = []
    flow.pending_node_advance = False


def _toast(flow: Flow, pres: Presentation, text: str) -> None:
    """Show a short message on screen and log it."""
    flow.toast, flow.toast_timer = text, TOAST_DURATION
    pres.logger.log_event(text)


def _on_playing_key(key: int, world: World, pres: Presentation, flow: Flow,
                    inputs: InputBuffer, gpu_post: PostStack | None, registry: object) -> None:
    """Gameplay keys become InputBuffer presses; developer keys act immediately when enabled."""
    if flow.dev_keys:
        _on_dev_key(key, world, pres, flow, inputs, gpu_post, registry)
    if key == pygame.K_r:
        inputs.press_rotate()
    if key == pygame.K_e:
        inputs.press_dilate()
    if key in JUMP_KEYS:
        inputs.press_jump()


def _on_dev_key(key: int, world: World, pres: Presentation, flow: Flow,
                inputs: InputBuffer, gpu_post: PostStack | None, registry: object) -> None:
    """Developer keys: level skip, overlay, post toggles, free items."""
    if key == pygame.K_TAB:
        flow.current_level_idx = (flow.current_level_idx + 1) % len(LEVELS)
        _enter_level(world, pres, flow, inputs, LEVELS[flow.current_level_idx])
    elif key == pygame.K_F3:
        flow.debug_draw = not flow.debug_draw
    elif flow.debug_draw and gpu_post is not None and post_pass_for_key(key):
        gpu_post.toggle(post_pass_for_key(key))
    elif flow.debug_draw and key == REDUCED_EFFECTS_KEY:
        pres.feel.toggle_reduced_effects()
    elif key == pygame.K_f:
        _grant_debug_items(world.run_state, world.item_manager, registry)
        _toast(flow, pres, "DEV: one of every item granted")


def _on_escape(flow: Flow, pres: Presentation) -> bool:
    """Returns True when this Esc press should quit; otherwise arms the confirm window."""
    if esc_should_quit(flow.dev_keys, flow.quit_confirm_timer):
        return True
    flow.quit_confirm_timer = ESC_CONFIRM_WINDOW
    _toast(flow, pres, ESC_CONFIRM_TEXT)
    flow.toast_timer = ESC_CONFIRM_WINDOW
    return False


PAUSABLE_STATES = (GameState.PLAYING, GameState.NODE_MAP)   # Esc opens the in-game menu here
_MENU_KEYS = {pygame.K_w: MenuCommand.UP, pygame.K_UP: MenuCommand.UP,
              pygame.K_s: MenuCommand.DOWN, pygame.K_DOWN: MenuCommand.DOWN,
              pygame.K_RETURN: MenuCommand.SELECT, pygame.K_KP_ENTER: MenuCommand.SELECT,
              pygame.K_ESCAPE: MenuCommand.BACK, pygame.K_BACKSPACE: MenuCommand.BACK}


def _open_menu(flow: Flow) -> None:
    """Freeze the current screen under the in-game menu."""
    flow.pause.open(flow.state)
    flow.state = GameState.PAUSED


def _on_menu_key(key: int, flow: Flow, inputs: InputBuffer) -> bool:
    """A key while the menu is open. Returns True when the player chose Quit."""
    command = _MENU_KEYS.get(key)
    if command is None:
        return False
    action = flow.pause.press(command)
    if action is MenuAction.RESUME:
        flow.state = flow.pause.resume_state
        flow.accumulator = 0.0      # no physics owed for the time spent in the menu
        inputs.take()               # drop presses queued before the menu opened
    return action is MenuAction.QUIT


def _screen_under(flow: Flow) -> GameState:
    """The screen to draw: the paused one while the menu is open."""
    return flow.pause.resume_state if flow.state is GameState.PAUSED else flow.state


def _tick_ui_timers(flow: Flow, frame_dt: float) -> None:
    """Frame-time UI timers that run on every screen (toast, Esc confirm)."""
    flow.toast_timer = max(0.0, flow.toast_timer - frame_dt)
    flow.quit_confirm_timer = max(0.0, flow.quit_confirm_timer - frame_dt)


def _is_fullscreen_key(event: pygame.event.Event) -> bool:
    """F11, or Alt+Enter: toggle fullscreen on any screen."""
    alt_enter = event.key == pygame.K_RETURN and bool(getattr(event, "mod", 0) & pygame.KMOD_ALT)
    return event.key == pygame.K_F11 or alt_enter


def _handle_display_event(event: pygame.event.Event, display: Display | None) -> bool:
    """Window resizes and the fullscreen keys. Returns True when the event was used."""
    if display is None:
        return False
    if event.type in (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED):
        display.on_resize()
        return True
    if event.type == pygame.KEYDOWN and _is_fullscreen_key(event):
        display.toggle_fullscreen()
        return True
    return False


def _handle_events(world: World, pres: Presentation, flow: Flow, inputs: InputBuffer,
                   meta: object, save_manager: SaveManager, gpu_post: PostStack | None,
                   registry: object, display: Display | None = None) -> bool:
    """Process this frame's events. Returns False when the game should quit."""
    for event in pygame.event.get():
        if event.type in (pygame.QUIT, pygame.WINDOWCLOSE):
            return False
        if _handle_display_event(event, display):
            continue
        if event.type == pygame.KEYUP and event.key in JUMP_KEYS:
            inputs.release_jump()
        if event.type != pygame.KEYDOWN:
            continue
        if flow.state is GameState.PAUSED:
            if _on_menu_key(event.key, flow, inputs):
                return False
            continue
        if event.key == pygame.K_ESCAPE:
            if flow.state in PAUSABLE_STATES:
                _open_menu(flow)
            elif _on_escape(flow, pres):
                return False
            continue
        if event.key == pygame.K_RETURN and flow.state is not GameState.PLAYING:
            _on_enter_key(world, pres, flow, inputs, meta, save_manager)
        elif flow.state is GameState.REWARD:
            _on_reward_key(event.key, world, flow, registry)
        elif flow.state is GameState.NODE_MAP:
            _on_map_key(event.key, world.run_state, flow)
        elif flow.state is GameState.PLAYING:
            _on_playing_key(event.key, world, pres, flow, inputs, gpu_post, registry)
    return True


# --- Rendering -----------------------------------------------------------------

@dataclass
class Gfx:
    """Everything needed to draw a frame (both renderers)."""

    screen: pygame.Surface
    font: pygame.font.Font
    background: pygame.Surface | None
    surfaces: dict[str, pygame.Surface]
    small_font: pygame.font.Font | None = None
    menu_fonts: MenuFonts | None = None          # pause screen faces (Jost, Courier Prime)
    mono_font: pygame.font.Font | None = None     # Courier Prime: data, key hints, HUD labels
    title_font: pygame.font.Font | None = None    # Jost Bold: screen titles
    hero_font: pygame.font.Font | None = None     # Jost Bold: THE FOLD on the start screen
    display: Display | None = None        # window scaling; None draws straight to `screen`
    gpu_ctx: GPUContext | None = None
    atlas: RuntimeAtlas | None = None
    batch: SpriteBatch | None = None
    parallax: ParallaxStack | None = None
    lights: LightBuffer | None = None
    post: PostStack | None = None
    particles: ParticleRenderer | None = None

    @property
    def gpu_ready(self) -> bool:
        """True when the full GPU pipeline is up."""
        return None not in (self.gpu_ctx, self.batch, self.parallax, self.lights, self.post,
                            self.particles)


def _node_map_info(world: World) -> NodeMapInfo:
    """What the node map shows for the next room: carried integrity, full chrono, current costs."""
    pressure = world.run_state.singularity_pressure
    return NodeMapInfo(integrity=world.player.anchor_integrity, chrono=CHRONO_RESERVE_MAX,
                       dilation_cost=dilation_cost(pressure), rotation_cost=GRAVITY_ROTATION_COST,
                       rest_heal=rest_heal_amount(pressure))


def _draw_menu_screen(surf: pygame.Surface, gfx: Gfx, world: World, flow: Flow, meta: object,
                      registry: object, at_modifier_cap: bool) -> None:
    """Draw whichever non-playing screen is active onto `surf`."""
    rs, f, state = world.run_state, gfx.font, _screen_under(flow)
    mono = gfx.mono_font or f
    if state is GameState.START:
        draw_start_screen(surf, f, WIDTH, HEIGHT, meta, mono=mono, title=gfx.hero_font)
    elif state is GameState.NODE_MAP:
        draw_node_map(surf, f, gfx.small_font or f, rs, WIDTH, HEIGHT,
                      _selected_lane(rs, flow), _node_map_info(world), mono=mono)
    elif state is GameState.REST:
        draw_rest_screen(surf, f, flow.rest_healed, world.player.anchor_integrity, WIDTH, HEIGHT, mono=mono,
                         title=gfx.title_font)
    elif state is GameState.REWARD:
        draw_reward_screen(surf, f, flow.reward_offers, rs.fold_stability, WIDTH, HEIGHT,
                           at_modifier_cap=at_modifier_cap, mono=mono, title=gfx.title_font)
    elif state is GameState.HOLE_ENCOUNTER:
        draw_hole_screen(surf, f, flow.hole_timer, flow.hole_is_white, WIDTH, HEIGHT)
    elif state is GameState.DEAD:
        draw_death_screen(surf, f, rs, WIDTH, HEIGHT, meta, mono=mono, title=gfx.title_font)
    elif state is GameState.WIN:
        draw_win_screen(surf, f, rs, WIDTH, HEIGHT, meta, mono=mono, title=gfx.title_font)
    if flow.toast_timer > 0.0:
        draw_toast(surf, mono, flow.toast)


def _draw_overlays(surf: pygame.Surface, gfx: Gfx, world: World, pres: Presentation,
                   flow: Flow) -> None:
    """HUD, rotation/impact flashes and the debug overlay (both renderers)."""
    td, s = world.time_dilation, gfx.surfaces
    fx = pres.feel.screen_flash_scale()
    draw_flash_overlay(surf, s["flash"], flow.flash_timer * fx)
    draw_impact_flash(surf, s["impact"], flow.impact_flash_timer * fx)
    draw_hud(surf, gfx.mono_font or gfx.font, world.player, td.active_timer, td.cooldown_timer, WIDTH, HEIGHT,
             in_anomaly=world.anomaly_pending)
    if flow.toast_timer > 0.0:
        draw_toast(surf, gfx.mono_font or gfx.font, flow.toast)
    if flow.debug_draw:
        draw_debug_overlay(surf, gfx.font, world.player, pres.camera.offset, HEIGHT, FRAME_PER_UNIT,
                           pres.camera.view)


def _render_gpu_world(gfx: Gfx, world: World, pres: Presentation, flow: Flow) -> None:
    """Parallax layers → playfield + particles → lights → post stack → screen."""
    cam, lvl = pres.camera, world.level
    gfx.parallax.profiling = flow.debug_draw
    gfx.parallax.begin_frame()
    gfx.parallax.draw_image_layers(cam.backdrop_offset, lvl.level_data.layer_scrolls)
    gfx.batch.set_view(cam.view.cos_sin)
    gfx.particles.set_view(cam.view.cos_sin)
    with gfx.parallax.target("play"):
        gpu_draw_world(gfx.batch, gfx.atlas, lvl, world.active_enemies, pres.animator,
                       world.player, flow.player_state, cam.offset, pres.feel,
                       pres.interp, flow.render_alpha)
        gfx.particles.draw(pres.particles, cam.offset)
    gfx.batch.set_view((1.0, 0.0))
    with gfx.parallax.timed(LIGHT_TIMING_KEY):
        light_tex = gfx.lights.render(lvl.level_data.lights, flow.draw_pos, cam.offset, cam.view)
    gfx.parallax.composite(gfx.post.begin_scene(), light_tex, cam.zoom)
    gfx.post.set_distortion(pres.feel.distortion_params(cam.offset, VIEW, cam.zoom, cam.view))
    gfx.post.render(gfx.gpu_ctx.ctx.screen)
    stability = world.run_state.fold_stability
    if stability < FOLD_TINT_THRESHOLD:
        alpha = (1.0 - stability / FOLD_TINT_THRESHOLD) * FOLD_TINT_MAX_ALPHA / 255.0
        gfx.batch.begin()
        gfx.batch.draw_rect(0, 0, *VIEW, (0.6, 0.0, 0.0, alpha))
        gfx.batch.flush()
    hud = gfx.surfaces["hud"]
    hud.fill((0, 0, 0, 0))
    _draw_overlays(hud, gfx, world, pres, flow)
    if flow.debug_draw:
        draw_layer_timings(hud, gfx.font, gfx.parallax.layer_ms, gfx.post.enabled,
                           pres.feel.reduced_effects)
    gfx.batch.draw_fullscreen_surface(_drained(hud) if flow.state is GameState.PAUSED else hud)


def _render_software_turned_room(gfx: Gfx, world: World, pres: Presentation, flow: Flow) -> None:
    """Software path with the room turned: still background, rotated room (no rotation zoom)."""
    cam = pres.camera
    side = math.ceil(math.hypot(*VIEW))    # world units; big enough that no corner is empty mid-turn
    room = gfx.surfaces.setdefault("room", pygame.Surface((side, side)))
    room.set_colorkey((0, 0, 0))
    offset = (cam.offset[0] + (side - VIEW_WIDTH) / 2, cam.offset[1] + (side - VIEW_HEIGHT) / 2)
    draw_world(room, None, world.level, world.active_enemies, pres.animator, world.player,
               flow.player_state, offset, flow.debug_draw, flow.draw_pos)
    pres.particles.draw(room, offset)
    frame_side = round(side * FRAME_PER_UNIT)
    turned = pygame.transform.rotate(pygame.transform.smoothscale(room, (frame_side, frame_side)),
                                     -math.degrees(cam.view.angle))
    gfx.screen.fill((0, 0, 0))
    if gfx.background:
        gfx.screen.blit(gfx.surfaces["background_frame"], (0, 0))
    gfx.screen.blit(turned, turned.get_rect(center=(WIDTH // 2, HEIGHT // 2)))


def _render_software_world(gfx: Gfx, world: World, pres: Presentation, flow: Flow) -> None:
    """Software path: world drawn in world units, scaled into the frame (and by the rotation zoom)."""
    cam, screen = pres.camera, gfx.screen
    if cam.view.angle != 0.0:
        _render_software_turned_room(gfx, world, pres, flow)
        draw_fold_tint(screen, gfx.surfaces["tint"], world.run_state.fold_stability)
        _draw_overlays(screen, gfx, world, pres, flow)
        return
    world_surf = gfx.surfaces["world"]
    draw_world(world_surf, gfx.background, world.level, world.active_enemies, pres.animator, world.player,
               flow.player_state, cam.offset, flow.debug_draw, flow.draw_pos)
    pres.particles.draw(world_surf, cam.offset)
    zoom = cam.zoom if abs(cam.zoom - 1.0) > SOFTWARE_ZOOM_EPSILON else 1.0
    sw, sh = round(WIDTH * zoom), round(HEIGHT * zoom)
    screen.fill((0, 0, 0))
    screen.blit(pygame.transform.smoothscale(world_surf, (sw, sh)), ((WIDTH - sw) // 2, (HEIGHT - sh) // 2))
    draw_fold_tint(screen, gfx.surfaces["tint"], world.run_state.fold_stability)
    _draw_overlays(screen, gfx, world, pres, flow)


def _render(gfx: Gfx, world: World, pres: Presentation, flow: Flow, meta: object,
            registry: object) -> None:
    """Draw one frame with whichever renderer is active, then flip."""
    at_cap = sum(1 for o in world.run_state.owned_items
                 if _is_modifier(registry, o.get("id", ""))) >= MODIFIER_CAP
    playing = _screen_under(flow) is GameState.PLAYING
    if gfx.gpu_ready:
        if gfx.display is not None:
            gfx.display.apply_gpu_viewport(gfx.gpu_ctx.ctx)
        else:
            gfx.gpu_ctx.clear()
        paused = flow.state is GameState.PAUSED
        gfx.post.set_desaturate(1.0 if paused else 0.0)     # the held frame under the pause screen
        if playing:
            _render_gpu_world(gfx, world, pres, flow)
        else:
            menu = gfx.surfaces["menu"]
            menu.fill((0, 0, 0))
            _draw_menu_screen(menu, gfx, world, flow, meta, registry, at_cap)
            gfx.batch.draw_fullscreen_surface(_drained(menu) if paused else menu)
        if paused:
            gfx.batch.draw_fullscreen_surface(_draw_pause(gfx, world, flow, registry))
    else:
        if playing:
            _render_software_world(gfx, world, pres, flow)
        else:
            _draw_menu_screen(gfx.screen, gfx, world, flow, meta, registry, at_cap)
        if flow.state is GameState.PAUSED:
            gfx.screen.blit(_drained(gfx.screen), (0, 0))
            gfx.screen.blit(_draw_pause(gfx, world, flow, registry), (0, 0))
    _present(gfx)


def _drained(surf: pygame.Surface) -> pygame.Surface:
    """A greyscale copy: the frame held under the pause screen (mockup E)."""
    return pygame.transform.grayscale(surf)


def _draw_pause(gfx: Gfx, world: World, flow: Flow, registry: object) -> pygame.Surface:
    """The pause screen (menu beside the whole build) on a see-through frame surface, over the held frame."""
    surf = gfx.surfaces["pause"]
    surf.fill((0, 0, 0, 0))
    fonts = gfx.menu_fonts or load_menu_fonts(BASE_DIR)
    label, plates = build_plates(world.run_state, registry, _node_map_info(world))
    draw_menu_overlay(surf, fonts, MENU_ITEMS, flow.pause.selected, label, plates, MENU_DISABLED)
    return surf


def _present(gfx: Gfx) -> None:
    """Show the finished frame: software frames are scaled into the window first."""
    if gfx.display is None:
        pygame.display.flip()
        return
    if not gfx.gpu_ready:
        gfx.display.present_software(pygame.display.get_surface())
    gfx.display.flip()


# --- Startup / shutdown ----------------------------------------------------------

def _open_display(use_gpu: bool) -> tuple[pygame.Surface | None, pygame.Window | None]:
    """Create the resizable window sized to the desktop: (software surface, None) or (None, GPU window).

    The GPU path uses a pygame-ce high-DPI OpenGL window, so Retina screens get their real pixels.
    """
    size = starting_window_size(desktop_size((WIDTH, HEIGHT)), (WIDTH, HEIGHT))
    if use_gpu:
        return None, open_gl_window(WINDOW_TITLE, size)
    surface = pygame.display.set_mode(size, pygame.RESIZABLE)
    pygame.display.set_caption(WINDOW_TITLE)
    return surface, None


def _build_gfx(screen: pygame.Surface | None, window: pygame.Window | None, use_gpu: bool,
               animator: PlayerAnimator) -> Gfx:
    """Load fonts/art and build the GPU pipeline (when enabled).

    The software renderer draws into the display's 1920×1080 frame, not the window;
    Display scales it into the window at present time.
    """
    display = Display((WIDTH, HEIGHT))
    if screen is not None:
        display.on_resize(screen.get_size())
    background = load_background(BASE_DIR, VIEW_WIDTH, VIEW_HEIGHT)   # world units, behind the room
    surfaces = {name: pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                for name in ("flash", "impact", "tint", "hud", "pause")}
    # Opaque surfaces get a fixed 24-bit format: a plain Surface copies the window's format, which
    # on macOS carries a junk alpha channel (the GPU then blended menus over black: far too dark).
    surfaces["world"] = pygame.Surface(VIEW, 0, OPAQUE_DEPTH)   # software renderer draws the world here
    if background is not None:
        surfaces["background_frame"] = pygame.transform.smoothscale(background, (WIDTH, HEIGHT))
    surfaces["menu"] = pygame.Surface((WIDTH, HEIGHT), 0, OPAQUE_DEPTH)
    gfx = Gfx(screen=display.frame, font=load_font(BASE_DIR), background=background, surfaces=surfaces,
              small_font=load_font(BASE_DIR, SMALL_FONT_SIZE), menu_fonts=load_menu_fonts(BASE_DIR),
              mono_font=load_font(BASE_DIR, MONO_FONT_SIZE, FONT_MONO_PATH),
              title_font=load_font(BASE_DIR, SCREEN_TITLE_SIZE, FONT_BOLD_PATH),
              hero_font=load_font(BASE_DIR, HERO_TITLE_SIZE, FONT_BOLD_PATH),
              display=display)
    warm_node_map(WIDTH, HEIGHT)
    if not use_gpu:
        return gfx
    gfx.gpu_ctx = GPUContext()
    ctx = gfx.gpu_ctx.ctx
    display.attach_gl_window(window, ctx.screen.size[0] / window.size[0])   # drawable pixels per point
    if VSYNC_ENABLED:
        enable_vsync()
    frames = {f"player_{st.name.lower()}_{i}": surf
              for st, frame_list in animator._sprites.items() for i, surf in enumerate(frame_list)}
    if animator.puppet is not None:
        frames.update(animator.puppet.atlas_frames())
    gfx.atlas = RuntimeAtlas(ctx, frames)
    # World passes work in world units (VIEW); their output fills the frame's viewport.
    gfx.batch = SpriteBatch(ctx, gfx.atlas, VIEW)
    gfx.parallax = ParallaxStack(ctx, VIEW, build_layer_images(BASE_DIR, background, VIEW))
    gfx.lights = LightBuffer(ctx, VIEW)
    gfx.post = PostStack(ctx, VIEW, load_lut(BASE_DIR, LUT_SIZE), timed=gfx.parallax.timed)
    gfx.particles = ParticleRenderer(ctx, VIEW, VFX_POOL_SIZE)
    return gfx


def _release_gfx(gfx: Gfx) -> None:
    """Free GPU resources in reverse creation order."""
    for res in (gfx.particles, gfx.post, gfx.lights, gfx.parallax, gfx.batch, gfx.atlas, gfx.gpu_ctx):
        if res is not None:
            res.release()


def _init_services() -> tuple[LoggingManager, SaveManager, object, object]:
    """Logger, save manager + loaded meta progress, and the item registry."""
    logger = LoggingManager(log_dir=os.path.join(WRITABLE_DIR, "logs"))
    logger.log_event("Game started")
    save_manager = SaveManager(os.path.join(WRITABLE_DIR, "save.json"))
    return logger, save_manager, save_manager.load(), load_item_registry(BASE_DIR, logger)


def _tick_hole_encounter(world: World, flow: Flow, frame_dt: float) -> None:
    """Count down the hole reveal screen, then advance to the node map (or death)."""
    flow.hole_timer = max(0.0, flow.hole_timer - frame_dt)
    if flow.hole_timer <= 0:
        world.run_state.advance_node()
        flow.state = GameState.DEAD if world.run_state.fold_stability <= 0.0 else GameState.NODE_MAP


def main() -> None:
    """Start the game and run the loop: events → fixed-step simulation → present → render."""
    pygame.init()
    use_gpu = use_gpu_renderer()
    screen, window = _open_display(use_gpu)
    clock = pygame.time.Clock()
    logger, save_manager, meta, registry = _init_services()
    world = World(registry, EventBus())
    world.load_level(LEVELS[0], announce=False)
    animator = PlayerAnimator()
    gfx = _build_gfx(screen, window, use_gpu, animator)
    camera = Camera(*VIEW)
    pres = Presentation(camera=camera, feel=Feel(camera), particles=ParticlePool(),
                        animator=animator, interp=RenderInterpolator(), logger=logger)
    flow, inputs = Flow(dev_keys=dev_keys_enabled(getattr(sys, "frozen", False), os.environ)), InputBuffer()
    logger.log_event(f"Developer keys {'on' if flow.dev_keys else 'off'}")
    _reset_presentation(world, pres, flow)
    history: deque = deque(maxlen=50)
    try:
        running = True
        while running:
            frame_dt = min(clock.tick(MAX_RENDER_FPS) / 1000.0, 0.05)  # render rate; physics 60 Hz
            flow.accumulator += pres.feel.physics_time(frame_dt)        # 0 during hitstop
            _tick_ui_timers(flow, frame_dt)
            running = _handle_events(world, pres, flow, inputs, meta, save_manager, gfx.post, registry,
                                     gfx.display)
            if flow.state is GameState.HOLE_ENCOUNTER:
                _tick_hole_encounter(world, flow, frame_dt)
            if flow.state is GameState.PLAYING:
                _simulate(world, pres, flow, inputs, history, registry)
                _present_frame(world, pres, flow, frame_dt)
            _render(gfx, world, pres, flow, meta, registry)
    except Exception as e:
        logger.log_crash(e, world.player.to_dict(), list(history))
        print(f"The Fold encountered an error. Crash log written to {logger.crash_log_path}")
        raise
    finally:
        logger.log_event("Game shutting down")
        _release_gfx(gfx)
        pygame.quit()


if __name__ == "__main__":
    main()
