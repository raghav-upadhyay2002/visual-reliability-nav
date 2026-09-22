"""Maze-layout split for the failure predictor, over the current maze set
(see ../../maze_registry.csv -- the source of truth for every maze's
tier/attributes; this file's lists are a stratified sample drawn from it,
not independently maintained).

This split is carved entirely within `training_worlds` (13 mazes as of this
writing -- one hand-specced "simple" maze, originally train_maze_03, was
later reassigned to testing_worlds as a held-out maze, per the project's
"held out means never touched during training data collection" rule -- see
tools/handspec_mazes.py's test_maze_01 entry): the "held_out" group here is
explicitly a held-out *training-set* maze group (same pool the generator
drew from), not the project's separate reserved `testing_worlds` set. Read
as "an unseen layout ID", not "an unseen environment distribution" -- a
real held-out-distribution test would additionally sweep `testing_worlds`.

Stratified by tier (train_maze_01-02 simple, 04-07 medium, 08-11 complex,
12-13 tricky, 14 wide_open) so no split is accidentally all-one-difficulty:
  TRAIN:    01, 02 (simple) / 04, 05 (medium) / 08, 09, 10 (complex) / 12 (tricky)
  VAL:      06, 07 (medium) / 11 (complex)
  HELD_OUT: 13 (tricky) / 14 (wide_open) -- the hardest, least-represented
            tiers, deliberately held out rather than trained on.

All seeds and corruption variants of a given maze stay in the same split
(required so no layout leaks between train/val/held_out).
"""

TRAIN_MAZES = [
    "train_maze_01.wbt", "train_maze_02.wbt",
    "train_maze_04.wbt", "train_maze_05.wbt",
    "train_maze_08.wbt", "train_maze_09.wbt", "train_maze_10.wbt",
    "train_maze_12.wbt",
]  # (8)
VAL_MAZES = ["train_maze_06.wbt", "train_maze_07.wbt", "train_maze_11.wbt"]  # (3)
HELD_OUT_MAZES = ["train_maze_13.wbt", "train_maze_14.wbt"]  # (2)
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
