"""The G1 star chart: seeded, fully reachable, and a real choice at every depth."""
from __future__ import annotations

import unittest

import constants as C
from src.data.run_map import NodeType, RunMap, combat_level_for_depth

SEEDS = range(300)
LEVEL_COUNT = 8


def _reachable(run_map: RunMap) -> set[tuple[int, int]]:
    """Every (depth, lane) the player can reach from the start."""
    frontier = {(0, lane) for lane in run_map.choices(0, None)}
    seen = set(frontier)
    while frontier:
        depth, lane = frontier.pop()
        for nxt in run_map.choices(depth + 1, lane):
            if (depth + 1, nxt) not in seen:
                seen.add((depth + 1, nxt))
                frontier.add((depth + 1, nxt))
    return seen


class TestShape(unittest.TestCase):
    """Size, determinism and reachability."""

    def test_size(self) -> None:
        m = RunMap.generate(1)
        self.assertEqual(m.depth_count, C.RUN_MAP_DEPTH)
        self.assertTrue(all(len(layer) == C.RUN_MAP_LANES for layer in m.layers))

    def test_same_seed_same_map(self) -> None:
        self.assertEqual(RunMap.generate(42), RunMap.generate(42))

    def test_seeds_differ(self) -> None:
        kinds = {tuple(n.kind for layer in RunMap.generate(s).layers for n in layer) for s in SEEDS}
        self.assertGreater(len(kinds), 100)

    def test_every_node_reachable(self) -> None:
        for seed in SEEDS:
            m = RunMap.generate(seed)
            self.assertEqual(len(_reachable(m)), C.RUN_MAP_DEPTH * C.RUN_MAP_LANES, seed)

    def test_links_point_to_neighbouring_lanes(self) -> None:
        for seed in SEEDS:
            for layer in RunMap.generate(seed).layers[:-1]:
                for n in layer:
                    self.assertIn(n.lane, n.links)
                    self.assertTrue(all(abs(l - n.lane) <= 1 for l in n.links))

    def test_links_never_cross(self) -> None:
        for seed in SEEDS:
            for layer in RunMap.generate(seed).layers[:-1]:
                for a, b in zip(layer, layer[1:]):
                    self.assertFalse(b.lane - 1 in b.links and a.lane + 1 in a.links, seed)

    def test_last_depth_has_no_links(self) -> None:
        m = RunMap.generate(3)
        self.assertTrue(all(n.links == [] for n in m.layers[-1]))
        self.assertEqual(m.choices(C.RUN_MAP_DEPTH, 0), [])


class TestNodeMix(unittest.TestCase):
    """Which node types appear where."""

    def test_opening_depths_all_combat(self) -> None:
        for seed in SEEDS:
            for layer in RunMap.generate(seed).layers[:C.RUN_MAP_ALL_COMBAT_DEPTHS]:
                self.assertTrue(all(n.kind is NodeType.COMBAT for n in layer))

    def test_later_depths_offer_a_choice(self) -> None:
        for seed in SEEDS:
            for layer in RunMap.generate(seed).layers[C.RUN_MAP_ALL_COMBAT_DEPTHS:]:
                self.assertGreater(len({n.kind for n in layer}), 1, seed)

    def test_rests_only_in_window_and_one_per_depth(self) -> None:
        for seed in SEEDS:
            for depth, layer in enumerate(RunMap.generate(seed).layers):
                rests = sum(n.kind is NodeType.REST for n in layer)
                self.assertLessEqual(rests, 1)
                if not C.RUN_MAP_REST_MIN_DEPTH <= depth <= C.RUN_MAP_REST_MAX_DEPTH:
                    self.assertEqual(rests, 0)

    def test_all_three_types_appear(self) -> None:
        kinds = {n.kind for s in SEEDS for layer in RunMap.generate(s).layers for n in layer}
        self.assertEqual(kinds, {NodeType.COMBAT, NodeType.HOLE, NodeType.REST})

    def test_holes_are_roughly_even(self) -> None:
        holes = [n.is_white for s in SEEDS for layer in RunMap.generate(s).layers
                 for n in layer if n.kind is NodeType.HOLE]
        self.assertAlmostEqual(sum(holes) / len(holes), C.RUN_MAP_WHITE_HOLE_CHANCE, delta=0.05)

    def test_node_type_is_a_str_enum(self) -> None:
        self.assertEqual(NodeType.COMBAT, "combat")


class TestCombatLevels(unittest.TestCase):
    """Combat difficulty follows depth; the two depths of a tier use different levels."""

    def test_tiers_follow_depth(self) -> None:
        for depth in range(C.RUN_MAP_DEPTH):
            for flipped in (False, True):
                lo = (depth // C.COMBAT_LEVELS_PER_TIER) * C.COMBAT_LEVELS_PER_TIER
                self.assertIn(combat_level_for_depth(depth, flipped), range(lo, lo + C.COMBAT_LEVELS_PER_TIER))

    def test_tier_depths_differ(self) -> None:
        for flipped in (False, True):
            self.assertNotEqual(combat_level_for_depth(0, flipped), combat_level_for_depth(1, flipped))

    def test_combat_nodes_carry_valid_levels(self) -> None:
        for seed in SEEDS:
            for layer in RunMap.generate(seed).layers:
                for n in layer:
                    if n.kind is NodeType.COMBAT:
                        self.assertIn(n.level_idx, range(LEVEL_COUNT))

    def test_a_route_never_repeats_a_level_back_to_back(self) -> None:
        for seed in SEEDS:
            m = RunMap.generate(seed)
            for depth in range(C.RUN_MAP_DEPTH - 1):
                for a in m.layers[depth]:
                    for lane in a.links:
                        b = m.node(depth + 1, lane)
                        if a.kind is NodeType.COMBAT and b.kind is NodeType.COMBAT:
                            self.assertNotEqual(a.level_idx, b.level_idx)



class TestRouteStatsTool(unittest.TestCase):
    """tools/route_stats.py enumerates valid routes."""

    def test_routes_are_complete_and_follow_links(self) -> None:
        from tools.route_stats import routes
        m = RunMap.generate(4)
        found = routes(m)
        self.assertGreaterEqual(len(found), C.RUN_MAP_LANES)
        for route in found:
            self.assertEqual(len(route), C.RUN_MAP_DEPTH)
            for (d, a), (_, b) in zip(route, route[1:]):
                self.assertIn(b, m.node(d, a).links)

    def test_summary_runs(self) -> None:
        from tools.route_stats import summarize
        s = summarize(5)
        self.assertEqual(s["seeds"], 5)


if __name__ == "__main__":
    unittest.main()
