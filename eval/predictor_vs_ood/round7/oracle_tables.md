# Round 7, part 2: ORACLE DIAGNOSTIC (warnings from the simulator truth) against no warning

150 oracle runs, 150 no-warning runs of round 6.

## three danger corruptions pooled
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run | time warned |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 150 | 67 | 5 | 78 | 97% | 18 (13) | 0.49 | 1.75 | 83.0 | 0.00 | 0.0 | 0.0 | - |
| ORACLE (diagnostic) | 150 | 66 | 1 | 83 | 99% | 2 (2) | 0.48 | 1.87 | 85.1 | 1.11 | 3.8 | 0.2 | 5% |

## reduced_fov
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run | time warned |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 50 | 46 | 3 | 1 | 94% | 10 (9) | 0.96 | 2.52 | 40.8 | 0.00 | 0.0 | 0.0 | - |
| ORACLE (diagnostic) | 50 | 49 | 0 | 1 | 100% | 1 (1) | 0.99 | 2.56 | 44.0 | 2.10 | 3.8 | 0.5 | 5% |

## occlusion
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run | time warned |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 50 | 1 | 2 | 47 | 96% | 6 (2) | 0.03 | 0.13 | 115.9 | 0.00 | 0.0 | 0.0 | - |
| ORACLE (diagnostic) | 50 | 1 | 1 | 48 | 98% | 1 (1) | 0.04 | 0.14 | 116.1 | 0.32 | 1.5 | 0.1 | 4% |

## motion_blur
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run | time warned |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 50 | 20 | 0 | 30 | 100% | 2 (2) | 0.48 | 2.62 | 92.3 | 0.00 | 0.0 | 0.0 | - |
| ORACLE (diagnostic) | 50 | 16 | 0 | 34 | 100% | 0 (0) | 0.41 | 2.91 | 95.2 | 1.60 | 6.2 | 0.2 | 7% |

## paired by start: ORACLE minus no warning, per run: mean [95% over pairs] / [95% over mazes]
| group | metric | difference | pairs with fewer / same / more |
|---|---|---|---|
| pooled | close_calls | -0.107 [-0.200, -0.040] / mazes [-0.193, -0.033] (n=150) | 12 / 137 / 1 |
| pooled | collided | -0.027 [-0.053, -0.007] / mazes [-0.033, -0.013] (n=150) | 4 / 146 / 0 |
| pooled | success | -0.007 [-0.053, +0.033] / mazes [-0.040, +0.027] (n=150) | 6 / 139 / 5 |
| pooled | timeout | +0.033 [-0.007, +0.073] / mazes [+0.000, +0.073] (n=150) | 2 / 141 / 7 |
| pooled | progress | -0.013 [-0.042, +0.014] / mazes [-0.045, +0.018] (n=150) | 14 / 124 / 12 |
| pooled | path_m | +0.119 [-0.024, +0.280] / mazes [+0.005, +0.324] (n=150) | 35 / 86 / 29 |
| pooled | run_time_s | +2.085 [+0.253, +4.216] / mazes [+1.225, +2.881] (n=150) | 12 / 105 / 33 |
| pooled | run_time_s, pairs where both succeed | +0.719 [-2.227, +3.492] / mazes [-2.039, +3.294] (n=61) | |
| reduced_fov | close_calls | -0.180 [-0.320, -0.060] / mazes [-0.300, -0.060] (n=50) | 9 / 40 / 1 |
| reduced_fov | collided | -0.060 [-0.140, +0.000] / mazes [-0.100, -0.020] (n=50) | 3 / 47 / 0 |
| reduced_fov | success | +0.060 [-0.020, +0.140] / mazes [+0.020, +0.100] (n=50) | 1 / 45 / 4 |
| reduced_fov | timeout | +0.000 [-0.060, +0.060] / mazes [+0.000, +0.000] (n=50) | 1 / 48 / 1 |
| reduced_fov | progress | +0.035 [-0.003, +0.080] / mazes [+0.011, +0.057] (n=50) | 1 / 45 / 4 |
| reduced_fov | path_m | +0.049 [-0.200, +0.315] / mazes [-0.226, +0.346] (n=50) | 15 / 20 / 15 |
| reduced_fov | run_time_s | +3.187 [-0.623, +7.311] / mazes [-1.860, +7.492] (n=50) | 7 / 20 / 23 |
| reduced_fov | run_time_s, pairs where both succeed | +2.019 [-1.285, +5.475] / mazes [-1.642, +5.646] (n=45) | |
| occlusion | close_calls | -0.100 [-0.300, +0.000] / mazes [-0.300, +0.000] (n=50) | 1 / 49 / 0 |
| occlusion | collided | -0.020 [-0.060, +0.000] / mazes [-0.060, +0.000] (n=50) | 1 / 49 / 0 |
| occlusion | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) | 0 / 50 / 0 |
| occlusion | timeout | +0.020 [+0.000, +0.060] / mazes [+0.000, +0.060] (n=50) | 0 / 49 / 1 |
| occlusion | progress | +0.002 [+0.000, +0.006] / mazes [+0.000, +0.006] (n=50) | 0 / 47 / 3 |
| occlusion | path_m | +0.014 [-0.002, +0.044] / mazes [-0.002, +0.044] (n=50) | 2 / 46 / 2 |
| occlusion | run_time_s | +0.196 [+0.000, +0.562] / mazes [+0.000, +0.511] (n=50) | 0 / 48 / 2 |
| occlusion | run_time_s, pairs where both succeed | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=1) | |
| motion_blur | close_calls | -0.040 [-0.100, +0.000] / mazes [-0.120, +0.000] (n=50) | 2 / 48 / 0 |
| motion_blur | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) | 0 / 50 / 0 |
| motion_blur | success | -0.080 [-0.180, +0.000] / mazes [-0.160, +0.000] (n=50) | 5 / 44 / 1 |
| motion_blur | timeout | +0.080 [+0.000, +0.180] / mazes [+0.000, +0.160] (n=50) | 1 / 44 / 5 |
| motion_blur | progress | -0.077 [-0.151, -0.015] / mazes [-0.176, +0.008] (n=50) | 13 / 32 / 5 |
| motion_blur | path_m | +0.295 [-0.045, +0.685] / mazes [-0.013, +0.705] (n=50) | 18 / 20 / 12 |
| motion_blur | run_time_s | +2.872 [-1.216, +7.934] / mazes [-0.656, +8.905] (n=50) | 5 / 37 / 8 |
| motion_blur | run_time_s, pairs where both succeed | -3.133 [-9.485, +0.909] / mazes [-40.450, +0.921] (n=15) | |

## check: oracle runs against the no-warning runs up to the first warning: largest position difference 0.000 cm over 150 runs

## close calls left in the ORACLE runs: 2
- warning already on when it got within 6 cm: 2 of 2; on for at least 1 s: 2; median time on 3.39 s
- during a look: 0; a look had started in the 5 s before: 2

| corruption | maze, start | start s | min cm | warning on for s | s since last look started | navigator state in the 2 s before |
|---|---|---|---|---|---|---|
| reduced_fov | 03 start2 | 31.6 | 4.8 | 4.22 | 4.2 | explore |
| occlusion | 03 start2 | 11.2 | 4.0 collision | 2.56 | 4.4 | explore |
