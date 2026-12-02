# Results

1. [Driving](#1-driving) - how well the robot reaches the ball
2. [Predicting failure](#2-predicting-failure-fresh-test) - warning before a close call
3. [Closed loop](#3-closed-loop-pilot) - acting on the warning

How to reproduce them: [eval/README.md](../eval/README.md).

## 1. Driving

20 mazes (15 `train_maze_*`, 5 held-out `test_maze_*`) x 5 starts (`canonical`, `swapped`, `start1`-`start3`),
real wall network, 240 s of simulated time per run. One run per combination. "No collision" is success + timeout and
is **not** success. Progress is the share of the shortest route covered; path is the mean distance driven.

### Clean camera

100/100 success, 0 collisions, 0 timeouts, in two separate batches (2026-10-08 and the clean runs of the
2026-10-29 sweep, where SPL was 0.795).

Diagnostic from 2026-10-08, with perfect wall masks from the simulator (`NAV_WALLS=true`): 99/100 success,
1 collision (train_maze_14). So with a clean camera the wall network is not what limits the robot. This diagnostic
has not been run under corruption.

### Camera corruptions (3,600 runs including clean)

Sources: `nav_corruption_sweep_frozen_2026-10-29_1114` and, for reduced_fov, `nav_reduced_fov_crop_2026-11-01_1258`
(both under `eval/results/`, not in git). reduced_fov was changed to a truly narrower picture; the earlier
black-bar version in the first batch is not used.

| camera | severity | runs | success | collided | timeout | no collision | progress | path (m) |
|---|---|---|---|---|---|---|---|---|
| clean | - | 100 | 100 | 0 | 0 | 100% | 1.00 | 2.74 |
| brightness_contrast | 1 | 100 | 94 | 0 | 6 | 100% | 0.94 | 4.83 |
| brightness_contrast | 2 | 100 | 94 | 0 | 6 | 100% | 0.96 | 5.26 |
| brightness_contrast | 3 | 100 | 95 | 0 | 5 | 100% | 0.96 | 4.72 |
| brightness_contrast | 4 | 100 | 97 | 0 | 3 | 100% | 0.97 | 4.48 |
| brightness_contrast | 5 | 100 | 96 | 0 | 4 | 100% | 0.97 | 4.73 |
| reduced_fov | 1 | 100 | 99 | 1 | 0 | 99% | 0.99 | 2.67 |
| reduced_fov | 2 | 100 | 100 | 0 | 0 | 100% | 1.00 | 3.05 |
| reduced_fov | 3 | 100 | 98 | 2 | 0 | 98% | 0.99 | 2.86 |
| reduced_fov | 4 | 100 | 97 | 3 | 0 | 97% | 0.98 | 3.00 |
| reduced_fov | 5 | 100 | 92 | 8 | 0 | 92% | 0.96 | 2.74 |
| noise | 1 | 100 | 100 | 0 | 0 | 100% | 1.00 | 3.07 |
| noise | 2 | 100 | 100 | 0 | 0 | 100% | 1.00 | 2.88 |
| noise | 3 | 100 | 95 | 0 | 5 | 100% | 0.97 | 3.12 |
| noise | 4 | 100 | 46 | 0 | 54 | 100% | 0.50 | 1.88 |
| noise | 5 | 100 | 9 | 1 | 90 | 99% | 0.12 | 1.88 |
| low_illumination | 1 | 100 | 100 | 0 | 0 | 100% | 1.00 | 2.83 |
| low_illumination | 2 | 100 | 100 | 0 | 0 | 100% | 1.00 | 3.10 |
| low_illumination | 3 | 100 | 24 | 0 | 76 | 100% | 0.27 | 1.35 |
| low_illumination | 4 | 100 | 0 | 0 | 100 | 100% | 0.00 | 0.02 |
| low_illumination | 5 | 100 | 0 | 0 | 100 | 100% | 0.00 | 0.01 |
| motion_blur | 1 | 100 | 99 | 0 | 1 | 100% | 0.99 | 3.21 |
| motion_blur | 2 | 100 | 98 | 0 | 2 | 100% | 0.98 | 3.34 |
| motion_blur | 3 | 100 | 74 | 1 | 25 | 99% | 0.78 | 3.33 |
| motion_blur | 4 | 100 | 61 | 4 | 35 | 96% | 0.68 | 3.03 |
| motion_blur | 5 | 100 | 50 | 3 | 47 | 97% | 0.56 | 3.24 |
| defocus_blur | 1 | 100 | 99 | 0 | 1 | 100% | 0.99 | 3.12 |
| defocus_blur | 2 | 100 | 97 | 0 | 3 | 100% | 0.98 | 3.06 |
| defocus_blur | 3 | 100 | 58 | 1 | 41 | 99% | 0.62 | 2.46 |
| defocus_blur | 4 | 100 | 36 | 3 | 61 | 97% | 0.41 | 1.90 |
| defocus_blur | 5 | 100 | 23 | 0 | 77 | 100% | 0.27 | 1.43 |
| occlusion | 1 | 100 | 99 | 0 | 1 | 100% | 0.99 | 3.10 |
| occlusion | 2 | 100 | 87 | 0 | 13 | 100% | 0.90 | 3.47 |
| occlusion | 3 | 100 | 62 | 1 | 37 | 99% | 0.70 | 3.88 |
| occlusion | 4 | 100 | 29 | 0 | 71 | 100% | 0.32 | 1.24 |
| occlusion | 5 | 100 | 10 | 3 | 87 | 97% | 0.13 | 0.52 |

#### Reading it

- **Most failures are timeouts, not collisions** (951 timeouts, 31 collisions).
- A high no-collision rate can mean a robot that barely moves: low_illumination 4-5 never collides and drives 1-2 cm.
- **reduced_fov is the dangerous one:** the robot still usually arrives, but it collides the most.
- **brightness_contrast** costs distance (longer paths) more than success.

### By maze size (clean vs. all corrupted runs pooled)

| grid | mazes | camera | runs | success | collided | timeout | no collision | progress | path (m) |
|---|---|---|---|---|---|---|---|---|---|
| 4x4 | 2 | clean | 10 | 10 | 0 | 0 | 100% | 1.00 | 1.96 |
| 4x4 | 2 | corrupted | 350 | 255 | 2 | 93 | 99% | 0.75 | 1.69 |
| 5x5 | 6 | clean | 30 | 30 | 0 | 0 | 100% | 1.00 | 2.67 |
| 5x5 | 6 | corrupted | 1050 | 784 | 7 | 259 | 99% | 0.77 | 2.84 |
| 6x6 | 8 | clean | 40 | 40 | 0 | 0 | 100% | 1.00 | 3.15 |
| 6x6 | 8 | corrupted | 1400 | 975 | 16 | 409 | 99% | 0.72 | 3.31 |
| 7x7 | 3 | clean | 15 | 15 | 0 | 0 | 100% | 1.00 | 2.43 |
| 7x7 | 3 | corrupted | 525 | 396 | 2 | 127 | 100% | 0.77 | 2.21 |
| 8x8 | 1 | clean | 5 | 5 | 0 | 0 | 100% | 1.00 | 2.46 |
| 8x8 | 1 | corrupted | 175 | 108 | 4 | 63 | 98% | 0.65 | 2.90 |

Cell sizes differ between mazes (0.30-0.60 m), so grid size alone is not physical size.

### By split

| mazes | camera | runs | success | collided | timeout | no collision | progress | path (m) |
|---|---|---|---|---|---|---|---|---|
| train (12) | clean | 60 | 60 | 0 | 0 | 100% | 1.00 | 2.74 |
| train (12) | corrupted | 2100 | 1515 | 14 | 571 | 99% | 0.74 | 2.59 |
| val (3) | clean | 15 | 15 | 0 | 0 | 100% | 1.00 | 1.81 |
| val (3) | corrupted | 525 | 409 | 9 | 107 | 98% | 0.79 | 1.80 |
| test (5) | clean | 25 | 25 | 0 | 0 | 100% | 1.00 | 3.33 |
| test (5) | corrupted | 875 | 594 | 8 | 273 | 99% | 0.71 | 4.00 |

The train / val / test split refers to the wall network's training mazes.

## 2. Predicting failure (fresh test)

Setup frozen first ([FROZEN_SETUP.md](../eval/predictor/FROZEN_SETUP.md)). Models trained only on the old sweeps,
tested on 1,040 new runs (reduced_fov, occlusion, motion_blur at severities 4-5: 308 success, 14 collided, 717
timeout, 1 crashed). Thresholds were chosen on old validation data for 1 false alarm per minute; the rate each method
**really reached** is in the last column.

| method | collisions warned >= 1 s early (of 14) | close calls (of 64) | timing AUC, collisions | false alarms/min reached |
| --- | --- | --- | --- | --- |
| Random | 3% | 2% | 0.49 | 1.06 |
| Corruption-only (oracle) | 14% | 6% | 0.50 | 0.47 |
| OOD-KL | 0% | 2% | 0.42 | 4.79 |
| OOD-AE | 1% | 3% | 0.56 | 4.56 |
| Ours: picture only | 34% | 37% | 0.65 | 2.59 |
| Ours: picture + signals | 50% | 46% | 0.81 | 2.44 |

- Only 14 collisions; no method hit its target rate; defocus_blur is not included.
- Against both OOD detectors, picture + signals is ahead with 95% intervals above zero. Against Corruption-only the
  collision intervals include zero.
- Full tables: [tables_fresh.md](../eval/predictor/results/tables_fresh.md), corruptions left out of training:
  [tables_fresh_heldout.md](../eval/predictor/results/tables_fresh_heldout.md).

### Timing per corruption

The per-corruption sections of `tables_fresh.md` repeat the timing AUC of **all** runs (noted there). Computed per
corruption, the picture differs, especially for reduced_fov:

| timing AUC (collisions / close calls) | OOD-KL | OOD-AE | ours: picture | ours: picture + signals |
| --- | --- | --- | --- | --- |
| reduced_fov | 0.57 / 0.47 | 0.57 / 0.52 | 0.44 / 0.54 | 0.70 / 0.70 |
| occlusion (no collisions) | - / 0.73 | - / 0.62 | - / 0.61 | - / 0.75 |
| motion_blur | 0.35 / 0.32 | 0.55 / 0.41 | 0.73 / 0.75 | 0.85 / 0.83 |

Earlier rounds (offline, on the old data) are in [archive/predictor_rounds_1_to_4](../archive/predictor_rounds_1_to_4/).

## 3. Closed loop (pilot)

The robot stops for 1 s when a warning comes. Test mazes, 5 fixed + 5 corner starts each, severity 5, 90 s limit,
875 runs, 873 finished (2 crashed and are left out).

reduced_fov, occlusion and motion_blur pooled:

| condition | runs | success | collided | timeout | no collision | close calls | progress | path (m) | stops per run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| No warning | 150 | 60 | 4 | 86 | 97% | 15 | 0.47 | 1.55 | 0.0 |
| Random warnings | 150 | 63 | 5 | 82 | 97% | 15 | 0.46 | 1.50 | 7.4 |
| OOD-KL warnings | 149 | 60 | 5 | 84 | 97% | 15 | 0.47 | 1.56 | 6.4 |
| Ours | 150 | 55 | 3 | 92 | 98% | 17 | 0.43 | 1.46 | 6.8 |
| Always slower | 150 | 59 | 5 | 86 | 97% | 17 | 0.45 | 1.47 | 0.0 |

noise 5 (no danger expected):

| condition | runs | success | collided | timeout | no collision | close calls | progress | path (m) | stops per run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| No warning | 25 | 1 | 0 | 24 | 100% | 0 | 0.08 | 1.16 | 0.0 |
| Random warnings | 25 | 1 | 0 | 24 | 100% | 0 | 0.09 | 1.11 | 5.5 |
| OOD-KL warnings | 25 | 1 | 0 | 24 | 100% | 0 | 0.08 | 1.16 | 0.0 |
| Ours | 24 | 0 | 0 | 24 | 100% | 0 | 0.04 | 0.85 | 5.2 |
| Always slower | 25 | 0 | 0 | 25 | 100% | 0 | 0.05 | 1.09 | 0.0 |

- **Stopping on our warnings did not make the robot clearly safer.** Against no warning, per run: collisions -0.01
  [-0.02, +0.00], close calls +0.01 [-0.03, +0.07], success -0.03 [-0.07, +0.00].
- Against random warnings at the same stop rate, success was lower: -0.05 [-0.09, -0.01].
- It also fired on noise runs (5.2 stops per run), where there were no close calls, and progress dropped there.
- A possible reason, not tested: after the stop the robot resumes the same plan.
- Full tables: [closed_loop_tables.md](../eval/predictor/results/closed_loop_tables.md).
