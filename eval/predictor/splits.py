"""Maze-layout split for the failure predictor.

The predictor is built entirely from the existing Baseline-1 (absolute
detector) logs -- no new simulation runs. There is zero existing simulation
data for any `testing_worlds` maze; all 792 Baseline-1 trials are on
`training_worlds` mazes only. So this split is carved entirely within the 11
`training_worlds` mazes: the "held_out" group here is explicitly a held-out
*training-set* maze group (same procedurally-generated pool/distribution as
train/val), not the project's separate reserved `testing_worlds` set. Read
as "an unseen layout ID", not "an unseen environment distribution" -- a
real held-out-distribution test would additionally sweep `testing_worlds`.

All seeds and corruption variants of a given maze stay in the same split
(required so no layout leaks between train/val/held_out).
"""

TRAIN_MAZES = [f"train_maze_{i:02d}.wbt" for i in range(1, 8)]     # 01-07 (7)
VAL_MAZES = ["train_maze_08.wbt", "train_maze_09.wbt"]              # (2)
HELD_OUT_MAZES = ["train_maze_10.wbt", "train_maze_11.wbt"]         # (2)
ALL_MAZES = TRAIN_MAZES + VAL_MAZES + HELD_OUT_MAZES


def split_for_maze(world_name):
    """'train' | 'val' | 'held_out' | None (maze not in this predictor's split)."""
    if world_name in TRAIN_MAZES:
        return "train"
    if world_name in VAL_MAZES:
        return "val"
    if world_name in HELD_OUT_MAZES:
        return "held_out"
    return None
