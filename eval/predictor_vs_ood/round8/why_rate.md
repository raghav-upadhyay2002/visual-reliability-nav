# Round 8, step 1: ours' frozen threshold on different recordings (same counting everywhere)

False warning: a warning at the start and every 2 s while the alarm is on, not followed by a collision within 2 s; per run minute.
Near = the true centre-to-wall distance is below 10 cm (evaluation only).

| recordings | runs | run min | time driving | time near a wall | false warnings per run min | ... near a wall (per near min) | ... elsewhere | starts per driving min | alarm on |
|---|---|---|---|---|---|---|---|---|---|
| old recordings the threshold was chosen on (validation, every corruption and severity) | 3600 | 5978 | 49% | 5% | 0.95 | 0.92 | 0.95 | 0.93 | 3% |
| same, only the 3 danger corruptions at severity 5 | 300 | 677 | 40% | 5% | 1.82 | 3.26 | 1.75 | 1.93 | 6% |
| old recordings, test mazes, 3 danger corruptions at severity 5 | 75 | 186 | 40% | 8% | 3.65 | 3.76 | 3.64 | 3.22 | 12% |
| new runs, train/val mazes, corner starts (round-8 calibration) | 225 | 294 | 45% | 14% | 2.45 | 1.38 | 2.62 | 1.07 | 8% |
| round-6 runs without warnings, test mazes, fixed starts | 75 | 111 | 48% | 9% | 4.23 | 4.96 | 4.16 | 3.14 | 14% |
| round-6 runs without warnings, test mazes, corner starts | 75 | 97 | 40% | 20% | 3.19 | 3.67 | 3.06 | 2.95 | 10% |
| round-6 runs without warnings, test mazes, all starts | 150 | 208 | 44% | 14% | 3.74 | 4.09 | 3.69 | 3.06 | 12% |
| round-6 ours, live, with the response | 150 | 216 | 47% | 14% | 5.16 | 3.95 | 5.35 | 2.73 | 17% |

## the new (round-6 / round-8) runs by corruption: false warnings per run min, frozen threshold

| recordings | reduced_fov | occlusion | motion_blur |
|---|---|---|---|
| train/val mazes, corner starts | 4.69 | 1.86 | 2.16 |
| test mazes, fixed starts | 6.73 | 2.09 | 5.44 |
| test mazes, corner starts | 8.30 | 0.41 | 5.12 |
