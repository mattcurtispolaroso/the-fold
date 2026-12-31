"""The star chart for one run: depths of nodes the player routes through (G1).

A run is RUN_MAP_DEPTH depths of RUN_MAP_LANES nodes, then the singularity. A
node always links to the same lane one depth up, and sometimes to a neighbour,
so every node is reachable and the player plans a route. Everything — node
types, links, combat levels, hole outcomes — comes from the run seed.

Like RunState.new_run, generation lives with the data: it needs only the seed
and constants, and keeping it here lets RunState build its own chart.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum

import constants as C


class NodeType(str, Enum):
    """What a node on the chart is. A str enum, so it compares equal to its value."""

    COMBAT = "combat"
    HOLE = "hole"
    REST = "rest"
    SINGULARITY = "singularity"


@dataclass
class MapNode:
    """One node: its place on the chart, what it is, and the lanes it leads to."""

    depth: int
    lane: int
    kind: NodeType
    links: list[int] = field(default_factory=list)   # lanes reachable at depth + 1
    level_idx: int = -1                              # combat nodes: index into LEVELS
    is_white: bool = False                           # hole nodes: the hidden outcome


@dataclass
class RunMap:
    """All depths of the chart; layers[depth][lane]."""

    layers: list[list[MapNode]] = field(default_factory=list)

    @property
    def depth_count(self) -> int:
        """Playable depths (the singularity comes after the last one)."""
        return len(self.layers)

    def node(self, depth: int, lane: int) -> MapNode:
        """The node at a depth and lane."""
        return self.layers[depth][lane]

    def choices(self, depth: int, prev_lane: int | None) -> list[int]:
        """Lanes the player may pick at `depth`, coming from `prev_lane` one depth below."""
        if depth >= self.depth_count:
            return []
        if depth == 0 or prev_lane is None:
            return list(range(len(self.layers[depth])))
        return list(self.layers[depth - 1][prev_lane].links)

    @classmethod
    def generate(cls, seed: int) -> RunMap:
        """Build the whole chart from a seed."""
        rng = random.Random(seed)
        tier_flips = [rng.random() < 0.5 for _ in range(C.RUN_MAP_DEPTH)]
        layers = []
        for depth in range(C.RUN_MAP_DEPTH):
            kinds = _layer_kinds(rng, depth)
            layers.append([_make_node(rng, depth, lane, kind, tier_flips)
                           for lane, kind in enumerate(kinds)])
        _link_layers(rng, layers)
        return cls(layers)


def combat_level_for_depth(depth: int, tier_flipped: bool) -> int:
    """Level index for a combat node: the tier follows depth; the two depths of a tier differ."""
    tier = depth // C.COMBAT_LEVELS_PER_TIER
    offset = depth % C.COMBAT_LEVELS_PER_TIER
    if tier_flipped:
        offset = C.COMBAT_LEVELS_PER_TIER - 1 - offset
    return tier * C.COMBAT_LEVELS_PER_TIER + offset


def _make_node(rng: random.Random, depth: int, lane: int, kind: NodeType,
               tier_flips: list[bool]) -> MapNode:
    """One node with its combat level or hidden hole outcome filled in."""
    node = MapNode(depth, lane, kind)
    if kind is NodeType.COMBAT:
        node.level_idx = combat_level_for_depth(depth, tier_flips[depth // C.COMBAT_LEVELS_PER_TIER])
    elif kind is NodeType.HOLE:
        node.is_white = rng.random() < C.RUN_MAP_WHITE_HOLE_CHANCE
    return node


def _layer_kinds(rng: random.Random, depth: int) -> list[NodeType]:
    """Node types for one depth: opening depths all combat, later ones always a real choice."""
    if depth < C.RUN_MAP_ALL_COMBAT_DEPTHS:
        return [NodeType.COMBAT] * C.RUN_MAP_LANES
    rest_allowed = C.RUN_MAP_REST_MIN_DEPTH <= depth <= C.RUN_MAP_REST_MAX_DEPTH
    kinds = []
    for _ in range(C.RUN_MAP_LANES):
        kind = _roll_kind(rng, rest_allowed)
        if kind is NodeType.REST:
            rest_allowed = False   # at most one rest per depth
        kinds.append(kind)
    if len(set(kinds)) == 1:      # all the same: no choice, so swap one
        lane = rng.randrange(C.RUN_MAP_LANES)
        kinds[lane] = NodeType.HOLE if kinds[lane] is NodeType.COMBAT else NodeType.COMBAT
    return kinds


def _roll_kind(rng: random.Random, rest_allowed: bool) -> NodeType:
    """Combat, hole or (if allowed) rest, by the chart chances."""
    roll = rng.random()
    if rest_allowed and roll < C.RUN_MAP_REST_CHANCE:
        return NodeType.REST
    hole_share = C.RUN_MAP_HOLE_CHANCE / (1.0 - C.RUN_MAP_REST_CHANCE)
    return NodeType.HOLE if rng.random() < hole_share else NodeType.COMBAT


def _link_layers(rng: random.Random, layers: list[list[MapNode]]) -> None:
    """Link each node straight up, plus sometimes a neighbour, without crossing links."""
    for depth in range(len(layers) - 1):
        took_right = False   # lane-1 linked up-right, so this lane may not link up-left
        for node in layers[depth]:
            node.links = [node.lane]
            sides = [lane for lane in (node.lane - 1, node.lane + 1)
                     if 0 <= lane < len(layers[depth + 1])]
            if took_right:
                sides = [lane for lane in sides if lane > node.lane]
            took_right = False
            if sides and rng.random() < C.RUN_MAP_SIDE_LINK_CHANCE:
                side = rng.choice(sides)
                node.links = sorted(node.links + [side])
                took_right = side > node.lane
