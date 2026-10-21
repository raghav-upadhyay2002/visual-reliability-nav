# Results

Current status of `controllers/new_main/` (the active controller: wall-finding network + map +
frontier exploration). For the retired `maze_nav` controller's results on the retired 16-maze set
(color-based detection, corruption sweep, early-failure prediction), see
[`docs/RESULTS_maze_nav_baseline.md`](RESULTS_maze_nav_baseline.md) -- different controller,
different maze set, not comparable to the numbers below.

## Latest full sweep (2026-10-08)

- Source: `eval/nav_eval.py`, batch `eval/results/nav_2026-10-08_1501/` (not in git --
  reproduce with `python eval/nav_eval.py`; see the README's "Evaluating the full navigator"
  section).
- 100 runs per wall source: 20 mazes (15 `training_worlds` + 5 `testing_worlds`) x 5 starts
  (`canonical`, `swapped`, `start1`, `start2`, `start3`).
- `walls = network`: the real method (camera -> wall network -> map). `walls = true`: DIAGNOSTIC,
  perfect wall masks from the simulator instead of the network's prediction -- run alongside the
  real one to see how much headroom the wall network itself is leaving on the table.
- **Clean camera only.** The corruptions used in the `maze_nav` analysis are not wired into
  `new_main` yet (see README), so nothing here says anything about reliability under corruption.

### Headline

**100/100 (100%) success with the real wall network** -- zero collisions, zero timeouts, across
every training, validation, and test maze.

| walls | split | runs | success | collided | timeout | success_rate | spl | progress | time_to_ball_s | closest_wall_cm |
|---|---|---|---|---|---|---|---|---|---|---|
| network | train | 60 | 60 | 0 | 0 | 1.0 | 0.793 | 1.0 | 41.0 | 5.5 |
| network | val | 15 | 15 | 0 | 0 | 1.0 | 0.886 | 1.0 | 26.4 | 6.0 |
| network | test | 25 | 25 | 0 | 0 | 1.0 | 0.77 | 1.0 | 55.5 | 6.9 |
| network | **all** | **100** | **100** | **0** | **0** | **1.0** | **0.801** | **1.0** | 42.4 | 5.5 |
| true | train | 60 | 59 | 1 | 0 | 0.983 | 0.8 | 0.985 | 40.0 | 4.0 |
| true | val | 15 | 15 | 0 | 0 | 1.0 | 0.858 | 1.0 | 28.0 | 7.0 |
| true | test | 25 | 25 | 0 | 0 | 1.0 | 0.827 | 1.0 | 45.3 | 8.0 |
| true | all | 100 | 99 | 1 | 0 | 0.99 | 0.815 | 0.991 | 39.6 | 4.0 |

`spl` = success x shortest route / max(shortest route, path driven) (0 for a failed run). `progress`
= share of the shortest route covered. `time_to_ball_s` is the mean over successful runs;
`closest_wall_cm` is the closest the robot centre came to any wall in any run of that row
(collision is below 4 cm).

### Per maze (walls = network)

| maze | runs | success_rate | spl | time_to_ball_s | closest_wall_cm |
|---|---|---|---|---|---|
| test_maze_01 | 5 | 1.0 | 0.967 | 36.9 | 7.8 |
| test_maze_02 | 5 | 1.0 | 0.628 | 86.9 | 8.2 |
| test_maze_03 | 5 | 1.0 | 0.833 | 42.6 | 6.9 |
| test_maze_04 | 5 | 1.0 | 0.89 | 25.1 | 9.1 |
| test_maze_05 | 5 | 1.0 | 0.533 | 86.2 | 8.5 |
| train_maze_01 | 5 | 1.0 | 0.802 | 58.4 | 8.0 |
| train_maze_02 | 5 | 1.0 | 0.84 | 28.0 | 7.4 |
| train_maze_04 | 5 | 1.0 | 0.998 | 22.4 | 12.1 |
| train_maze_05 | 5 | 1.0 | 0.997 | 15.9 | 7.7 |
| train_maze_06 | 5 | 1.0 | 0.822 | 35.0 | 8.5 |
| train_maze_08 | 5 | 1.0 | 0.957 | 19.7 | 7.5 |
| train_maze_09 | 5 | 1.0 | 0.857 | 22.9 | 9.7 |
| train_maze_10 | 5 | 1.0 | 0.898 | 28.5 | 9.5 |
| train_maze_11 | 5 | 1.0 | 0.708 | 32.9 | 7.1 |
| train_maze_12 | 5 | 1.0 | 0.486 | 81.7 | 7.1 |
| train_maze_13 | 5 | 1.0 | 0.862 | 31.6 | 6.0 |
| train_maze_14 | 5 | 1.0 | 0.771 | 50.0 | 5.5 |
| train_maze_16 | 5 | 1.0 | 0.645 | 49.2 | 7.7 |
| train_maze_18 | 5 | 1.0 | 0.673 | 54.6 | 10.0 |
| train_maze_20 | 5 | 1.0 | 0.864 | 40.5 | 10.4 |

Full table (both wall sources, every maze) is in `eval/results/nav_2026-10-08_1501/summary.md`.

### Reading it

- **`network` and `true` are nearly identical** (100% vs 99% success; SPL 0.801 vs 0.815
  overall). The one diagnostic-only collision happened on `train_maze_14` with *perfect* wall
  masks, not with the real network -- so the wall-perception network is not currently `new_main`'s
  bottleneck. Whatever headroom is left (SPL well under 1.0 on some mazes) comes from the
  exploration/planning side, not from wall detection.
- **Path efficiency (SPL) depends on maze geometry far more than on wall source.** Compare
  `train_maze_04` (SPL ~1.0, close to a straight shot) with `train_maze_12` / `test_maze_05` (SPL
  0.49-0.53, much more winding) *within the same wall source* -- that spread is about the maze,
  not the controller.
- **The held-out test split (SPL 0.77) is close to the training split (0.793)**, with no
  collisions or timeouts in either. No sign of overfitting in the navigation itself (separate from
  the wall network's own train/val/test split in `controllers/new_main/splits.json`).
- An earlier 2-maze smoke test (`eval/results/nav_2026-10-08_1459/`, `train_maze_04` only) is
  superseded by this full batch; kept only as a quick sanity-check reference, not a result.

### Caveats

- **Clean camera only.** No corruption sweep has been run for `new_main`. `docs/RESULTS_maze_nav_baseline.md`
  Part 1b describes what corruption did to the *old* controller -- not expected to transfer, since
  `new_main` replaced both the perception approach and the decision logic that produced those
  failures.
- **One sweep, not repeated trials.** These are single runs per (maze, start, wall source), not
  averaged over multiple seeds -- though each maze is already exercised from 5 different starts,
  so the result isn't from one lucky configuration.

## History

[`docs/RESULTS_maze_nav_baseline.md`](RESULTS_maze_nav_baseline.md) has the full write-up of the
retired `maze_nav` controller on the retired 16-maze set: a 0/22 clean-condition success rate, a
four-mechanism failure-mode breakdown, a normalized-threshold variant (Baseline 2), and an early
failure-prediction model. Useful background on the project's history and methodology -- not
comparable numbers to the results above.
