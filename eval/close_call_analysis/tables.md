### Task 1 (each cell: train+val mazes / test mazes)

| corruption | sev | median row error | columns >= 1 row too high | columns >= 1 row too low | median dist. error, walls < 20 cm | median dist. error, walls < 50 cm |
|---|---|---|---|---|---|---|
| clean | 0 | 0 / 0 | 9% / 8% | 11% / 12% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| low_illumination | 3 | -29 / -29 | 3% / 1% | 85% / 86% | -9.4 / -11.3 cm | -15.9 / -14.5 cm |
| low_illumination | 5 | -30 / -31 | 0% / 0% | 100% / 100% | -12.9 / -11.7 cm | -18.2 / -19.2 cm |
| motion_blur | 3 | 0 / 0 | 24% / 43% | 45% / 17% | 0.0 / 0.8 cm | 0.0 / 0.0 cm |
| motion_blur | 5 | -2 / 0 | 24% / 47% | 66% / 44% | -4.2 / 0.9 cm | -11.4 / 0.0 cm |
| defocus_blur | 3 | -1 / -1 | 13% / 17% | 54% / 52% | -0.8 / -1.2 cm | -4.6 / -1.4 cm |
| defocus_blur | 5 | -30 / -28 | 6% / 17% | 83% / 69% | -11.6 / -10.0 cm | -17.3 / -12.6 cm |
| occlusion | 3 | 0 / 0 | 12% / 12% | 33% / 36% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| occlusion | 5 | -16 / -17 | 15% / 11% | 66% / 71% | -8.0 / -6.8 cm | -11.0 / -10.0 cm |
| noise | 3 | 0 / 0 | 8% / 7% | 33% / 28% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| noise | 5 | -23 / -25 | 3% / 2% | 82% / 81% | -6.3 / -9.9 cm | -13.2 / -11.8 cm |
| brightness_contrast | 3 | 0 / 0 | 8% / 6% | 13% / 13% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| brightness_contrast | 5 | 0 / 0 | 8% / 7% | 13% / 18% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| reduced_fov | 3 | 0 / 0 | 9% / 8% | 13% / 14% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| reduced_fov | 5 | 0 / 0 | 12% / 12% | 13% / 14% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |

### Task 2: per corruption (each cell: train+val / test)

| corruption | runs (tv / test) | collisions | close-call events | runs with a close call |
|---|---|---|---|---|
| clean | 75 / 25 | 0 / 0 | 3 / 0 | 3 / 0 |
| low_illumination | 375 / 125 | 0 / 0 | 2 / 0 | 2 / 0 |
| motion_blur | 375 / 125 | 6 / 2 | 17 / 4 | 16 / 4 |
| defocus_blur | 375 / 125 | 4 / 0 | 9 / 1 | 8 / 1 |
| occlusion | 375 / 125 | 2 / 2 | 12 / 9 | 8 / 5 |
| noise | 375 / 125 | 1 / 0 | 6 / 0 | 6 / 0 |
| brightness_contrast | 375 / 125 | 0 / 0 | 3 / 0 | 3 / 0 |
| reduced_fov | 375 / 125 | 10 / 4 | 37 / 24 | 33 / 22 |
| **all** | 2700 / 900 | 23 / 8 | 89 / 38 | 79 / 32 |

### Task 2: per severity (clean = 0)

| severity | runs (tv / test) | collisions | close-call events | runs with a close call |
|---|---|---|---|---|
| 0 | 75 / 25 | 0 / 0 | 3 / 0 | 3 / 0 |
| 1 | 525 / 175 | 1 / 0 | 4 / 1 | 4 / 1 |
| 2 | 525 / 175 | 0 / 0 | 7 / 5 | 7 / 5 |
| 3 | 525 / 175 | 5 / 0 | 12 / 4 | 12 / 4 |
| 4 | 525 / 175 | 6 / 4 | 28 / 14 | 24 / 13 |
| 5 | 525 / 175 | 11 / 4 | 35 / 14 | 29 / 9 |
| **all** | 2700 / 900 | 23 / 8 | 89 / 38 | 79 / 32 |

### Task 2: leave-one-corruption-out folds (close-call events of the held-out corruption on the test mazes)

| held-out corruption | test runs | close-call events | runs with one | collision events | short of 30 by |
|---|---|---|---|---|---|
| low_illumination | 125 | 0 | 0 | 0 | 30 |
| motion_blur | 125 | 4 | 4 | 2 | 26 |
| defocus_blur | 125 | 1 | 1 | 0 | 29 |
| occlusion | 125 | 9 | 5 | 2 | 21 |
| noise | 125 | 0 | 0 | 0 | 30 |
| brightness_contrast | 125 | 0 | 0 | 0 | 30 |
| reduced_fov | 125 | 24 | 22 | 4 | 6 |

### Task 3A: pictures in the 2 s before a close call vs matched controls (centre third of the picture)

| group | corruption | case pictures | close-call runs | mean row error: case / control | share >= 2 rows: case / control |
|---|---|---|---|---|---|
| test | defocus_blur | 4 | 1 | 0.25 / -0.50 | 0% / 0% |
| test | motion_blur | 17 | 4 | -0.06 / -3.35 | 29% / 17% |
| test | occlusion | 34 | 5 | 1.41 / 0.67 | 58% / 49% |
| test | reduced_fov | 90 | 22 | -0.09 / -0.02 | 0% / 2% |
| train+val | brightness_contrast | 12 | 3 | 0.17 / -0.04 | 0% / 1% |
| train+val | clean | 12 | 3 | 0.00 / -0.04 | 0% / 0% |
| train+val | defocus_blur | 35 | 8 | -3.56 / -13.55 | 6% / 2% |
| train+val | low_illumination | 8 | 2 | -16.50 / -9.56 | 0% / 1% |
| train+val | motion_blur | 67 | 16 | 0.44 / -5.02 | 19% / 12% |
| train+val | noise | 23 | 6 | -11.46 / -12.40 | 0% / 2% |
| train+val | occlusion | 47 | 8 | -0.31 / -1.17 | 13% / 22% |
| train+val | reduced_fov | 140 | 33 | -0.09 / -0.00 | 0% / 3% |
| test | ALL | 145 | 32 | 0.27 / -0.27 | 17% / 14% |
| train+val | ALL | 344 | 79 | -1.50 / -3.57 | 6% / 7% |

Same comparison with other columns (ALL corruptions pooled):

| measure | group | case pictures | share >= 2 rows: case / control | mean row error: case / control |
|---|---|---|---|---|
| error_centre | test | 145 | 17% / 14% | 0.27 / -0.27 |
| error_centre | train+val | 344 | 6% / 7% | -1.50 / -3.57 |
| error_sides | test | 145 | 12% / 8% | -0.05 / -0.42 |
| error_sides | train+val | 344 | 7% / 3% | -1.51 / -3.59 |
| error_all | test | 145 | 15% / 13% | 0.34 / -0.20 |
| error_all | train+val | 344 | 6% / 5% | -1.49 / -3.55 |

### Task 3B: lead times per close call (seconds before the minimum clearance)

| | close calls | error warning at all | error warning >= 1 s early | median lead (s) | navigator blocked at all | blocked >= 1 s early | median lead (s) | error warning came before blocked |
|---|---|---|---|---|---|---|---|---|
| low_illumination | 2 | 0 | 0 | - | 1 | 1 | 2.2 | 0 |
| motion_blur | 21 | 3 | 2 | 1.7 | 13 | 8 | 1.8 | 1 |
| defocus_blur | 10 | 1 | 0 | 0.1 | 8 | 4 | 1.8 | 0 |
| occlusion | 21 | 5 | 4 | 4.3 | 16 | 10 | 2.1 | 1 |
| noise | 6 | 0 | 0 | - | 5 | 3 | 7.9 | 0 |
| brightness_contrast | 3 | 0 | 0 | - | 0 | 0 | - | 0 |
| reduced_fov | 61 | 0 | 0 | - | 32 | 15 | 0.8 | 0 |
| clean | 3 | 0 | 0 | - | 0 | 0 | - | 0 |
| **all close calls** | 127 | 9 | 6 | 2.8 | 75 | 41 | 1.8 | 2 |
| collisions only | 31 | 2 | 1 | 4.9 | 18 | 12 | 2.7 | 0 |
| test mazes | 38 | 5 | 4 | 3.5 | 23 | 10 | 0.6 | 2 |
