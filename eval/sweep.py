"""Trial combinatorics for the eval sweep.

A Trial is one (world, corruption, severity, seed) combination.
generate_trials() expands the requested worlds/corruptions/severities/seeds,
skipping redundant combinations: 'clean' has no severity levels, and worlds
without grid_size/cell_size customData ignore MAZE_NAV_SPAWN_SEED (every
seed there would be an identical duplicate trial).
"""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Trial:
    world_path: Path
    world_stem: str
    world_set: str  # 'train' | 'test' | 'other'
    corruption: str
    severity: int | None  # None only for 'clean'
    seed: str

    @property
    def trial_id(self) -> str:
        """e.g. train_maze_10-low_illumination-sev3-seed0."""
        sev = "na" if self.severity is None else f"sev{self.severity}"
        return f"{self.world_stem}-{self.corruption}-{sev}-seed{self.seed}"


def classify_world_set(world_path: Path, repo_root: Path) -> str:
    try:
        rel = world_path.resolve().relative_to(repo_root.resolve())
    except ValueError:
        return "other"
    top = rel.parts[0] if rel.parts else ""
    if top == "training_worlds":
        return "train"
    if top == "testing_worlds":
        return "test"
    return "other"


def world_supports_spawn_randomization(world_path: Path) -> bool:
    """Mirrors spawn.randomize_spawn()'s own check."""
    text = world_path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r'customData\s+"([^"]*)"', text)
    if not match:
        return False
    meta = match.group(1)
    return "grid_size=" in meta and "cell_size=" in meta


def generate_trials(worlds, corruptions, severities, seeds, repo_root: Path) -> list[Trial]:
    seen: dict[str, Trial] = {}
    for world in worlds:
        world = Path(world)
        world_stem = world.stem
        world_set = classify_world_set(world, repo_root)
        randomizable = world_supports_spawn_randomization(world)
        seed_list = list(seeds) if randomizable else [seeds[0]]

        for corruption in corruptions:
            severity_list = [None] if corruption == "clean" else list(severities)
            for severity in severity_list:
                for seed in seed_list:
                    trial = Trial(
                        world_path=world,
                        world_stem=world_stem,
                        world_set=world_set,
                        corruption=corruption,
                        severity=severity,
                        seed=str(seed),
                    )
                    seen[trial.trial_id] = trial

    return list(seen.values())
