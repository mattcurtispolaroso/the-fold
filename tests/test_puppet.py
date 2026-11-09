"""Cut-out puppet: rig kinematics, screen placement, clips, animator, importer helpers."""
from __future__ import annotations

import math
import os
import sys
import unittest

import numpy as np

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
if pygame.display.get_surface() is None:
    pygame.display.set_mode((1, 1))  # convert_alpha() in PlayerAnimator needs a display

import constants as C  # noqa: E402
from src.rendering.puppet import Rig, ScreenPlacement, apply, rotation_about  # noqa: E402
from src.rendering.puppet_anim import Clip, PuppetAnimator, load_clips  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, C.PLAYER_1_SPRITE_PATH)
ANIM_PATH = os.path.join(ROOT, C.PUPPET_ANIM_PATH)
CENTER = (400.0, 300.0)


def _rig() -> Rig:
    """The shipped player rig."""
    rig = Rig.load(os.path.join(SPRITE_DIR, C.RIG_DIR))
    assert rig is not None, "player rig missing: run tools/rig_import.py"
    return rig


def _quads(rig: Rig, pose: dict, **placement) -> dict:
    """Layout keyed by (part, far) for easy lookup."""
    return {(q.part, q.far): q for q in rig.layout(pose, ScreenPlacement(CENTER, **placement))}


class TestKinematics(unittest.TestCase):
    """Forward kinematics in base-image space."""

    def test_rotation_keeps_pivot_fixed(self) -> None:
        """Rotating about a point leaves that point where it is."""
        m = rotation_about(437.0, 300.0, 73.0)
        x, y = apply(m, 437.0, 300.0)
        self.assertAlmostEqual(x, 437.0)
        self.assertAlmostEqual(y, 300.0)

    def test_positive_angle_swings_hanging_limb_forward(self) -> None:
        """+angle moves a point below the pivot toward +x (the facing direction)."""
        x, _ = apply(rotation_about(0.0, 0.0, 30.0), 0.0, 100.0)
        self.assertGreater(x, 0.0)

    def test_rest_pose_reproduces_the_base_image(self) -> None:
        """With no rotations, every part sits exactly where it was cut, scaled to game size."""
        rig = _rig()
        q = _quads(rig, {})[("torso", False)]
        ox, oy = rig.parts["torso"].offset
        rcx, rcy = rig.rest_center
        s = rig.display_scale
        self.assertAlmostEqual(q.corners[0][0], CENTER[0] + (ox - rcx) * s, places=4)
        self.assertAlmostEqual(q.corners[0][1], CENTER[1] + (oy - rcy) * s, places=4)

    def test_figure_is_player_sprite_height(self) -> None:
        """The rest figure spans PLAYER_SPRITE_HEIGHT game pixels."""
        rig = _rig()
        self.assertAlmostEqual(rig.figure_height * rig.display_scale, C.PLAYER_SPRITE_HEIGHT)

    def test_joint_moves_children_not_parents(self) -> None:
        """Bending the near elbow moves the forearm; the upper arm and torso stay put."""
        rig = _rig()
        rest, bent = _quads(rig, {}), _quads(rig, {"near_elbow": 60})
        self.assertEqual(rest[("upper_arm", False)].corners, bent[("upper_arm", False)].corners)
        self.assertEqual(rest[("torso", False)].corners, bent[("torso", False)].corners)
        self.assertNotEqual(rest[("forearm", False)].corners, bent[("forearm", False)].corners)

    def test_hip_moves_whole_leg_chain(self) -> None:
        """Swinging the hip carries the shin and foot with the thigh."""
        rig = _rig()
        rest, swung = _quads(rig, {}), _quads(rig, {"near_hip": 30})
        for part in ("thigh", "shin", "foot"):
            self.assertNotEqual(rest[(part, False)].center, swung[(part, False)].center, part)
        self.assertEqual(rest[("thigh", True)].center, swung[("thigh", True)].center)  # far leg unaffected

    def test_grounding_keeps_feet_on_the_floor(self) -> None:
        """In a deep crouch the ground offset puts the lowest foot back on the sole line."""
        rig = _rig()
        crouch = {"near_hip": 46, "near_knee": -88, "far_hip": 36, "far_knee": -78}
        crouch["bob"] = rig.ground_offset(crouch)
        self.assertAlmostEqual(rig.ground_offset(crouch), 0.0, places=6)


class TestScreenPlacement(unittest.TestCase):
    """Facing, gravity and squash applied after the kinematics."""

    def test_facing_left_mirrors_about_centre(self) -> None:
        """Every corner is mirrored across the figure centre."""
        rig = _rig()
        right, left = _quads(rig, {"near_hip": 20}), _quads(rig, {"near_hip": 20}, facing_right=False)
        for key, q in right.items():
            for (xr, yr), (xl, yl) in zip(q.corners, left[key].corners):
                self.assertAlmostEqual(xr - CENTER[0], CENTER[0] - xl, places=4)
                self.assertAlmostEqual(yr, yl, places=4)

    def test_gravity_right_points_feet_right(self) -> None:
        """With gravity to the right, the feet end up right of centre."""
        rig = _rig()
        foot = _quads(rig, {}, gravity_dir=(1, 0))[("foot", False)]
        self.assertGreater(foot.center[0], CENTER[0] + C.PLAYER_SPRITE_HEIGHT * 0.3)

    def test_squash_keeps_feet_planted(self) -> None:
        """Squashing along gravity lowers the head but not the soles."""
        rig = _rig()
        rest = _quads(rig, {})
        squashed = _quads(rig, {}, squash=(0.7, 1.2))
        sole = max(y for x, y in rest[("foot", False)].corners)
        self.assertAlmostEqual(max(y for x, y in squashed[("foot", False)].corners), sole, delta=0.5)
        self.assertGreater(min(y for x, y in squashed[("torso", False)].corners),
                           min(y for x, y in rest[("torso", False)].corners))

    def test_far_limbs_drawn_first(self) -> None:
        """Draw order: far limbs, then torso, then near limbs."""
        order = [(q.part, q.far) for q in _rig().layout({}, ScreenPlacement(CENTER))]
        self.assertLess(order.index(("thigh", True)), order.index(("torso", False)))
        self.assertGreater(order.index(("forearm", False)), order.index(("torso", False)))


class TestClips(unittest.TestCase):
    """Keyframe sampling and the shipped clip data."""

    def test_sample_hits_keys_and_eases_between(self) -> None:
        """At key times the pose is exact; halfway it's the eased midpoint."""
        clip = Clip([(0.0, {"a": 0.0}), (1.0, {"a": 10.0})], duration=2.0)
        self.assertEqual(clip.sample(1.0)["a"], 10.0)
        self.assertAlmostEqual(clip.sample(0.5)["a"], 5.0)
        self.assertAlmostEqual(clip.sample(2.0)["a"], 0.0)   # wraps to the start

    def test_shipped_clips_load(self) -> None:
        """Every animation state has a clip; airborne ones are not grounded."""
        clips = load_clips(ANIM_PATH)
        for name in ("idle", "walk", "jump_rising", "jump_peak", "jump_falling", "land"):
            self.assertIn(name, clips)
        self.assertFalse(clips["jump_peak"].grounded)
        self.assertTrue(clips["walk"].grounded)

    def test_walk_alternates_legs(self) -> None:
        """Half a cycle later the near and far hips swap sides."""
        walk = load_clips(ANIM_PATH)["walk"]
        a, b = walk.sample(0.0), walk.sample(walk.duration / 2)
        self.assertGreater(a["near_hip"], a["far_hip"])
        self.assertLess(b["near_hip"], b["far_hip"])


class TestPuppetAnimator(unittest.TestCase):
    """State → clip, walk speed, cross-fades."""

    def setUp(self) -> None:
        """The shipped puppet."""
        self.anim = PuppetAnimator.load(SPRITE_DIR, ANIM_PATH)
        self.assertIsNotNone(self.anim)

    def test_walk_speed_scales_cycle(self) -> None:
        """At full speed the walk advances faster than at a crawl."""
        self.anim.update(0.0, "walk", C.MAX_MOVE_SPEED)
        self.anim.time = 0.0
        self.anim.update(0.1, "walk", C.MAX_MOVE_SPEED)
        fast = self.anim.time
        self.anim.time = 0.0
        self.anim.update(0.1, "walk", 0.1)
        self.assertGreater(fast, self.anim.time)

    def test_state_change_cross_fades(self) -> None:
        """Right after switching clips the pose is still close to the previous one."""
        for _ in range(30):
            self.anim.update(1 / 60, "idle")
        before = dict(self.anim.pose)
        self.anim.update(1 / 600, "land")
        self.assertAlmostEqual(self.anim.pose.get("near_knee", 0.0), before.get("near_knee", 0.0), delta=5.0)
        for _ in range(30):
            self.anim.update(1 / 60, "land")
        self.assertLess(self.anim.pose["near_knee"], -60.0)

    def test_unknown_state_falls_back_to_idle(self) -> None:
        """A state with no clip plays idle."""
        self.anim.update(1 / 60, "gravity_rotation")
        self.assertEqual(self.anim.clip_name, "idle")

    def test_missing_rig_means_no_puppet(self) -> None:
        """Without rig.json the animator keeps using sprites."""
        self.assertIsNone(PuppetAnimator.load("/nonexistent", ANIM_PATH))

    def test_software_draw_paints_pixels(self) -> None:
        """The software path draws the figure onto a surface."""
        surf = pygame.Surface((200, 200), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        self.anim.draw(surf, ScreenPlacement((100, 100)))
        self.assertGreater(pygame.mask.from_surface(surf).count(), 500)

    def test_player_animator_uses_puppet(self) -> None:
        """PlayerAnimator picks up the rig automatically."""
        from src.rendering.animation import PlayerAnimator
        self.assertIsNotNone(PlayerAnimator().puppet)


class TestRigImportHelpers(unittest.TestCase):
    """tools/rig_import.py keying and fill."""

    @classmethod
    def setUpClass(cls) -> None:
        """Import the tool module."""
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import rig_import
        cls.ri = rig_import

    def test_key_magenta(self) -> None:
        """Magenta → transparent; the character's blue-grey → opaque."""
        rgb = np.array([[[240, 40, 240], [70, 90, 110]]], dtype=np.uint8)
        _, alpha = self.ri.key_magenta(rgb)
        self.assertEqual(alpha[0, 0], 0.0)
        self.assertEqual(alpha[0, 1], 1.0)

    def test_diffusion_fill_spreads_known_colour(self) -> None:
        """Unknown pixels take on the colour of the known pixels around them."""
        rgb = np.zeros((6, 6, 3), np.float32)
        rgb[:3] = 100.0
        known = np.zeros((6, 6), bool)
        known[:3] = True
        filled = self.ri.diffusion_fill(rgb, known, ~known)
        self.assertTrue(np.allclose(filled[5, 5], 100.0, atol=1.0))


class TestDrawQuadGPU(unittest.TestCase):
    """SpriteBatch.draw_quad (skipped without a GPU)."""

    def test_rotated_quad_draws(self) -> None:
        """A 45° quad of the white frame covers its centre and leaves the corners clear."""
        try:
            import moderngl
            ctx = moderngl.create_standalone_context()
        except Exception:
            self.skipTest("No GPU available")
        from src.rendering.gpu.atlas import RuntimeAtlas
        from src.rendering.gpu.sprite_batch import SpriteBatch
        atlas = RuntimeAtlas(ctx, {})
        batch = SpriteBatch(ctx, atlas, (40, 40))
        fbo = ctx.simple_framebuffer((40, 40), components=4)
        fbo.use()
        fbo.clear(0, 0, 0, 0)
        r = 10 * math.sqrt(2)
        batch.begin()
        batch.draw_quad("__white__", [(20, 20 - r), (20 + r, 20), (20, 20 + r), (20 - r, 20)])
        batch.flush()
        px = np.frombuffer(fbo.read(components=4), dtype=np.uint8).reshape(40, 40, 4)
        self.assertEqual(int(px[20, 20, 3]), 255)
        self.assertEqual(int(px[2, 2, 3]), 0)
        for res in (fbo, batch, atlas, ctx):
            res.release()


class TestWalkDirectionEveryGravity(unittest.TestCase):
    """The walk must never run backwards: legs swing toward the direction of motion,
    in all 4 gravity orientations and both directions (Matt, 2026-11-08)."""

    def test_facing_axis_matches_renderer_rotation(self) -> None:
        """physics FACING_AXIS == where the renderer's gravity rotation sends local +x."""
        from src.physics.gravity import FACING_AXIS
        from src.rendering.puppet import GRAVITY_ANGLE
        for g, (ax, ay) in FACING_AXIS.items():
            a = math.radians(GRAVITY_ANGLE[g])
            self.assertAlmostEqual(math.cos(a), ax, places=6, msg=str(g))   # local (1,0) → (cos, -sin)
            self.assertAlmostEqual(-math.sin(a), ay, places=6, msg=str(g))

    def test_legs_swing_toward_motion(self) -> None:
        """Hold each direction in each gravity; the forward swing points along the velocity."""
        from src.systems.events import EventBus
        from src.systems.input_frame import InputFrame
        from src.systems.items import load_item_registry
        from src.systems.world import World

        class _Log:
            def __getattr__(self, _n):
                return lambda *a, **k: None

        rig = _rig()
        w = World(load_item_registry(ROOT, _Log()), EventBus())
        w.load_level(os.path.join(ROOT, "levels", "level_01.json"))
        p = w.player
        for g in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            p.set_gravity(g)
            for move in (1, -1):
                p.vx = p.vy = 0.0
                for _ in range(10):
                    w.step(InputFrame(move_x=move, move_y=move))
                vel = (p.vx, 0.0) if g[1] != 0 else (0.0, p.vy)   # lateral component only
                place = ScreenPlacement((0.0, 0.0), facing_right=p.facing_right, gravity_dir=g)
                rest = {q.part: q.center for q in rig.layout({}, place) if not q.far}
                fwd = {q.part: q.center for q in rig.layout({"near_hip": 30}, place) if not q.far}
                swing = (fwd["foot"][0] - rest["foot"][0], fwd["foot"][1] - rest["foot"][1])
                self.assertGreater(swing[0] * vel[0] + swing[1] * vel[1], 0.0,
                                   f"moonwalk: gravity {g}, input {move}, facing_right={p.facing_right}")
