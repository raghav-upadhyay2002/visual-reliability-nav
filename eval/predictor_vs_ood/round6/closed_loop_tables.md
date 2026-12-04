875 finished runs, 0 crashed (left out; their pairs are missing).

## danger corruptions pooled (reduced_fov, occlusion, motion_blur, severity 5)
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run | looking s | capped s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 150 | 67 | 5 | 78 | 97% | 18 (13) | 0.49 | 1.75 | 83.0 | 0.00 | 0.0 | 0.0 |
| random | 150 | 56 | 8 | 86 | 95% | 21 (17) | 0.45 | 1.76 | 87.1 | 1.50 | 3.7 | 3.7 |
| ood | 150 | 67 | 4 | 79 | 97% | 15 (13) | 0.49 | 1.76 | 83.0 | 0.12 | 0.3 | 0.1 |
| ours | 150 | 61 | 6 | 83 | 96% | 21 (15) | 0.47 | 1.59 | 86.1 | 1.54 | 3.8 | 7.8 |
| slow | 150 | 66 | 3 | 81 | 98% | 18 (16) | 0.47 | 1.76 | 87.3 | 0.00 | 0.0 | 0.0 |

## noise 5 (no-danger check)
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run | looking s | capped s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 25 | 1 | 0 | 24 | 100% | 0 (0) | 0.09 | 1.47 | 118.8 | 0.00 | 0.0 | 0.0 |
| random | 25 | 0 | 0 | 25 | 100% | 0 (0) | 0.07 | 1.41 | 120.0 | 0.12 | 0.3 | 1.3 |
| ood | 25 | 1 | 0 | 24 | 100% | 0 (0) | 0.09 | 1.47 | 118.8 | 0.00 | 0.0 | 0.0 |
| ours | 25 | 0 | 0 | 25 | 100% | 0 (0) | 0.04 | 1.22 | 120.0 | 0.36 | 0.9 | 7.1 |
| slow | 25 | 1 | 0 | 24 | 100% | 0 (0) | 0.07 | 1.42 | 119.9 | 0.00 | 0.0 | 0.0 |

## reduced_fov
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run | looking s | capped s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 50 | 46 | 3 | 1 | 94% | 10 (9) | 0.96 | 2.52 | 40.8 | 0.00 | 0.0 | 0.0 |
| random | 50 | 39 | 5 | 6 | 90% | 12 (12) | 0.89 | 2.65 | 51.6 | 2.14 | 5.3 | 7.9 |
| ood | 50 | 46 | 3 | 1 | 94% | 10 (9) | 0.96 | 2.52 | 40.8 | 0.00 | 0.0 | 0.0 |
| ours | 50 | 43 | 3 | 4 | 94% | 10 (10) | 0.94 | 2.45 | 49.2 | 1.46 | 3.6 | 11.7 |
| slow | 50 | 46 | 0 | 4 | 100% | 11 (10) | 0.96 | 2.59 | 51.5 | 0.00 | 0.0 | 0.0 |

## occlusion
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run | looking s | capped s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 50 | 1 | 2 | 47 | 96% | 6 (2) | 0.03 | 0.13 | 115.9 | 0.00 | 0.0 | 0.0 |
| random | 50 | 1 | 2 | 47 | 96% | 6 (2) | 0.03 | 0.14 | 115.9 | 0.14 | 0.3 | 0.0 |
| ood | 50 | 1 | 1 | 48 | 98% | 3 (2) | 0.03 | 0.14 | 115.9 | 0.36 | 0.9 | 0.3 |
| ours | 50 | 1 | 2 | 47 | 96% | 7 (2) | 0.04 | 0.15 | 116.4 | 0.68 | 1.7 | 1.0 |
| slow | 50 | 1 | 2 | 47 | 96% | 2 (2) | 0.03 | 0.14 | 115.6 | 0.00 | 0.0 | 0.0 |

## motion_blur
| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run | looking s | capped s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 50 | 20 | 0 | 30 | 100% | 2 (2) | 0.48 | 2.62 | 92.3 | 0.00 | 0.0 | 0.0 |
| random | 50 | 16 | 1 | 33 | 98% | 3 (3) | 0.41 | 2.48 | 93.7 | 2.22 | 5.5 | 3.1 |
| ood | 50 | 20 | 0 | 30 | 100% | 2 (2) | 0.48 | 2.62 | 92.3 | 0.00 | 0.0 | 0.0 |
| ours | 50 | 17 | 1 | 32 | 98% | 4 (3) | 0.44 | 2.19 | 92.8 | 2.48 | 6.1 | 10.8 |
| slow | 50 | 19 | 1 | 30 | 98% | 5 (4) | 0.43 | 2.55 | 94.7 | 0.00 | 0.0 | 0.0 |

## paired differences A - B per run: mean [95% over pairs] / [95% over mazes]
| A - B | group | metric | difference |
|---|---|---|---|
| ours - none | danger | close_calls | +0.020 [-0.027, +0.067] / mazes [-0.013, +0.053] (n=150) |
| ours - none | danger | collided | +0.007 [-0.020, +0.040] / mazes [-0.013, +0.027] (n=150) |
| ours - none | danger | success | -0.040 [-0.080, +0.000] / mazes [-0.100, +0.013] (n=150) |
| ours - none | danger | timeout | +0.033 [+0.000, +0.067] / mazes [+0.000, +0.073] (n=150) |
| ours - none | danger | progress | -0.018 [-0.047, +0.009] / mazes [-0.068, +0.025] (n=150) |
| ours - none | danger | run_time_s | +3.141 [+0.828, +5.571] / mazes [+0.265, +6.017] (n=150) |
| ours - none | danger | looks | +1.540 [+1.167, +1.960] / mazes [+0.647, +2.433] (n=150) |
| ours - none | danger | run_time_s, pairs where both succeed | +4.165 [+0.142, +8.347] / mazes [-0.908, +11.046] (n=59) |
| ours - none | noise | close_calls | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - none | noise | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - none | noise | success | -0.040 [-0.120, +0.000] / mazes [-0.120, +0.000] (n=25) |
| ours - none | noise | timeout | +0.040 [+0.000, +0.120] / mazes [+0.000, +0.120] (n=25) |
| ours - none | noise | progress | -0.047 [-0.133, +0.003] / mazes [-0.140, +0.000] (n=25) |
| ours - none | noise | run_time_s | +1.229 [+0.000, +3.686] / mazes [+0.000, +3.686] (n=25) |
| ours - none | noise | looks | +0.360 [+0.080, +0.760] / mazes [+0.000, +1.080] (n=25) |
| ours - none | noise | run_time_s, pairs where both succeed | n/a |
| ours - none | reduced_fov | close_calls | +0.000 [-0.100, +0.100] / mazes [-0.080, +0.100] (n=50) |
| ours - none | reduced_fov | collided | +0.000 [-0.080, +0.080] / mazes [-0.060, +0.060] (n=50) |
| ours - none | reduced_fov | success | -0.060 [-0.160, +0.040] / mazes [-0.180, +0.040] (n=50) |
| ours - none | reduced_fov | timeout | +0.060 [+0.000, +0.140] / mazes [+0.000, +0.180] (n=50) |
| ours - none | reduced_fov | progress | -0.019 [-0.070, +0.034] / mazes [-0.072, +0.031] (n=50) |
| ours - none | reduced_fov | run_time_s | +8.396 [+3.158, +14.262] / mazes [+1.564, +15.227] (n=50) |
| ours - none | reduced_fov | looks | +1.460 [+0.920, +2.060] / mazes [+0.480, +2.960] (n=50) |
| ours - none | reduced_fov | run_time_s, pairs where both succeed | +4.835 [+0.466, +9.428] / mazes [+0.075, +12.000] (n=41) |
| ours - none | occlusion | close_calls | +0.020 [+0.000, +0.060] / mazes [+0.000, +0.060] (n=50) |
| ours - none | occlusion | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - none | occlusion | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - none | occlusion | timeout | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - none | occlusion | progress | +0.007 [-0.006, +0.025] / mazes [-0.004, +0.021] (n=50) |
| ours - none | occlusion | run_time_s | +0.515 [+0.000, +1.544] / mazes [+0.000, +1.544] (n=50) |
| ours - none | occlusion | looks | +0.680 [+0.140, +1.380] / mazes [+0.000, +1.360] (n=50) |
| ours - none | occlusion | run_time_s, pairs where both succeed | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=1) |
| ours - none | motion_blur | close_calls | +0.040 [-0.040, +0.140] / mazes [+0.000, +0.120] (n=50) |
| ours - none | motion_blur | collided | +0.020 [+0.000, +0.060] / mazes [+0.000, +0.060] (n=50) |
| ours - none | motion_blur | success | -0.060 [-0.140, +0.000] / mazes [-0.180, +0.000] (n=50) |
| ours - none | motion_blur | timeout | +0.040 [-0.040, +0.120] / mazes [-0.060, +0.180] (n=50) |
| ours - none | motion_blur | progress | -0.043 [-0.114, +0.018] / mazes [-0.178, +0.050] (n=50) |
| ours - none | motion_blur | run_time_s | +0.512 [-3.596, +4.670] / mazes [-1.478, +2.566] (n=50) |
| ours - none | motion_blur | looks | +2.480 [+1.740, +3.261] / mazes [+0.780, +4.180] (n=50) |
| ours - none | motion_blur | run_time_s, pairs where both succeed | +2.794 [-6.241, +13.821] / mazes [-3.213, +11.374] (n=17) |
| ours - random | danger | close_calls | +0.000 [-0.053, +0.053] / mazes [-0.027, +0.033] (n=150) |
| ours - random | danger | collided | -0.013 [-0.047, +0.020] / mazes [-0.047, +0.013] (n=150) |
| ours - random | danger | success | +0.033 [-0.007, +0.073] / mazes [-0.007, +0.073] (n=150) |
| ours - random | danger | timeout | -0.020 [-0.053, +0.007] / mazes [-0.047, +0.000] (n=150) |
| ours - random | danger | progress | +0.029 [-0.001, +0.060] / mazes [-0.014, +0.068] (n=150) |
| ours - random | danger | run_time_s | -0.947 [-3.825, +1.668] / mazes [-3.501, +1.436] (n=150) |
| ours - random | danger | looks | +0.040 [-0.307, +0.407] / mazes [-0.593, +0.647] (n=150) |
| ours - random | danger | run_time_s, pairs where both succeed | -1.790 [-5.940, +2.412] / mazes [-5.872, +4.474] (n=54) |
| ours - random | noise | close_calls | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - random | noise | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - random | noise | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - random | noise | timeout | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - random | noise | progress | -0.026 [-0.062, -0.001] / mazes [-0.079, +0.000] (n=25) |
| ours - random | noise | run_time_s | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - random | noise | looks | +0.240 [-0.040, +0.600] / mazes [-0.120, +0.840] (n=25) |
| ours - random | noise | run_time_s, pairs where both succeed | n/a |
| ours - random | reduced_fov | close_calls | -0.040 [-0.180, +0.100] / mazes [-0.140, +0.080] (n=50) |
| ours - random | reduced_fov | collided | -0.040 [-0.140, +0.060] / mazes [-0.120, +0.040] (n=50) |
| ours - random | reduced_fov | success | +0.080 [-0.000, +0.180] / mazes [+0.020, +0.140] (n=50) |
| ours - random | reduced_fov | timeout | -0.040 [-0.100, +0.000] / mazes [-0.080, +0.000] (n=50) |
| ours - random | reduced_fov | progress | +0.047 [-0.010, +0.109] / mazes [-0.004, +0.098] (n=50) |
| ours - random | reduced_fov | run_time_s | -2.429 [-9.576, +4.615] / mazes [-9.812, +3.424] (n=50) |
| ours - random | reduced_fov | looks | -0.680 [-1.220, -0.160] / mazes [-1.360, +0.000] (n=50) |
| ours - random | reduced_fov | run_time_s, pairs where both succeed | -3.679 [-8.402, +0.686] / mazes [-8.742, +3.295] (n=38) |
| ours - random | occlusion | close_calls | +0.020 [+0.000, +0.060] / mazes [+0.000, +0.060] (n=50) |
| ours - random | occlusion | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - random | occlusion | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - random | occlusion | timeout | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - random | occlusion | progress | +0.008 [-0.004, +0.026] / mazes [-0.002, +0.022] (n=50) |
| ours - random | occlusion | run_time_s | +0.515 [+0.000, +1.544] / mazes [+0.000, +1.544] (n=50) |
| ours - random | occlusion | looks | +0.540 [+0.040, +1.160] / mazes [-0.100, +1.220] (n=50) |
| ours - random | occlusion | run_time_s, pairs where both succeed | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=1) |
| ours - random | motion_blur | close_calls | +0.020 [-0.060, +0.120] / mazes [+0.000, +0.060] (n=50) |
| ours - random | motion_blur | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - random | motion_blur | success | +0.020 [-0.040, +0.080] / mazes [-0.060, +0.120] (n=50) |
| ours - random | motion_blur | timeout | -0.020 [-0.080, +0.040] / mazes [-0.120, +0.060] (n=50) |
| ours - random | motion_blur | progress | +0.031 [-0.034, +0.100] / mazes [-0.042, +0.114] (n=50) |
| ours - random | motion_blur | run_time_s | -0.928 [-5.412, +3.267] / mazes [-2.592, +0.282] (n=50) |
| ours - random | motion_blur | looks | +0.260 [-0.360, +0.960] / mazes [-0.660, +1.180] (n=50) |
| ours - random | motion_blur | run_time_s, pairs where both succeed | +2.875 [-5.083, +13.872] / mazes [-4.161, +16.948] (n=15) |
| ours - ood | danger | close_calls | +0.040 [-0.020, +0.107] / mazes [-0.013, +0.107] (n=150) |
| ours - ood | danger | collided | +0.013 [-0.020, +0.047] / mazes [-0.013, +0.047] (n=150) |
| ours - ood | danger | success | -0.040 [-0.080, +0.000] / mazes [-0.100, +0.013] (n=150) |
| ours - ood | danger | timeout | +0.027 [-0.007, +0.067] / mazes [+0.000, +0.067] (n=150) |
| ours - ood | danger | progress | -0.018 [-0.047, +0.009] / mazes [-0.068, +0.024] (n=150) |
| ours - ood | danger | run_time_s | +3.114 [+0.819, +5.541] / mazes [+0.265, +5.964] (n=150) |
| ours - ood | danger | looks | +1.420 [+1.020, +1.853] / mazes [+0.620, +2.220] (n=150) |
| ours - ood | danger | run_time_s, pairs where both succeed | +4.119 [+0.097, +8.309] / mazes [-0.908, +11.043] (n=59) |
| ours - ood | noise | close_calls | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - ood | noise | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - ood | noise | success | -0.040 [-0.120, +0.000] / mazes [-0.120, +0.000] (n=25) |
| ours - ood | noise | timeout | +0.040 [+0.000, +0.120] / mazes [+0.000, +0.120] (n=25) |
| ours - ood | noise | progress | -0.047 [-0.133, +0.003] / mazes [-0.140, +0.000] (n=25) |
| ours - ood | noise | run_time_s | +1.229 [+0.000, +3.686] / mazes [+0.000, +3.686] (n=25) |
| ours - ood | noise | looks | +0.360 [+0.080, +0.760] / mazes [+0.000, +1.080] (n=25) |
| ours - ood | noise | run_time_s, pairs where both succeed | n/a |
| ours - ood | reduced_fov | close_calls | +0.000 [-0.100, +0.100] / mazes [-0.080, +0.100] (n=50) |
| ours - ood | reduced_fov | collided | +0.000 [-0.080, +0.080] / mazes [-0.060, +0.060] (n=50) |
| ours - ood | reduced_fov | success | -0.060 [-0.160, +0.040] / mazes [-0.180, +0.040] (n=50) |
| ours - ood | reduced_fov | timeout | +0.060 [+0.000, +0.140] / mazes [+0.000, +0.180] (n=50) |
| ours - ood | reduced_fov | progress | -0.019 [-0.070, +0.034] / mazes [-0.072, +0.031] (n=50) |
| ours - ood | reduced_fov | run_time_s | +8.396 [+3.158, +14.262] / mazes [+1.564, +15.227] (n=50) |
| ours - ood | reduced_fov | looks | +1.460 [+0.920, +2.060] / mazes [+0.480, +2.960] (n=50) |
| ours - ood | reduced_fov | run_time_s, pairs where both succeed | +4.835 [+0.466, +9.428] / mazes [+0.075, +12.000] (n=41) |
| ours - ood | occlusion | close_calls | +0.080 [+0.000, +0.220] / mazes [+0.000, +0.200] (n=50) |
| ours - ood | occlusion | collided | +0.020 [+0.000, +0.060] / mazes [+0.000, +0.060] (n=50) |
| ours - ood | occlusion | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - ood | occlusion | timeout | -0.020 [-0.060, +0.000] / mazes [-0.060, +0.000] (n=50) |
| ours - ood | occlusion | progress | +0.007 [-0.006, +0.025] / mazes [-0.004, +0.022] (n=50) |
| ours - ood | occlusion | run_time_s | +0.435 [-0.187, +1.544] / mazes [-0.238, +1.544] (n=50) |
| ours - ood | occlusion | looks | +0.320 [-0.360, +1.060] / mazes [-0.480, +1.200] (n=50) |
| ours - ood | occlusion | run_time_s, pairs where both succeed | -2.690 [-2.690, -2.690] / mazes [-2.690, -2.690] (n=1) |
| ours - ood | motion_blur | close_calls | +0.040 [-0.040, +0.140] / mazes [+0.000, +0.120] (n=50) |
| ours - ood | motion_blur | collided | +0.020 [+0.000, +0.060] / mazes [+0.000, +0.060] (n=50) |
| ours - ood | motion_blur | success | -0.060 [-0.140, +0.000] / mazes [-0.180, +0.000] (n=50) |
| ours - ood | motion_blur | timeout | +0.040 [-0.040, +0.120] / mazes [-0.060, +0.180] (n=50) |
| ours - ood | motion_blur | progress | -0.043 [-0.114, +0.018] / mazes [-0.178, +0.050] (n=50) |
| ours - ood | motion_blur | run_time_s | +0.512 [-3.596, +4.670] / mazes [-1.478, +2.566] (n=50) |
| ours - ood | motion_blur | looks | +2.480 [+1.740, +3.261] / mazes [+0.780, +4.180] (n=50) |
| ours - ood | motion_blur | run_time_s, pairs where both succeed | +2.794 [-6.241, +13.821] / mazes [-3.213, +11.374] (n=17) |
| ours - slow | danger | close_calls | +0.020 [-0.053, +0.100] / mazes [-0.013, +0.053] (n=150) |
| ours - slow | danger | collided | +0.020 [-0.007, +0.053] / mazes [+0.000, +0.047] (n=150) |
| ours - slow | danger | success | -0.033 [-0.067, +0.000] / mazes [-0.087, +0.000] (n=150) |
| ours - slow | danger | timeout | +0.013 [+0.000, +0.033] / mazes [+0.000, +0.040] (n=150) |
| ours - slow | danger | progress | +0.000 [-0.027, +0.027] / mazes [-0.037, +0.026] (n=150) |
| ours - slow | danger | run_time_s | -1.171 [-3.717, +1.350] / mazes [-5.622, +3.079] (n=150) |
| ours - slow | danger | looks | +1.540 [+1.167, +1.960] / mazes [+0.647, +2.433] (n=150) |
| ours - slow | danger | run_time_s, pairs where both succeed | -2.489 [-7.831, +2.808] / mazes [-10.115, +7.841] (n=60) |
| ours - slow | noise | close_calls | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - slow | noise | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ours - slow | noise | success | -0.040 [-0.120, +0.000] / mazes [-0.120, +0.000] (n=25) |
| ours - slow | noise | timeout | +0.040 [+0.000, +0.120] / mazes [+0.000, +0.120] (n=25) |
| ours - slow | noise | progress | -0.034 [-0.085, +0.001] / mazes [-0.089, -0.000] (n=25) |
| ours - slow | noise | run_time_s | +0.064 [+0.000, +0.192] / mazes [+0.000, +0.192] (n=25) |
| ours - slow | noise | looks | +0.360 [+0.080, +0.760] / mazes [+0.000, +1.080] (n=25) |
| ours - slow | noise | run_time_s, pairs where both succeed | n/a |
| ours - slow | reduced_fov | close_calls | -0.020 [-0.180, +0.140] / mazes [-0.200, +0.160] (n=50) |
| ours - slow | reduced_fov | collided | +0.060 [+0.000, +0.140] / mazes [+0.000, +0.140] (n=50) |
| ours - slow | reduced_fov | success | -0.060 [-0.140, +0.000] / mazes [-0.140, +0.000] (n=50) |
| ours - slow | reduced_fov | timeout | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - slow | reduced_fov | progress | -0.016 [-0.060, +0.029] / mazes [-0.064, +0.030] (n=50) |
| ours - slow | reduced_fov | run_time_s | -2.334 [-6.839, +2.018] / mazes [-9.541, +4.872] (n=50) |
| ours - slow | reduced_fov | looks | +1.460 [+0.920, +2.060] / mazes [+0.480, +2.960] (n=50) |
| ours - slow | reduced_fov | run_time_s, pairs where both succeed | -0.803 [-4.809, +3.630] / mazes [-7.146, +7.209] (n=43) |
| ours - slow | occlusion | close_calls | +0.100 [+0.000, +0.280] / mazes [+0.000, +0.260] (n=50) |
| ours - slow | occlusion | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - slow | occlusion | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - slow | occlusion | timeout | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=50) |
| ours - slow | occlusion | progress | +0.008 [-0.002, +0.024] / mazes [-0.000, +0.019] (n=50) |
| ours - slow | occlusion | run_time_s | +0.731 [-0.100, +2.117] / mazes [+0.000, +1.842] (n=50) |
| ours - slow | occlusion | looks | +0.680 [+0.140, +1.380] / mazes [+0.000, +1.360] (n=50) |
| ours - slow | occlusion | run_time_s, pairs where both succeed | -2.490 [-2.490, -2.490] / mazes [-2.490, -2.490] (n=1) |
| ours - slow | motion_blur | close_calls | -0.020 [-0.100, +0.040] / mazes [-0.060, +0.000] (n=50) |
| ours - slow | motion_blur | collided | +0.000 [-0.060, +0.060] / mazes [+0.000, +0.000] (n=50) |
| ours - slow | motion_blur | success | -0.040 [-0.120, +0.040] / mazes [-0.120, +0.000] (n=50) |
| ours - slow | motion_blur | timeout | +0.040 [+0.000, +0.100] / mazes [+0.000, +0.120] (n=50) |
| ours - slow | motion_blur | progress | +0.010 [-0.057, +0.072] / mazes [-0.066, +0.074] (n=50) |
| ours - slow | motion_blur | run_time_s | -1.908 [-8.036, +3.956] / mazes [-9.774, +3.478] (n=50) |
| ours - slow | motion_blur | looks | +2.480 [+1.740, +3.261] / mazes [+0.780, +4.180] (n=50) |
| ours - slow | motion_blur | run_time_s, pairs where both succeed | -7.020 [-22.997, +9.139] / mazes [-17.241, +10.015] (n=16) |
| ood - none | danger | close_calls | -0.020 [-0.060, +0.000] / mazes [-0.060, +0.000] (n=150) |
| ood - none | danger | collided | -0.007 [-0.020, +0.000] / mazes [-0.020, +0.000] (n=150) |
| ood - none | danger | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=150) |
| ood - none | danger | timeout | +0.007 [+0.000, +0.020] / mazes [+0.000, +0.020] (n=150) |
| ood - none | danger | progress | +0.000 [-0.000, +0.000] / mazes [-0.000, +0.000] (n=150) |
| ood - none | danger | run_time_s | +0.026 [+0.000, +0.071] / mazes [+0.000, +0.079] (n=150) |
| ood - none | danger | looks | +0.120 [+0.020, +0.267] / mazes [+0.013, +0.240] (n=150) |
| ood - none | danger | run_time_s, pairs where both succeed | +0.040 [+0.000, +0.120] / mazes [+0.000, +0.112] (n=67) |
| ood - none | noise | close_calls | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ood - none | noise | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ood - none | noise | success | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ood - none | noise | timeout | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ood - none | noise | progress | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ood - none | noise | run_time_s | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ood - none | noise | looks | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| ood - none | noise | run_time_s, pairs where both succeed | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=1) |
| random - none | danger | close_calls | +0.020 [-0.020, +0.060] / mazes [+0.000, +0.060] (n=150) |
| random - none | danger | collided | +0.020 [-0.007, +0.053] / mazes [+0.000, +0.047] (n=150) |
| random - none | danger | success | -0.073 [-0.120, -0.033] / mazes [-0.140, -0.020] (n=150) |
| random - none | danger | timeout | +0.053 [+0.013, +0.093] / mazes [+0.007, +0.100] (n=150) |
| random - none | danger | progress | -0.047 [-0.082, -0.015] / mazes [-0.099, -0.006] (n=150) |
| random - none | danger | run_time_s | +4.088 [+1.531, +6.906] / mazes [+2.339, +5.788] (n=150) |
| random - none | danger | looks | +1.500 [+1.200, +1.820] / mazes [+0.987, +2.000] (n=150) |
| random - none | danger | run_time_s, pairs where both succeed | +5.954 [+4.013, +7.949] / mazes [+3.438, +9.270] (n=55) |
| random - none | noise | close_calls | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| random - none | noise | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| random - none | noise | success | -0.040 [-0.120, +0.000] / mazes [-0.120, +0.000] (n=25) |
| random - none | noise | timeout | +0.040 [+0.000, +0.120] / mazes [+0.000, +0.120] (n=25) |
| random - none | noise | progress | -0.020 [-0.108, +0.041] / mazes [-0.060, +0.000] (n=25) |
| random - none | noise | run_time_s | +1.229 [+0.000, +3.686] / mazes [+0.000, +3.686] (n=25) |
| random - none | noise | looks | +0.120 [+0.000, +0.240] / mazes [+0.000, +0.280] (n=25) |
| random - none | noise | run_time_s, pairs where both succeed | n/a |
| slow - none | danger | close_calls | +0.000 [-0.080, +0.067] / mazes [-0.053, +0.040] (n=150) |
| slow - none | danger | collided | -0.013 [-0.040, +0.013] / mazes [-0.033, +0.013] (n=150) |
| slow - none | danger | success | -0.007 [-0.047, +0.033] / mazes [-0.053, +0.027] (n=150) |
| slow - none | danger | timeout | +0.020 [-0.007, +0.053] / mazes [+0.000, +0.047] (n=150) |
| slow - none | danger | progress | -0.019 [-0.047, +0.009] / mazes [-0.054, +0.012] (n=150) |
| slow - none | danger | run_time_s | +4.311 [+2.015, +6.915] / mazes [+2.938, +6.113] (n=150) |
| slow - none | danger | looks | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=150) |
| slow - none | danger | run_time_s, pairs where both succeed | +6.544 [+2.417, +10.788] / mazes [+2.890, +9.882] (n=62) |
| slow - none | noise | close_calls | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| slow - none | noise | collided | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| slow - none | noise | success | +0.000 [-0.120, +0.120] / mazes [-0.120, +0.120] (n=25) |
| slow - none | noise | timeout | +0.000 [-0.120, +0.120] / mazes [-0.120, +0.120] (n=25) |
| slow - none | noise | progress | -0.013 [-0.115, +0.067] / mazes [-0.122, +0.083] (n=25) |
| slow - none | noise | run_time_s | +1.165 [-0.192, +3.686] / mazes [-0.192, +3.686] (n=25) |
| slow - none | noise | looks | +0.000 [+0.000, +0.000] / mazes [+0.000, +0.000] (n=25) |
| slow - none | noise | run_time_s, pairs where both succeed | n/a |

## checks
- reduced_fov: looks per run ours 1.46 / random 2.14; capped s ours 11.7 / random 7.9; total run time slow / ours 1.047
- occlusion: looks per run ours 0.68 / random 0.14; capped s ours 1.0 / random 0.0; total run time slow / ours 0.994
- motion_blur: looks per run ours 2.48 / random 2.22; capped s ours 10.8 / random 3.1; total run time slow / ours 1.021
- noise: looks per run ours 0.36 / random 0.12; capped s ours 7.1 / random 1.3; total run time slow / ours 0.999
- 175 of 175 new no-warning runs repeat the round-5 run step for step over the common time (largest position difference 0.00 cm)
- ours, danger runs: warning on in 73 runs, 4 of them without any look; mean share of pictures with a warning on 0.18; close calls warned >= 1 s before their start 7 of 21; close calls with a look in the 5 s before 2
- ood, danger runs: warning on in 26 runs, 20 of them without any look; mean share of pictures with a warning on 0.14; close calls warned >= 1 s before their start 2 of 15; close calls with a look in the 5 s before 0
- random, danger runs: warning on in 123 runs, 37 of them without any look; mean share of pictures with a warning on 0.16; close calls warned >= 1 s before their start 2 of 21; close calls with a look in the 5 s before 1
- ours looks: 240; turned median 42 deg; map gained wall squares in 222 (92%), median new 14, median lost 1
- ood looks: 18; turned median 42 deg; map gained wall squares in 17 (94%), median new 12, median lost 0
- random looks: 228; turned median 42 deg; map gained wall squares in 208 (91%), median new 13, median lost 1

## paired counts, danger corruptions
| ours vs | metric | fewer | same | more |
|---|---|---|---|---|
| none | close_calls | 4 | 140 | 6 |
| none | collided | 2 | 145 | 3 |
| none | success | 8 | 140 | 2 |
| random | close_calls | 8 | 135 | 7 |
| random | collided | 4 | 144 | 2 |
| random | success | 2 | 141 | 7 |
| ood | close_calls | 4 | 139 | 7 |
| ood | collided | 2 | 144 | 4 |
| ood | success | 8 | 140 | 2 |
| slow | close_calls | 8 | 133 | 9 |
| slow | collided | 1 | 145 | 4 |
| slow | success | 6 | 143 | 1 |

## what each warning method did
| corruption | condition | runs with a warning on | share of pictures on | on from the first 3 pictures | looks | capped s (total) |
|---|---|---|---|---|---|---|
| reduced_fov | ours | 34 of 50 | 0.275 | 16 | 73 | 587 |
| reduced_fov | ood | 0 of 50 | 0.000 | 0 | 0 | 0 |
| reduced_fov | random | 45 of 50 | 0.294 | 4 | 107 | 397 |
| occlusion | ours | 6 of 50 | 0.067 | 5 | 34 | 51 |
| occlusion | ood | 26 of 50 | 0.416 | 22 | 18 | 14 |
| occlusion | random | 31 of 50 | 0.048 | 1 | 7 | 1 |
| motion_blur | ours | 33 of 50 | 0.198 | 10 | 124 | 539 |
| motion_blur | ood | 0 of 50 | 0.000 | 0 | 0 | 0 |
| motion_blur | random | 47 of 50 | 0.143 | 3 | 111 | 156 |
| noise | ours | 4 of 25 | 0.112 | 2 | 9 | 177 |
| noise | ood | 0 of 25 | 0.000 | 0 | 0 | 0 |
| noise | random | 10 of 25 | 0.043 | 0 | 3 | 32 |

## close calls of the ours runs
| corruption | close calls | warned >= 1 s before the start | chance level | warned, a look in the 5 s before | warned, only the speed cap | look going on at the start |
|---|---|---|---|---|---|---|
| reduced_fov | 10 | 3 | 36% | 0 | 3 | 0 |
| occlusion | 7 | 2 | 6% | 0 | 2 | 0 |
| motion_blur | 4 | 2 | 23% | 2 | 0 | 0 |
| noise | 0 | 0 | 11% | 0 | 0 | 0 |
| danger | 21 | 7 | 18% | 2 | 5 | 0 |
