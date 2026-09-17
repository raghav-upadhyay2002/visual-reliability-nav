"""Label functions for the failure predictor.

Both take one trial's full per-step row sequence (a pandas DataFrame, sorted
by sim_time_s) plus the trial's outcome (from summary.jsonl -- simulator
ground truth, label-only, NEVER a model input -- see dataset.py's
EXCLUDED_FROM_FEATURES guard).
"""

import numpy as np

# Perception outputs whose corrupted-frame reading can be compared against
# the same detector run on the pre-corruption '<flag>_clean' frame.
_DIVERGENCE_FLAGS = ["wall_ahead", "wall_left", "wall_front_right", "wall_right", "target_visible"]


def collision_within_horizon_labels(rows, outcome, horizon_s):
    """Primary target: y=1 at a row iff a collision occurs within horizon_s
    seconds of that row's sim_time_s. Success/timeout trials never collide,
    so every row is y=0."""
    if outcome != "collided" or len(rows) == 0:
        return np.zeros(len(rows), dtype=int)
    t_collision = rows["sim_time_s"].iloc[-1]
    return ((t_collision - rows["sim_time_s"]) <= horizon_s).astype(int).to_numpy()


def unreliable_labels(rows):
    """Secondary, diagnostic label (not the primary training target -- the
    outcome-only collision label is itself contaminated by the wall-following
    loop-trap, since most trials never collide regardless of perception
    quality). y=1 at a row iff any actuated wall/target flag diverges from
    its pre-corruption '<flag>_clean' counterpart at that row -- i.e.
    corruption already changed what the robot believes, whether or not that
    particular row happens to precede a collision. Available in the built
    dataset table for future diagnostic use; Question 4's reported numbers
    use collision_within_horizon_labels only."""
    out = np.zeros(len(rows), dtype=int)
    for flag in _DIVERGENCE_FLAGS:
        out |= (rows[flag].to_numpy() != rows[f"{flag}_clean"].to_numpy()).astype(int)
    return out
