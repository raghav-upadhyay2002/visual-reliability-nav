# Baseline Controller Results: Where It Succeeds and Fails

792 trials of the baseline controller (right-hand wall-following + gated red-target seeking,
HSV wall-color detection) across 11 training mazes, under `clean` and 7 visual corruption
types at 5 severities each (2 seeds per condition, 300s timeout per trial). Outcome
(`success` / `collided` / `timeout`) is decided by ground-truth distance-to-target from the
Webots supervisor -- never by the robot's own camera. Figures and underlying data regenerate
from `eval/results/*/summary.jsonl` via `eval/results_visualization.ipynb` (charts) and
`eval/build_results_table.py` (tables below).

## Outcome by corruption type

![Outcome by corruption type](eval/figures/outcome_by_corruption_type.png)

**Clean baseline: 0% success** (22 trials, only 1 collision, the rest timeout) -- the
single biggest finding here is that the baseline controller's structural wall-following
loop-trap dominates outcomes almost independent of corruption. Corruption doesn't need to
be present for the controller to fail; it mostly changes *how* it fails.

Collision rate varies enormously by corruption type:

- `low_illumination` (83.6%), `reduced_fov` (70.9%), `brightness_contrast` (70.0%), and
  `occlusion` (67.3%) drive the robot **into walls** far more than the clean baseline (4.5%).
- `motion_blur` (4.5%) and `defocus_blur` (7.3%) barely raise the collision rate above clean
  at all -- instead they push trials toward **timeout** (93.6% / 91.8%), meaning the robot
  keeps wandering rather than crashing.

## Effect of severity, per corruption type

![Severity trends](eval/figures/severity_trends.png)

Collision rate (red) and timeout rate (amber) across severities 1-5, 22 trials per point.
A green dot marks a severity that produced at least one real success (verified against the
saved camera frames -- see conversation history for the occlusion/noise frame checks).

- `low_illumination`, `brightness_contrast`, `reduced_fov`, and `noise` all show a clear
  monotonic swing from mostly-timeout at severity 1 to mostly-collision by severity 3-5.
- `brightness_contrast` was recalibrated this round specifically because of this chart: it
  used to jump from 0% effect at severities 1-3 straight to 100% collision at 4-5 (a cliff,
  not a scale). It now ramps smoothly (27% -> 36% -> 86% -> 100% -> 100% collision).
- `occlusion` dips at severity 4 (68%) between two higher neighbors (73%, 100%) -- plausible
  given each severity uses one fixed random patch position per seed, so it isn't a smooth
  function of patch size alone.
- `motion_blur` and `defocus_blur` stay flat and low across all 5 severities -- neither
  ever meaningfully increases collision rate, consistent with them mostly causing timeouts
  (see chart above) rather than wall-detector failures.

## Outcome by maze

![Outcome by maze](eval/figures/outcome_by_maze.png)

All 7 corruption types and 5 severities pooled per training maze (72 trials each). Only
`train_maze_08` (8.3% success) and `train_maze_09` (4.2%) produced meaningful success rates;
`train_maze_07` managed exactly 1 success out of 72. The other 8 mazes -- including under
`clean` -- never succeeded once, consistent with the structural wall-following loop-trap
found earlier on `train_maze_01`/`train_maze_09` dominating regardless of which corruption
was applied.

## Summary

| Finding | Evidence |
|---|---|
| Corruption is not the main bottleneck | 0% success on `clean`, same structural failure as corrupted runs |
| Some corruptions cause collisions, others cause wandering | low_illumination/reduced_fov/brightness_contrast/occlusion -> collision; motion_blur/defocus_blur -> timeout |
| Severity mostly scales smoothly (after the brightness_contrast fix) | see per-type severity charts |
| Success is maze-dependent, not corruption-dependent | only mazes 07-09 ever succeed, across many different corruption types |

---

## Full data tables

### By corruption type (all severities pooled)

| key | n | success | collided | timeout | success_rate | collision_rate | timeout_rate | mean_spl_on_success | mean_sim_time_s |
|---|---|---|---|---|---|---|---|---|---|
| brightness_contrast | 110 | 0 | 77 | 33 | 0.0% | 70.0% | 30.0% | - | 205.6 |
| clean | 22 | 0 | 1 | 21 | 0.0% | 4.5% | 95.5% | - | 648.2 |
| defocus_blur | 110 | 1 | 8 | 101 | 0.9% | 7.3% | 91.8% | 0.462 | 603.7 |
| low_illumination | 110 | 0 | 92 | 18 | 0.0% | 83.6% | 16.4% | - | 88.5 |
| motion_blur | 110 | 2 | 5 | 103 | 1.8% | 4.5% | 93.6% | 0.299 | 564.3 |
| noise | 110 | 2 | 67 | 41 | 1.8% | 60.9% | 37.3% | 0.569 | 214.6 |
| occlusion | 110 | 3 | 74 | 33 | 2.7% | 67.3% | 30.0% | 0.401 | 255.1 |
| reduced_fov | 110 | 2 | 78 | 30 | 1.8% | 70.9% | 27.3% | 0.484 | 214.5 |

### By corruption type x severity

| corruption_type | severity | n | success | collided | timeout | success_rate | collision_rate | timeout_rate | mean_spl_on_success | mean_sim_time_s |
|---|---|---|---|---|---|---|---|---|---|---|
| brightness_contrast | sev1 | 22 | 0 | 6 | 16 | 0.0% | 27.3% | 72.7% | - | 524.2 |
| brightness_contrast | sev2 | 22 | 0 | 8 | 14 | 0.0% | 36.4% | 63.6% | - | 396.4 |
| brightness_contrast | sev3 | 22 | 0 | 19 | 3 | 0.0% | 86.4% | 13.6% | - | 97.5 |
| brightness_contrast | sev4 | 22 | 0 | 22 | 0 | 0.0% | 100.0% | 0.0% | - | 5.6 |
| brightness_contrast | sev5 | 22 | 0 | 22 | 0 | 0.0% | 100.0% | 0.0% | - | 4.3 |
| clean | clean | 22 | 0 | 1 | 21 | 0.0% | 4.5% | 95.5% | - | 648.2 |
| defocus_blur | sev1 | 22 | 0 | 0 | 22 | 0.0% | 0.0% | 100.0% | - | 626.8 |
| defocus_blur | sev2 | 22 | 0 | 3 | 19 | 0.0% | 13.6% | 86.4% | - | 593.4 |
| defocus_blur | sev3 | 22 | 1 | 1 | 20 | 4.5% | 4.5% | 90.9% | 0.462 | 611.0 |
| defocus_blur | sev4 | 22 | 0 | 3 | 19 | 0.0% | 13.6% | 86.4% | - | 579.2 |
| defocus_blur | sev5 | 22 | 0 | 1 | 21 | 0.0% | 4.5% | 95.5% | - | 608.1 |
| low_illumination | sev1 | 22 | 0 | 5 | 17 | 0.0% | 22.7% | 77.3% | - | 362.8 |
| low_illumination | sev2 | 22 | 0 | 21 | 1 | 0.0% | 95.5% | 4.5% | - | 61.7 |
| low_illumination | sev3 | 22 | 0 | 22 | 0 | 0.0% | 100.0% | 0.0% | - | 8.1 |
| low_illumination | sev4 | 22 | 0 | 22 | 0 | 0.0% | 100.0% | 0.0% | - | 5.0 |
| low_illumination | sev5 | 22 | 0 | 22 | 0 | 0.0% | 100.0% | 0.0% | - | 5.0 |
| motion_blur | sev1 | 22 | 0 | 0 | 22 | 0.0% | 0.0% | 100.0% | - | 618.1 |
| motion_blur | sev2 | 22 | 0 | 0 | 22 | 0.0% | 0.0% | 100.0% | - | 616.4 |
| motion_blur | sev3 | 22 | 0 | 2 | 20 | 0.0% | 9.1% | 90.9% | - | 591.7 |
| motion_blur | sev4 | 22 | 1 | 1 | 20 | 4.5% | 4.5% | 90.9% | 0.133 | 510.1 |
| motion_blur | sev5 | 22 | 1 | 2 | 19 | 4.5% | 9.1% | 86.4% | 0.464 | 485.3 |
| noise | sev1 | 22 | 0 | 3 | 19 | 0.0% | 13.6% | 86.4% | - | 440.2 |
| noise | sev2 | 22 | 1 | 6 | 15 | 4.5% | 27.3% | 68.2% | 0.433 | 366.6 |
| noise | sev3 | 22 | 1 | 15 | 6 | 4.5% | 68.2% | 27.3% | 0.705 | 188.8 |
| noise | sev4 | 22 | 0 | 21 | 1 | 0.0% | 95.5% | 4.5% | - | 65.8 |
| noise | sev5 | 22 | 0 | 22 | 0 | 0.0% | 100.0% | 0.0% | - | 11.5 |
| occlusion | sev1 | 22 | 0 | 6 | 16 | 0.0% | 27.3% | 72.7% | - | 459.5 |
| occlusion | sev2 | 22 | 0 | 15 | 7 | 0.0% | 68.2% | 31.8% | - | 375.7 |
| occlusion | sev3 | 22 | 2 | 16 | 4 | 9.1% | 72.7% | 18.2% | 0.378 | 204.9 |
| occlusion | sev4 | 22 | 1 | 15 | 6 | 4.5% | 68.2% | 27.3% | 0.445 | 219.2 |
| occlusion | sev5 | 22 | 0 | 22 | 0 | 0.0% | 100.0% | 0.0% | - | 16.0 |
| reduced_fov | sev1 | 22 | 1 | 5 | 16 | 4.5% | 22.7% | 72.7% | 0.205 | 504.6 |
| reduced_fov | sev2 | 22 | 0 | 14 | 8 | 0.0% | 63.6% | 36.4% | - | 313.4 |
| reduced_fov | sev3 | 22 | 1 | 19 | 2 | 4.5% | 86.4% | 9.1% | 0.764 | 108.3 |
| reduced_fov | sev4 | 22 | 0 | 20 | 2 | 0.0% | 90.9% | 9.1% | - | 75.7 |
| reduced_fov | sev5 | 22 | 0 | 20 | 2 | 0.0% | 90.9% | 9.1% | - | 70.3 |

### By maze (all corruptions/severities pooled)

| key | n | success | collided | timeout | success_rate | collision_rate | timeout_rate | mean_spl_on_success | mean_sim_time_s |
|---|---|---|---|---|---|---|---|---|---|
| train_maze_01.wbt | 72 | 0 | 31 | 41 | 0.0% | 43.1% | 56.9% | - | 368.0 |
| train_maze_02.wbt | 72 | 0 | 36 | 36 | 0.0% | 50.0% | 50.0% | - | 321.4 |
| train_maze_03.wbt | 72 | 0 | 36 | 36 | 0.0% | 50.0% | 50.0% | - | 316.4 |
| train_maze_04.wbt | 72 | 0 | 35 | 37 | 0.0% | 48.6% | 51.4% | - | 337.1 |
| train_maze_05.wbt | 72 | 0 | 48 | 24 | 0.0% | 66.7% | 33.3% | - | 234.3 |
| train_maze_06.wbt | 72 | 0 | 37 | 35 | 0.0% | 51.4% | 48.6% | - | 317.7 |
| train_maze_07.wbt | 72 | 1 | 30 | 41 | 1.4% | 41.7% | 56.9% | 0.705 | 369.0 |
| train_maze_08.wbt | 72 | 6 | 37 | 29 | 8.3% | 51.4% | 40.3% | 0.471 | 274.4 |
| train_maze_09.wbt | 72 | 3 | 42 | 27 | 4.2% | 58.3% | 37.5% | 0.280 | 277.6 |
| train_maze_10.wbt | 72 | 0 | 43 | 29 | 0.0% | 59.7% | 40.3% | - | 276.7 |
| train_maze_11.wbt | 72 | 0 | 27 | 45 | 0.0% | 37.5% | 62.5% | - | 384.4 |
