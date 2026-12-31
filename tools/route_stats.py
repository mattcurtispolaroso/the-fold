"""Route statistics for the G1 star chart: what routes a run offers, measured over many seeds.

Usage: python tools/route_stats.py [seed_count]

Prints, across every route through every seeded chart: how many combat rooms
(rewards), anomaly holes and rest points a route can contain, how often a run
offers a hole-free or a combat-only route, and the expected fold stability
change from holes. It measures the chart only; it doesn't simulate play.
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import constants as C  # noqa: E402
from src.data.run_map import NodeType, RunMap  # noqa: E402

DEFAULT_SEEDS = 500


def routes(run_map: RunMap) -> list[list[tuple[int, int]]]:
    """Every start-to-singularity route as a list of (depth, lane)."""
    found: list[list[tuple[int, int]]] = []

    def walk(depth: int, prev: int | None, path: list[tuple[int, int]]) -> None:
        if depth == run_map.depth_count:
            found.append(path)
            return
        for lane in run_map.choices(depth, prev):
            walk(depth + 1, lane, path + [(depth, lane)])

    walk(0, None, [])
    return found


def route_counts(run_map: RunMap, route: list[tuple[int, int]]) -> dict[str, int]:
    """Node kinds along one route."""
    kinds = [run_map.node(d, l).kind for d, l in route]
    return {k.value: kinds.count(k) for k in (NodeType.COMBAT, NodeType.HOLE, NodeType.REST)}


def summarize(seed_count: int) -> dict[str, object]:
    """Collect the headline numbers over `seed_count` seeds."""
    per_route, hole_free, combat_only, route_totals = [], 0, 0, []
    for seed in range(seed_count):
        m = RunMap.generate(seed)
        counts = [route_counts(m, r) for r in routes(m)]
        route_totals.append(len(counts))
        per_route.extend(counts)
        hole_free += any(c["hole"] == 0 for c in counts)
        combat_only += any(c["combat"] == C.RUN_MAP_DEPTH for c in counts)
    hole_ev = (C.RUN_MAP_WHITE_HOLE_CHANCE * C.WHITE_HOLE_STABILITY_RESTORE
               - (1 - C.RUN_MAP_WHITE_HOLE_CHANCE) * C.BLACK_HOLE_STABILITY_COST)
    return {"seeds": seed_count, "routes_per_run": route_totals, "per_route": per_route,
            "hole_free_runs": hole_free, "combat_only_runs": combat_only, "hole_ev": hole_ev}


def _range(values: list[int]) -> str:
    """min / mean / max as text."""
    return f"{min(values)} / {statistics.mean(values):.1f} / {max(values)}"


def main() -> None:
    """Print the summary."""
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SEEDS
    s = summarize(seeds)
    rows = s["per_route"]
    print(f"Seeds: {s['seeds']}   routes per run (min/mean/max): {_range(s['routes_per_run'])}")
    for kind in ("combat", "hole", "rest"):
        print(f"{kind:7} per route (min/mean/max): {_range([r[kind] for r in rows])}")
    print(f"Runs offering a route with no holes:  {s['hole_free_runs'] / seeds:.0%}")
    print(f"Runs offering an all-combat route:    {s['combat_only_runs'] / seeds:.0%}")
    print(f"Expected stability per hole entered:  {s['hole_ev']:+.1f}")


if __name__ == "__main__":
    main()
