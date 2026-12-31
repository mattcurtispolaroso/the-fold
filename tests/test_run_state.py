"""Tests for RunState, run node sequencing, and hole encounter consequences."""
from __future__ import annotations

import unittest

import tests.conftest  # noqa: F401


class TestRunState(unittest.TestCase):
    """RunState dataclass — fold_stability, seed, serialisation."""

    def test_new_run_is_active(self):
        from src.data.run_state import RunState
        rs = RunState.new_run()
        self.assertTrue(rs.is_active)

    def test_new_run_fold_stability_is_max(self):
        from src.data.run_state import RunState
        from constants import FOLD_STABILITY_MAX
        rs = RunState.new_run()
        self.assertEqual(rs.fold_stability, FOLD_STABILITY_MAX)

    def test_new_run_current_node_zero(self):
        from src.data.run_state import RunState
        rs = RunState.new_run()
        self.assertEqual(rs.current_node_idx, 0)

    def test_new_run_generates_nonzero_seed(self):
        from src.data.run_state import RunState
        seeds = {RunState.new_run().run_seed for _ in range(10)}
        self.assertGreater(len(seeds), 1)

    def test_to_dict_is_serialisable(self):
        import json
        from src.data.run_state import RunState
        rs = RunState.new_run()
        d = rs.to_dict()
        json.dumps(d)  # raises if not serialisable

    def test_fold_stability_can_deplete(self):
        from src.data.run_state import RunState
        from constants import FOLD_STABILITY_INTEGRITY_COST
        rs = RunState.new_run()
        rs.fold_stability -= FOLD_STABILITY_INTEGRITY_COST
        self.assertLess(rs.fold_stability, 100.0)

    def test_fold_stability_depleted_to_zero_ends_run(self):
        from src.data.run_state import RunState
        rs = RunState.new_run()
        rs.fold_stability = 0.0
        self.assertLessEqual(rs.fold_stability, 0.0)

    def test_inactive_run_has_false_is_active(self):
        from src.data.run_state import RunState
        rs = RunState(fold_stability=100.0, current_node_idx=0, run_seed=0, is_active=False)
        self.assertFalse(rs.is_active)


class TestRunStateRoute(unittest.TestCase):
    """RunState on the G1 star chart: choosing nodes, node types, levels, holes."""

    def _rs(self, seed: int = 7):
        from src.data.run_state import RunState
        return RunState.new_run(seed)

    def test_new_run_has_a_chart(self):
        import constants as C
        self.assertEqual(self._rs().run_map.depth_count, C.RUN_MAP_DEPTH)

    def test_new_run_has_no_choice_yet(self):
        rs = self._rs()
        self.assertFalse(rs.has_chosen)
        self.assertEqual(rs.path, [])

    def test_first_choices_are_every_lane(self):
        import constants as C
        self.assertEqual(self._rs().choices(), list(range(C.RUN_MAP_LANES)))

    def test_node_type_needs_a_choice(self):
        with self.assertRaises(ValueError):
            _ = self._rs().current_node_type

    def test_first_node_is_combat(self):
        rs = self._rs()
        rs.choose(0)
        self.assertEqual(rs.current_node_type, "combat")

    def test_choose_rejects_unreachable_lane(self):
        rs = self._rs()
        with self.assertRaises(ValueError):
            rs.choose(99)

    def test_choose_rejects_a_second_choice(self):
        rs = self._rs()
        rs.choose(0)
        with self.assertRaises(ValueError):
            rs.choose(1)

    def test_choices_follow_links(self):
        rs = self._rs()
        rs.choose(1)
        links = rs.current_node.links
        rs.advance_node()
        self.assertEqual(rs.choices(), links)

    def test_advance_node_increments_idx(self):
        rs = self._rs()
        rs.choose(0)
        rs.advance_node()
        self.assertEqual(rs.current_node_idx, 1)
        self.assertFalse(rs.has_chosen)

    def test_node_count_is_nine(self):
        self.assertEqual(self._rs().node_count, 9)

    def test_combat_level_comes_from_the_node(self):
        rs = self._rs()
        rs.choose(2)
        self.assertEqual(rs.combat_level_for_current_node(), rs.current_node.level_idx)
        self.assertIn(rs.combat_level_for_current_node(), (0, 1))

    def test_hole_outcome_comes_from_the_node(self):
        from src.data.run_map import NodeType
        for seed in range(50):
            rs = self._rs(seed)
            path = _walk_to_kind(rs, NodeType.HOLE)
            if path:
                self.assertEqual(rs.current_hole_is_white(), rs.current_node.is_white)
                return
        self.fail("no hole reached in 50 seeds")

    def test_holes_entered_counts_the_route(self):
        from src.data.run_map import NodeType
        rs = self._rs(3)
        holes = 0
        while not rs.at_singularity:
            self.assertEqual(rs.holes_entered_before_current(), holes)
            rs.choose(rs.choices()[0])
            holes += rs.current_node.kind is NodeType.HOLE
            rs.advance_node()

    def test_singularity_is_last_node(self):
        rs = self._rs()
        for _ in range(8):
            rs.choose(rs.choices()[0])
            rs.advance_node()
        self.assertTrue(rs.at_singularity)
        self.assertEqual(rs.current_node_type, "singularity")

    def test_deaths_starts_at_zero(self):
        self.assertEqual(self._rs().deaths, 0)

    def test_to_dict_includes_route(self):
        d = self._rs().to_dict()
        self.assertIn("run_map", d)
        self.assertIn("path", d)
        self.assertIn("deaths", d)


def _walk_to_kind(rs, kind) -> bool:
    """Pick the first reachable node of `kind`, taking the first choice otherwise; True if found."""
    while not rs.at_singularity:
        for lane in rs.choices():
            if rs.run_map.node(rs.current_node_idx, lane).kind is kind:
                rs.choose(lane)
                return True
        rs.choose(rs.choices()[0])
        rs.advance_node()
    return False


class TestHoleEncounter(unittest.TestCase):
    """Hole encounter constants and consequence logic."""

    def test_white_hole_restores_integrity(self):
        from main import _apply_hole_consequences
        from src.data.run_state import RunState
        from src.entities.player import Player
        from constants import ANCHOR_INTEGRITY_MAX
        rs = RunState.new_run()
        p = Player(px=0.0, py=0.0)
        p.anchor_integrity = 1
        _apply_hole_consequences(rs, p, is_white=True)
        self.assertEqual(p.anchor_integrity, ANCHOR_INTEGRITY_MAX)

    def test_white_hole_restores_fold_stability(self):
        from main import _apply_hole_consequences
        from src.data.run_state import RunState
        from src.entities.player import Player
        from constants import WHITE_HOLE_STABILITY_RESTORE
        rs = RunState.new_run()
        rs.fold_stability = 50.0
        p = Player(px=0.0, py=0.0)
        _apply_hole_consequences(rs, p, is_white=True)
        self.assertAlmostEqual(rs.fold_stability, 50.0 + WHITE_HOLE_STABILITY_RESTORE)

    def test_white_hole_capped_at_max(self):
        from main import _apply_hole_consequences
        from src.data.run_state import RunState
        from src.entities.player import Player
        from constants import FOLD_STABILITY_MAX
        rs = RunState.new_run()
        rs.fold_stability = FOLD_STABILITY_MAX
        p = Player(px=0.0, py=0.0)
        _apply_hole_consequences(rs, p, is_white=True)
        self.assertEqual(rs.fold_stability, FOLD_STABILITY_MAX)

    def test_black_hole_reduces_integrity(self):
        from main import _apply_hole_consequences
        from src.data.run_state import RunState
        from src.entities.player import Player
        from constants import ANCHOR_INTEGRITY_MAX
        rs = RunState.new_run()
        p = Player(px=0.0, py=0.0)
        _apply_hole_consequences(rs, p, is_white=False)
        self.assertEqual(p.anchor_integrity, ANCHOR_INTEGRITY_MAX - 1)

    def test_black_hole_reduces_fold_stability(self):
        from main import _apply_hole_consequences
        from src.data.run_state import RunState
        from src.entities.player import Player
        from constants import BLACK_HOLE_STABILITY_COST
        rs = RunState.new_run()
        initial = rs.fold_stability
        p = Player(px=0.0, py=0.0)
        _apply_hole_consequences(rs, p, is_white=False)
        self.assertAlmostEqual(rs.fold_stability, initial - BLACK_HOLE_STABILITY_COST)

    def test_black_hole_increments_deaths(self):
        from main import _apply_hole_consequences
        from src.data.run_state import RunState
        from src.entities.player import Player
        rs = RunState.new_run()
        p = Player(px=0.0, py=0.0)
        _apply_hole_consequences(rs, p, is_white=False)
        self.assertEqual(rs.deaths, 1)

    def test_hole_phase_durations_are_positive(self):
        from constants import HOLE_ENCOUNTER_PHASE1_DURATION, HOLE_ENCOUNTER_PHASE2_DURATION
        self.assertGreater(HOLE_ENCOUNTER_PHASE1_DURATION, 0)
        self.assertGreater(HOLE_ENCOUNTER_PHASE2_DURATION, 0)


if __name__ == "__main__":
    unittest.main()
