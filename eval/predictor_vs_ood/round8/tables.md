# Round 8: the same response for every warning method (ORACLE = diagnostic, warnings from the simulator truth)

random runs: `random_x1.25`.

## three danger corruptions pooled
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 150 | 67 | 5 | 78 | 97% | 18 (13) | 0.49 | 1.75 | 83.0 | 0.00 | 0.0 | 0.0 |
| ours | 150 | 62 | 2 | 86 | 99% | 14 (9) | 0.47 | 1.55 | 89.2 | 2.44 | 9.0 | 5.5 |
| random | 150 | 59 | 3 | 88 | 98% | 15 (12) | 0.44 | 1.68 | 90.2 | 2.58 | 9.6 | 4.2 |
| OOD-KL | 150 | 67 | 4 | 79 | 97% | 13 (12) | 0.49 | 1.75 | 83.0 | 1.75 | 5.9 | 0.1 |
| ORACLE (diagnostic) | 150 | 66 | 1 | 83 | 99% | 2 (2) | 0.48 | 1.87 | 85.1 | 1.11 | 3.8 | 0.2 |

## reduced_fov
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 50 | 46 | 3 | 1 | 94% | 10 (9) | 0.96 | 2.52 | 40.8 | 0.00 | 0.0 | 0.0 |
| ours | 50 | 43 | 0 | 7 | 100% | 4 (4) | 0.94 | 2.36 | 58.5 | 5.68 | 13.9 | 10.9 |
| random | 50 | 42 | 1 | 7 | 98% | 8 (8) | 0.90 | 2.47 | 58.1 | 5.82 | 14.1 | 8.1 |
| OOD-KL | 50 | 46 | 3 | 1 | 94% | 10 (9) | 0.96 | 2.52 | 40.8 | 0.00 | 0.0 | 0.0 |
| ORACLE (diagnostic) | 50 | 49 | 0 | 1 | 100% | 1 (1) | 0.99 | 2.56 | 44.0 | 2.10 | 3.8 | 0.5 |

## occlusion
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 50 | 1 | 2 | 47 | 96% | 6 (2) | 0.03 | 0.13 | 115.9 | 0.00 | 0.0 | 0.0 |
| ours | 50 | 1 | 2 | 47 | 96% | 8 (3) | 0.03 | 0.13 | 116.0 | 0.23 | 1.1 | 0.1 |
| random | 50 | 1 | 2 | 47 | 96% | 4 (2) | 0.03 | 0.13 | 114.5 | 0.25 | 1.2 | 0.0 |
| OOD-KL | 50 | 1 | 1 | 48 | 98% | 1 (1) | 0.03 | 0.13 | 116.0 | 3.77 | 17.7 | 0.2 |
| ORACLE (diagnostic) | 50 | 1 | 1 | 48 | 98% | 1 (1) | 0.04 | 0.14 | 116.1 | 0.32 | 1.5 | 0.1 |

## motion_blur
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 50 | 20 | 0 | 30 | 100% | 2 (2) | 0.48 | 2.62 | 92.3 | 0.00 | 0.0 | 0.0 |
| ours | 50 | 18 | 0 | 32 | 100% | 2 (2) | 0.44 | 2.15 | 92.9 | 3.15 | 12.0 | 5.6 |
| random | 50 | 16 | 0 | 34 | 100% | 3 (2) | 0.40 | 2.43 | 98.0 | 3.37 | 13.5 | 4.6 |
| OOD-KL | 50 | 20 | 0 | 30 | 100% | 2 (2) | 0.48 | 2.62 | 92.3 | 0.00 | 0.0 | 0.0 |
| ORACLE (diagnostic) | 50 | 16 | 0 | 34 | 100% | 0 (0) | 0.41 | 2.91 | 95.2 | 1.60 | 6.2 | 0.2 |

## paired by start, three danger corruptions: mean difference per run [95% over pairs] / [95% over mazes]
| comparison | metric | difference | pairs with fewer / same / more |
|---|---|---|---|
| ours - no warning | close_calls | -0.027 [-0.073, +0.020] / mazes [-0.080, +0.013] (n=150) | 6 / 142 / 2 |
| ours - no warning | collided | -0.020 [-0.047, +0.000] / mazes [-0.033, -0.007] (n=150) | 3 / 147 / 0 |
| ours - no warning | success | -0.033 [-0.073, +0.000] / mazes [-0.120, +0.027] (n=150) | 7 / 141 / 2 |
| ours - no warning | timeout | +0.053 [+0.013, +0.093] / mazes [-0.013, +0.147] (n=150) | 1 / 140 / 9 |
| ours - no warning | progress | -0.022 [-0.053, +0.005] / mazes [-0.094, +0.027] (n=150) | 13 / 125 / 12 |
| ours - no warning | path_m | -0.207 [-0.343, -0.085] / mazes [-0.401, -0.049] (n=150) | 42 / 88 / 20 |
| ours - no warning | run_time_s | +6.173 [+3.595, +9.102] / mazes [+0.540, +12.717] (n=150) | 3 / 110 / 37 |
| ours - no warning | run_time_s, pairs where both succeed | +7.098 [+4.216, +10.396] / mazes [+1.011, +20.751] (n=60) | |
| ours - random | close_calls | -0.007 [-0.067, +0.053] / mazes [-0.053, +0.027] (n=150) | 7 / 138 / 5 |
| ours - random | collided | -0.007 [-0.020, +0.000] / mazes [-0.020, +0.000] (n=150) | 1 / 149 / 0 |
| ours - random | success | +0.020 [-0.027, +0.067] / mazes [-0.067, +0.133] (n=150) | 5 / 137 / 8 |
| ours - random | timeout | -0.013 [-0.060, +0.033] / mazes [-0.133, +0.087] (n=150) | 8 / 136 / 6 |
| ours - random | progress | +0.028 [-0.009, +0.067] / mazes [-0.038, +0.111] (n=150) | 15 / 113 / 22 |
| ours - random | path_m | -0.130 [-0.276, +0.007] / mazes [-0.398, +0.102] (n=150) | 61 / 50 / 39 |
| ours - random | run_time_s | -1.046 [-4.341, +2.262] / mazes [-8.440, +7.301] (n=150) | 42 / 85 / 23 |
| ours - random | run_time_s, pairs where both succeed | -4.225 [-9.369, +0.873] / mazes [-12.106, +9.330] (n=54) | |
| ours - OOD-KL | close_calls | +0.007 [-0.067, +0.093] / mazes [-0.073, +0.093] (n=150) | 6 / 141 / 3 |
| ours - OOD-KL | collided | -0.013 [-0.040, +0.013] / mazes [-0.033, +0.013] (n=150) | 3 / 146 / 1 |
| ours - OOD-KL | success | -0.033 [-0.073, +0.000] / mazes [-0.120, +0.027] (n=150) | 7 / 141 / 2 |
| ours - OOD-KL | timeout | +0.047 [+0.007, +0.093] / mazes [-0.027, +0.140] (n=150) | 2 / 139 / 9 |
| ours - OOD-KL | progress | -0.022 [-0.054, +0.005] / mazes [-0.095, +0.026] (n=150) | 16 / 120 / 14 |
| ours - OOD-KL | path_m | -0.206 [-0.342, -0.084] / mazes [-0.399, -0.046] (n=150) | 47 / 68 / 35 |
| ours - OOD-KL | run_time_s | +6.130 [+3.561, +9.044] / mazes [+0.454, +12.674] (n=150) | 5 / 108 / 37 |
| ours - OOD-KL | run_time_s, pairs where both succeed | +7.011 [+4.129, +10.314] / mazes [+0.887, +20.751] (n=60) | |
| OOD-KL - no warning | close_calls | -0.033 [-0.100, +0.000] / mazes [-0.100, +0.000] (n=150) | 1 / 149 / 0 |
| OOD-KL - no warning | collided | -0.007 [-0.020, +0.000] / mazes [-0.020, +0.000] (n=150) | 1 / 149 / 0 |
| OOD-KL - no warning | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=150) | 0 / 150 / 0 |
| OOD-KL - no warning | timeout | +0.007 [+0.000, +0.020] / mazes [+0.000, +0.020] (n=150) | 0 / 149 / 1 |
| OOD-KL - no warning | progress | +0.000 [+0.000, +0.001] / mazes [+0.000, +0.000] (n=150) | 2 / 144 / 4 |
| OOD-KL - no warning | path_m | -0.001 [-0.004, +0.001] / mazes [-0.004, +0.002] (n=150) | 16 / 128 / 6 |
| OOD-KL - no warning | run_time_s | +0.043 [+0.000, +0.129] / mazes [+0.000, +0.129] (n=150) | 0 / 148 / 2 |
| OOD-KL - no warning | run_time_s, pairs where both succeed | +0.077 [+0.000, +0.232] / mazes [+0.000, +0.216] (n=67) | |
| random - no warning | close_calls | -0.020 [-0.073, +0.033] / mazes [-0.047, +0.013] (n=150) | 7 / 139 / 4 |
| random - no warning | collided | -0.013 [-0.033, +0.000] / mazes [-0.027, +0.000] (n=150) | 2 / 148 / 0 |
| random - no warning | success | -0.053 [-0.107, -0.007] / mazes [-0.140, +0.013] (n=150) | 11 / 136 / 3 |
| random - no warning | timeout | +0.067 [+0.027, +0.113] / mazes [+0.007, +0.140] (n=150) | 1 / 138 / 11 |
| random - no warning | progress | -0.050 [-0.085, -0.018] / mazes [-0.126, +0.011] (n=150) | 20 / 117 / 13 |
| random - no warning | path_m | -0.077 [-0.219, +0.067] / mazes [-0.218, +0.054] (n=150) | 54 / 53 / 43 |
| random - no warning | run_time_s | +7.218 [+4.497, +10.079] / mazes [+5.273, +9.389] (n=150) | 4 / 84 / 62 |
| random - no warning | run_time_s, pairs where both succeed | +12.189 [+8.761, +16.002] / mazes [+10.081, +15.621] (n=56) | |
| ORACLE (diagnostic) - no warning | close_calls | -0.107 [-0.200, -0.040] / mazes [-0.193, -0.033] (n=150) | 12 / 137 / 1 |
| ORACLE (diagnostic) - no warning | collided | -0.027 [-0.053, -0.007] / mazes [-0.033, -0.013] (n=150) | 4 / 146 / 0 |
| ORACLE (diagnostic) - no warning | success | -0.007 [-0.053, +0.033] / mazes [-0.040, +0.027] (n=150) | 6 / 139 / 5 |
| ORACLE (diagnostic) - no warning | timeout | +0.033 [-0.007, +0.073] / mazes [+0.000, +0.073] (n=150) | 2 / 141 / 7 |
| ORACLE (diagnostic) - no warning | progress | -0.013 [-0.042, +0.014] / mazes [-0.045, +0.018] (n=150) | 14 / 124 / 12 |
| ORACLE (diagnostic) - no warning | path_m | +0.119 [-0.024, +0.280] / mazes [+0.005, +0.324] (n=150) | 35 / 86 / 29 |
| ORACLE (diagnostic) - no warning | run_time_s | +2.085 [+0.253, +4.216] / mazes [+1.225, +2.881] (n=150) | 12 / 105 / 33 |
| ORACLE (diagnostic) - no warning | run_time_s, pairs where both succeed | +0.719 [-2.227, +3.492] / mazes [-2.039, +3.294] (n=61) | |

## share of the ORACLE's close-call reduction
| runs | method | close calls: no warning / method / ORACLE | share of the ORACLE's reduction [95% over mazes] | draws left out |
|---|---|---|---|---|
| three danger corruptions | ours | 18 / 14 / 2 | +0.25 [-0.20, +0.85] | 3 |
| three danger corruptions | OOD-KL | 18 / 13 / 2 | +0.31 [+0.00, +0.59] | 3 |
| three danger corruptions | random | 18 / 15 / 2 | +0.19 [-0.19, +0.50] | 3 |
| three danger corruptions | ours minus OOD-KL | | -0.06 [-0.70, +0.85] | |
| three danger corruptions | ours minus random | | +0.06 [-0.27, +0.67] | |
| reduced_fov | ours | 10 / 4 / 1 | +0.67 [+0.20, +1.00] | 3 |
| reduced_fov | OOD-KL | 10 / 10 / 1 | +0.00 [+0.00, +0.00] | 3 |
| reduced_fov | random | 10 / 8 / 1 | +0.22 [-0.67, +0.56] | 3 |
| reduced_fov | ours minus OOD-KL | | +0.67 [+0.20, +1.00] | |
| reduced_fov | ours minus random | | +0.44 [-0.27, +1.33] | |
| occlusion | ours | 6 / 8 / 1 | -0.40 [-1.20, +0.00] | 1282 |
| occlusion | OOD-KL | 6 / 1 / 1 | +1.00 [+1.00, +1.00] | 1282 |
| occlusion | random | 6 / 4 / 1 | +0.40 [+0.40, +0.40] | 1282 |
| occlusion | ours minus OOD-KL | | -1.40 [-2.20, -1.00] | |
| occlusion | ours minus random | | -0.80 [-1.60, -0.40] | |
| motion_blur | ours | 2 / 2 / 0 | +0.00 [+0.00, +0.00] | 1282 |
| motion_blur | OOD-KL | 2 / 2 / 0 | +0.00 [+0.00, +0.00] | 1282 |
| motion_blur | random | 2 / 3 / 0 | -0.50 [-0.50, -0.50] | 1282 |
| motion_blur | ours minus OOD-KL | | +0.00 [+0.00, +0.00] | |
| motion_blur | ours minus random | | +0.50 [+0.50, +0.50] | |

## random against ours: time cost (matched = both within 20%, three corruptions pooled)
| runs | looks per run minute: ours / random | capped s per run: ours / random | looking s per run: ours / random | alarm on: ours / random |
|---|---|---|---|---|
| pooled | 2.44 / 2.58 (+6%) | 5.52 / 4.24 (-23%) | 9.0 / 9.6 | 19% / 17% |
| reduced_fov | 5.68 / 5.82 (+3%) | 10.88 / 8.13 (-25%) | 13.9 / 14.1 | 45% / 42% |
| occlusion | 0.23 / 0.25 (+11%) | 0.10 / 0.04 (-56%) | 1.1 / 1.2 | 2% / 2% |
| motion_blur | 3.15 / 3.37 (+7%) | 5.58 / 4.56 (-18%) | 12.0 / 13.5 | 23% / 21% |

## ours in the loop by test maze (three corruptions, 30 runs each): did the calibrated threshold carry over?
| maze | warnings started per driving minute (target 1.5) | alarm on | looks per run minute | close calls: no warning / ours / ORACLE | success: no warning / ours |
|---|---|---|---|---|---|
| 01 | 3.00 | 8% | 1.90 | 3 / 2 / 0 | 9 / 10 |
| 02 | 0.95 | 2% | 0.50 | 8 / 8 / 0 | 17 / 18 |
| 03 | 3.88 | 17% | 2.19 | 6 / 2 / 2 | 9 / 8 |
| 04 | 0.00 | 0% | 0.00 | 0 / 0 / 0 | 20 / 20 |
| 05 | 2.89 | 54% | 6.03 | 1 / 2 / 0 | 12 / 6 |
| all | 2.33 | 19% | 2.44 | 18 / 14 / 2 | 67 / 62 |

## checks
- OOD-KL in round 6, reduced_fov and motion_blur, 100 runs: pictures with the alarm on 0; largest position difference to the no-warning run 0.000 cm
- round-8 runs identical to the no-warning run up to the first warning: largest difference 0.000 cm over 350 runs
- looks: 1488; started with the latest warning off: 0; shortest time between two looks 3.01 s
- ours runs whose threshold is not the one in thresholds_closed_loop.json: 0
