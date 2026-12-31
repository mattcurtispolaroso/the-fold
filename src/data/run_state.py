"""RunState — serialisable container for all per-run state.

Holds fold_stability, node progress, and the run seed. Distinct from Player
(which holds per-character state). fold_stability belongs here because it
depletes permanently across rooms — it is a run stat, not a character stat.
"""
from __future__ import annotations

import dataclasses
import random
from dataclasses import dataclass, field

from constants import FOLD_STABILITY_MAX, RUN_MAP_DEPTH
from src.data.run_map import MapNode, NodeType, RunMap


@dataclass
class RunState:
    """All mutable state that persists across rooms within a single run.

    current_node_idx is the depth reached on the star chart. `path` holds the
    lane chosen at each depth so far: before a choice len(path) == depth, and
    choose() makes it depth + 1.
    """

    fold_stability: float
    current_node_idx: int
    run_seed: int
    is_active: bool
    run_map: RunMap = field(default_factory=RunMap)
    path: list = field(default_factory=list)            # lane chosen at each depth
    deaths: int = 0
    last_death_cause: str = ""                          # human-readable cause of the final death
    owned_items: list = field(default_factory=list)     # list of {id, rank} dicts
    paradox_spent: float = 0.0                          # fold_stability spent on paradox artifacts
    extra_reward_options: int = 0                       # extra options from Penrose Diagram etc.

    @classmethod
    def new_run(cls, seed: int | None = None) -> RunState:
        """Create a fresh run with its star chart generated from the seed.

        Pass `seed` for a reproducible run (tests, replays); omit for a random one.
        """
        if seed is None:
            seed = random.randint(0, 2**32 - 1)
        return cls(fold_stability=FOLD_STABILITY_MAX, current_node_idx=0, run_seed=seed,
                   is_active=True, run_map=RunMap.generate(seed))

    # --- Route ---

    @property
    def at_singularity(self) -> bool:
        """True once every playable depth is behind the player."""
        return self.current_node_idx >= RUN_MAP_DEPTH

    @property
    def has_chosen(self) -> bool:
        """True when a node has been picked at the current depth."""
        return len(self.path) > self.current_node_idx

    def choices(self) -> list[int]:
        """Lanes the player may pick at the current depth."""
        prev = self.path[self.current_node_idx - 1] if self.current_node_idx > 0 else None
        return self.run_map.choices(self.current_node_idx, prev)

    def choose(self, lane: int) -> None:
        """Commit to a node at the current depth. Fails loudly on an unreachable lane."""
        if self.has_chosen or lane not in self.choices():
            raise ValueError(f"lane {lane} is not a choice at depth {self.current_node_idx}")
        self.path.append(lane)

    @property
    def current_node(self) -> MapNode:
        """The chosen node at the current depth."""
        if not self.has_chosen:
            raise ValueError(f"no node chosen at depth {self.current_node_idx}")
        return self.run_map.node(self.current_node_idx, self.path[self.current_node_idx])

    @property
    def current_node_type(self) -> NodeType:
        """What the current node is (the singularity after the last depth)."""
        return NodeType.SINGULARITY if self.at_singularity else self.current_node.kind

    @property
    def node_count(self) -> int:
        """Total nodes in a run: every playable depth plus the singularity."""
        return RUN_MAP_DEPTH + 1

    def advance_node(self) -> None:
        """Move to the next depth after completing the current node."""
        self.current_node_idx += 1

    @property
    def singularity_pressure(self) -> float:
        """0.0 at run start, 1.0 at the last playable node before singularity."""
        last_playable = self.node_count - 2
        if last_playable <= 0:
            return 0.0
        return min(1.0, self.current_node_idx / last_playable)

    def current_hole_is_white(self) -> bool:
        """Return True if the current (hole) node is a white hole."""
        return bool(self.current_node.is_white)

    def combat_level_for_current_node(self) -> int:
        """Return the level file index for the current combat node."""
        return int(self.current_node.level_idx)

    def holes_entered_before_current(self) -> int:
        """How many hole nodes this route visited before the current depth (anomaly room slot)."""
        return sum(1 for depth, lane in enumerate(self.path[:self.current_node_idx])
                   if self.run_map.node(depth, lane).kind is NodeType.HOLE)

    def to_dict(self) -> dict:
        """Serialise for crash logging and save files."""
        return dataclasses.asdict(self)
