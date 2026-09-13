# Maze1 Clean Baseline: Deep Trial Analysis

Source: `eval/results/maze1_clean_300sim_exact/trials/train_maze_01-clean-na-seed0.csv`
(1 trial, `train_maze_01.wbt`, `clean` condition, seed 0, exact 300s sim-timeout).

## Outcome mechanics

- `timeout` at exactly `sim_time_s = 300.000`, `dist_to_target = 0.90m` (success radius is
  0.1m), `path_length_m = 25.90m`, zero collisions.
- Average speed over the whole run: 25.90m / 300s ≈ **0.086 m/s** -- consistent with the
  e-puck's low motor velocities (mostly capped at 5.0 rad/s the whole trial).

## Target was never once seen

`target_visible` is `False` for all 9,375 logged frames (100% of the episode). `detect_target`'s
red-mask HSV thresholds are fine in isolation (`TARGET_BALL` is pure `color 1 0 0`), so this
isn't a color-detection miscalibration -- the robot's front camera simply never got
line-of-sight down a corridor toward it. Every meter of the 25.9m traveled was pure right-hand
wall-following (`wall_right` true 51% of steps), with zero target-seeking contribution.

## The loop-trap, visible in the trajectory

Quantizing `robot_x/y` onto the maze's 0.5m grid (`grid_size=10, cell_size=0.5` -> 100 cells
total):

| window | unique cells discovered |
|---|---|
| t <= 30s | 7 |
| t <= 60s | 13 |
| t <= 90s | 14 |
| t <= 120-210s | **16 (flat -- zero new cells for 120 straight seconds)** |
| t <= 300s | 22 |

Cells `(1,1)` and `(1,2)` each get revisited 4 separate times in the collapsed transition
sequence -- the robot is cycling through the same handful of cells rather than making forward
progress along the wall. It only breaks out and resumes discovery in the final ~90s, ending up
close to (but short of) the target essentially by luck of where the wall-following eventually
led it, not because it saw the goal.

This matches the previously documented finding that the clean baseline's structural
wall-following loop-trap dominates outcomes almost independent of corruption, called out
specifically on `train_maze_01`. This trial is frame-level confirmation of that mechanism:
22/100 cells explored, a 120s dead stall, target never sighted.

## Harness note

The new exact-sim-timeout path (`MAZE_NAV_SIM_TIMEOUT_S`) worked cleanly -- cut at precisely
300.000s, `timed_out: false` (no external wall-clock kill needed), no crash. The CSV schema
here predates the current `maze_nav.py` instrumentation changes (no `target_pixel_count` /
`frame_sharpness` / `dist_to_nearest_wall_m` columns) -- this run was captured before those
columns were added, so a fresh clean sweep would carry the new instrumentation.
