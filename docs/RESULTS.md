# Driving results

How well the robot (`controllers/new_main/`) reaches the ball. Failure prediction is in
[eval/README.md](../eval/README.md).

20 mazes (15 in `training_worlds/`, 5 in `testing_worlds/`) x 5 starts (`canonical`, `swapped`, `start1`-`start3`),
real wall network, 240 s of simulated time per run. One run per combination. "No collision" is success + timeout and
is **not** success. Progress is the share of the shortest route covered; path is the mean distance driven.

## Clean camera

100/100 success, 0 collisions, 0 timeouts, in two separate batches (2026-10-08 and the clean runs of the
2026-10-29 sweep, where SPL was 0.795).

Diagnostic from 2026-10-08, with perfect wall masks from the simulator (`NAV_WALLS=true`): 99/100 success,
1 collision (train_maze_14). So with a clean camera the wall network is not what limits the robot. This diagnostic
has not been run under corruption.

## Camera corruptions (3,600 runs including clean)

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

### Reading it

- **Most failures are timeouts, not collisions** (951 timeouts, 31 collisions).
- A high no-collision rate can mean a robot that barely moves: low_illumination 4-5 never collides and drives 1-2 cm.
- **reduced_fov is the dangerous one:** the robot still usually arrives, but it collides the most.
- **brightness_contrast** costs distance (longer paths) more than success.

## By maze size (clean vs. all corrupted runs pooled)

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

## By split

| mazes | camera | runs | success | collided | timeout | no collision | progress | path (m) |
|---|---|---|---|---|---|---|---|---|
| train (12) | clean | 60 | 60 | 0 | 0 | 100% | 1.00 | 2.74 |
| train (12) | corrupted | 2100 | 1515 | 14 | 571 | 99% | 0.74 | 2.59 |
| val (3) | clean | 15 | 15 | 0 | 0 | 100% | 1.00 | 1.81 |
| val (3) | corrupted | 525 | 409 | 9 | 107 | 98% | 0.79 | 1.80 |
| test (5) | clean | 25 | 25 | 0 | 0 | 100% | 1.00 | 3.33 |
| test (5) | corrupted | 875 | 594 | 8 | 273 | 99% | 0.71 | 4.00 |

The train / val / test split refers to the wall network's training mazes.
