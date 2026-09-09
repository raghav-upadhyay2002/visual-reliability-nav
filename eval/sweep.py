"""Trial combinatorics for the eval sweep.

A Trial is one (world, corruption, severity, seed) combination.
generate_trials() expands the requested worlds/corruptions/severities/seeds,
skipping redundant combinations: 'clean' has no severity levels, and worlds
without grid_size/cell_size customData ignore MAZE_NAV_SPAWN_SEED (every
seed there would be an identical duplicate trial).
"""

import re
from pathlib import Path


class Trial:
    """One (world, corruption, severity, seed) combination to run."""

    def __init__(self, world_path, world_stem, world_set, corruption, severity, seed):
        self.world_path = world_path
        self.world_stem = world_stem
        self.world_set = world_set  # 'train' | 'test' | 'other'
        self.corruption = corruption
        self.severity = severity  # None only for 'clean'
        self.seed = seed

    def trial_id(self):
        """e.g. train_maze_10-low_illumination-sev3-seed0."""
        # 'clean' has no severity number, so show "na" for it instead
        if self.severity is None:
            severity_text = "na"
        else:
            severity_text = f"sev{self.severity}"
        return f"{self.world_stem}-{self.corruption}-{severity_text}-seed{self.seed}"


def classify_world_set(world_path, repo_root):
    # figure out which top-level folder this world file lives in
    try:
        relative_path = world_path.resolve().relative_to(repo_root.resolve())
    except ValueError:
        return "other"

    if len(relative_path.parts) == 0:
        top_folder = ""
    else:
        top_folder = relative_path.parts[0]

    if top_folder == "training_worlds":
        return "train"
    if top_folder == "testing_worlds":
        return "test"
    return "other"


def world_supports_spawn_randomization(world_path):
    """Mirrors spawn.randomize_spawn()'s own check."""
    text = world_path.read_text(encoding="utf-8", errors="replace")
    # look for a line like: customData "grid_size=10;cell_size=0.5"
    match = re.search(r'customData\s+"([^"]*)"', text)
    if not match:
        return False
    meta = match.group(1)
    if "grid_size=" in meta and "cell_size=" in meta:
        return True
    return False


def generate_trials(worlds, corruptions, severities, seeds, repo_root):
    # trial_ids seen so far, in the order we first saw them, so the final
    # list stays in a stable order even if the same trial_id shows up twice
    trial_ids_in_order = []
    trials_by_id = {}

    for world in worlds:
        world = Path(world)
        world_stem = world.stem
        world_set = classify_world_set(world, repo_root)
        randomizable = world_supports_spawn_randomization(world)

        # worlds that don't support randomized spawns only ever need one
        # seed -- every other seed would just be an identical duplicate
        if randomizable:
            seed_list = list(seeds)
        else:
            seed_list = [seeds[0]]

        for corruption in corruptions:
            if corruption == "clean":
                severity_list = [None]
            else:
                severity_list = list(severities)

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
                    trial_id = trial.trial_id()
                    if trial_id not in trials_by_id:
                        trial_ids_in_order.append(trial_id)
                    trials_by_id[trial_id] = trial

    result = []
    for trial_id in trial_ids_in_order:
        result.append(trials_by_id[trial_id])
    return result
