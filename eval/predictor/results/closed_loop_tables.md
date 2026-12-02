873 finished runs; 2 crashed runs left out (their pairs are missing below).

## danger corruptions pooled (reduced_fov 5, occlusion 5, motion_blur 5)

| condition | name | runs | close_calls | runs_with_close_call | collisions | successes | timeouts | run_time_s | progress | path_m | stops_per_run | stopped_s_per_run | close_calls_per_run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | No warning | 150 | 15 | 13 | 4 | 60 | 86 | 66.404 | 0.471 | 1.554 | 0.0 | 0.0 | 0.1 |
| random | Random warnings (same stop rate as ours) | 150 | 15 | 15 | 5 | 63 | 82 | 69.732 | 0.463 | 1.498 | 7.387 | 7.544 | 0.1 |
| ood | OOD-KL warnings | 149 | 15 | 13 | 5 | 60 | 84 | 66.239 | 0.474 | 1.563 | 6.369 | 6.522 | 0.101 |
| ours | Ours (picture + signals) | 150 | 17 | 12 | 3 | 55 | 92 | 70.388 | 0.425 | 1.459 | 6.813 | 6.969 | 0.113 |
| slow | Always slow (same run time as ours) | 150 | 17 | 15 | 5 | 59 | 86 | 68.922 | 0.447 | 1.474 | 0.0 | 0.0 | 0.113 |

## noise 5 (no-danger check)

| condition | name | runs | close_calls | runs_with_close_call | collisions | successes | timeouts | run_time_s | progress | path_m | stops_per_run | stopped_s_per_run | close_calls_per_run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | No warning | 25 | 0 | 0 | 0 | 1 | 24 | 90.019 | 0.08 | 1.162 | 0.0 | 0.0 | 0.0 |
| random | Random warnings (same stop rate as ours) | 25 | 0 | 0 | 0 | 1 | 24 | 89.666 | 0.089 | 1.105 | 5.48 | 5.581 | 0.0 |
| ood | OOD-KL warnings | 25 | 0 | 0 | 0 | 1 | 24 | 90.019 | 0.08 | 1.162 | 0.0 | 0.0 | 0.0 |
| ours | Ours (picture + signals) | 24 | 0 | 0 | 0 | 0 | 24 | 90.05 | 0.038 | 0.847 | 5.25 | 5.376 | 0.0 |
| slow | Always slow (same run time as ours) | 25 | 0 | 0 | 0 | 0 | 25 | 90.05 | 0.048 | 1.086 | 0.0 | 0.0 | 0.0 |

## danger corruptions, per corruption

| corruption | condition | runs | close_calls | runs_with_close_call | collisions | successes | timeouts | run_time_s | progress | path_m | stops_per_run | stopped_s_per_run | close_calls_per_run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| motion_blur | none | 50 | 2 | 2 | 0 | 16 | 34 | 72.84 | 0.435 | 2.129 | 0.0 | 0.0 | 0.04 |
| motion_blur | ood | 50 | 2 | 2 | 0 | 16 | 34 | 72.84 | 0.435 | 2.129 | 0.0 | 0.0 | 0.04 |
| motion_blur | ours | 50 | 2 | 2 | 0 | 14 | 36 | 73.796 | 0.383 | 1.835 | 8.52 | 8.717 | 0.04 |
| motion_blur | random | 50 | 4 | 4 | 0 | 19 | 31 | 74.615 | 0.451 | 2.035 | 9.48 | 9.656 | 0.08 |
| motion_blur | slow | 50 | 2 | 2 | 0 | 17 | 33 | 73.456 | 0.42 | 1.996 | 0.0 | 0.0 | 0.04 |
| occlusion | none | 50 | 3 | 2 | 1 | 1 | 48 | 87.133 | 0.032 | 0.112 | 0.0 | 0.0 | 0.06 |
| occlusion | ood | 49 | 3 | 2 | 2 | 1 | 46 | 87.052 | 0.033 | 0.109 | 19.367 | 19.832 | 0.061 |
| occlusion | ours | 50 | 6 | 2 | 1 | 1 | 48 | 88.619 | 0.033 | 0.119 | 2.48 | 2.524 | 0.12 |
| occlusion | random | 50 | 2 | 2 | 2 | 1 | 47 | 85.965 | 0.029 | 0.111 | 2.28 | 2.33 | 0.04 |
| occlusion | slow | 50 | 4 | 2 | 0 | 2 | 48 | 87.774 | 0.042 | 0.133 | 0.0 | 0.0 | 0.08 |
| reduced_fov | none | 50 | 10 | 9 | 3 | 43 | 4 | 39.24 | 0.945 | 2.421 | 0.0 | 0.0 | 0.2 |
| reduced_fov | ood | 50 | 10 | 9 | 3 | 43 | 4 | 39.24 | 0.945 | 2.421 | 0.0 | 0.0 | 0.2 |
| reduced_fov | ours | 50 | 9 | 8 | 2 | 40 | 8 | 48.75 | 0.859 | 2.422 | 9.44 | 9.667 | 0.18 |
| reduced_fov | random | 50 | 9 | 9 | 3 | 43 | 4 | 48.615 | 0.909 | 2.349 | 10.4 | 10.647 | 0.18 |
| reduced_fov | slow | 50 | 11 | 11 | 5 | 40 | 5 | 45.536 | 0.879 | 2.292 | 0.0 | 0.0 | 0.22 |

## paired differences (same maze, start and corruption)

| comparison (A minus B) | group | metric | mean difference per run [95% over pairs] | pairs |
|---|---|---|---|---|
| ours - none | danger | close_calls | +0.01 [-0.03, +0.07] | 150 |
| ours - none | danger | collided_run | -0.01 [-0.02, +0.00] | 150 |
| ours - none | danger | success_run | -0.03 [-0.07, +0.00] | 150 |
| ours - none | danger | sim_time_s | +3.98 [+2.04, +6.08] | 150 |
| ours - none | danger | stops | +6.81 [+5.07, +8.73] | 150 |
| ours - none | noise | close_calls | +0.00 [+0.00, +0.00] | 24 |
| ours - none | noise | collided_run | +0.00 [+0.00, +0.00] | 24 |
| ours - none | noise | success_run | -0.04 [-0.12, +0.00] | 24 |
| ours - none | noise | sim_time_s | +0.03 [+0.00, +0.10] | 24 |
| ours - none | noise | stops | +5.25 [+0.04, +10.71] | 24 |
| ours - none | reduced_fov | close_calls | -0.02 [-0.12, +0.06] | 50 |
| ours - none | reduced_fov | collided_run | -0.02 [-0.06, +0.00] | 50 |
| ours - none | reduced_fov | success_run | -0.06 [-0.14, +0.02] | 50 |
| ours - none | reduced_fov | sim_time_s | +9.51 [+5.75, +13.79] | 50 |
| ours - none | reduced_fov | stops | +9.44 [+6.20, +12.76] | 50 |
| ours - none | occlusion | close_calls | +0.06 [+0.00, +0.18] | 50 |
| ours - none | occlusion | collided_run | +0.00 [+0.00, +0.00] | 50 |
| ours - none | occlusion | success_run | +0.00 [+0.00, +0.00] | 50 |
| ours - none | occlusion | sim_time_s | +1.49 [+0.00, +4.46] | 50 |
| ours - none | occlusion | stops | +2.48 [+0.54, +5.16] | 50 |
| ours - none | motion_blur | close_calls | +0.00 [-0.06, +0.06] | 50 |
| ours - none | motion_blur | collided_run | +0.00 [+0.00, +0.00] | 50 |
| ours - none | motion_blur | success_run | -0.04 [-0.10, +0.00] | 50 |
| ours - none | motion_blur | sim_time_s | +0.96 [-1.92, +4.29] | 50 |
| ours - none | motion_blur | stops | +8.52 [+5.30, +12.04] | 50 |
| ours - random | danger | close_calls | +0.01 [-0.05, +0.09] | 150 |
| ours - random | danger | collided_run | -0.01 [-0.05, +0.01] | 150 |
| ours - random | danger | success_run | -0.05 [-0.09, -0.01] | 150 |
| ours - random | danger | sim_time_s | +0.66 [-1.44, +2.90] | 150 |
| ours - random | danger | stops | -0.57 [-2.21, +1.20] | 150 |
| ours - random | noise | close_calls | +0.00 [+0.00, +0.00] | 24 |
| ours - random | noise | collided_run | +0.00 [+0.00, +0.00] | 24 |
| ours - random | noise | success_run | -0.04 [-0.12, +0.00] | 24 |
| ours - random | noise | sim_time_s | +0.40 [+0.00, +1.20] | 24 |
| ours - random | noise | stops | -0.08 [-5.12, +5.92] | 24 |
| ours - random | reduced_fov | close_calls | +0.00 [-0.14, +0.14] | 50 |
| ours - random | reduced_fov | collided_run | -0.02 [-0.10, +0.06] | 50 |
| ours - random | reduced_fov | success_run | -0.06 [-0.16, +0.02] | 50 |
| ours - random | reduced_fov | sim_time_s | +0.13 [-3.36, +3.58] | 50 |
| ours - random | reduced_fov | stops | -0.96 [-3.98, +2.04] | 50 |
| ours - random | occlusion | close_calls | +0.08 [+0.00, +0.22] | 50 |
| ours - random | occlusion | collided_run | -0.02 [-0.06, +0.00] | 50 |
| ours - random | occlusion | success_run | +0.00 [+0.00, +0.00] | 50 |
| ours - random | occlusion | sim_time_s | +2.65 [+0.00, +6.79] | 50 |
| ours - random | occlusion | stops | +0.20 [-1.72, +2.82] | 50 |
| ours - random | motion_blur | close_calls | -0.04 [-0.12, +0.04] | 50 |
| ours - random | motion_blur | collided_run | +0.00 [+0.00, +0.00] | 50 |
| ours - random | motion_blur | success_run | -0.10 [-0.18, -0.02] | 50 |
| ours - random | motion_blur | sim_time_s | -0.82 [-5.47, +3.44] | 50 |
| ours - random | motion_blur | stops | -0.96 [-4.66, +2.82] | 50 |
| ours - ood | danger | close_calls | +0.01 [-0.05, +0.08] | 149 |
| ours - ood | danger | collided_run | -0.01 [-0.03, +0.00] | 149 |
| ours - ood | danger | success_run | -0.03 [-0.07, +0.00] | 149 |
| ours - ood | danger | sim_time_s | +4.02 [+2.04, +6.20] | 149 |
| ours - ood | danger | stops | +0.49 [-3.12, +3.91] | 149 |
| ours - ood | noise | close_calls | +0.00 [+0.00, +0.00] | 24 |
| ours - ood | noise | collided_run | +0.00 [+0.00, +0.00] | 24 |
| ours - ood | noise | success_run | -0.04 [-0.12, +0.00] | 24 |
| ours - ood | noise | sim_time_s | +0.03 [+0.00, +0.10] | 24 |
| ours - ood | noise | stops | +5.25 [+0.04, +10.71] | 24 |
| ours - ood | reduced_fov | close_calls | -0.02 [-0.12, +0.06] | 50 |
| ours - ood | reduced_fov | collided_run | -0.02 [-0.06, +0.00] | 50 |
| ours - ood | reduced_fov | success_run | -0.06 [-0.14, +0.02] | 50 |
| ours - ood | reduced_fov | sim_time_s | +9.51 [+5.75, +13.79] | 50 |
| ours - ood | reduced_fov | stops | +9.44 [+6.20, +12.76] | 50 |
| ours - ood | occlusion | close_calls | +0.06 [-0.08, +0.24] | 49 |
| ours - ood | occlusion | collided_run | -0.02 [-0.06, +0.00] | 49 |
| ours - ood | occlusion | success_run | +0.00 [+0.00, +0.00] | 49 |
| ours - ood | occlusion | sim_time_s | +1.54 [-0.21, +4.82] | 49 |
| ours - ood | occlusion | stops | -16.84 [-23.29, -9.79] | 49 |
| ours - ood | motion_blur | close_calls | +0.00 [-0.06, +0.06] | 50 |
| ours - ood | motion_blur | collided_run | +0.00 [+0.00, +0.00] | 50 |
| ours - ood | motion_blur | success_run | -0.04 [-0.10, +0.00] | 50 |
| ours - ood | motion_blur | sim_time_s | +0.96 [-1.92, +4.29] | 50 |
| ours - ood | motion_blur | stops | +8.52 [+5.30, +12.04] | 50 |
| ours - slow | danger | close_calls | +0.00 [-0.07, +0.08] | 150 |
| ours - slow | danger | collided_run | -0.01 [-0.05, +0.02] | 150 |
| ours - slow | danger | success_run | -0.03 [-0.09, +0.03] | 150 |
| ours - slow | danger | sim_time_s | +1.47 [-1.24, +4.31] | 150 |
| ours - slow | danger | stops | +6.81 [+5.07, +8.73] | 150 |
| ours - slow | noise | close_calls | +0.00 [+0.00, +0.00] | 24 |
| ours - slow | noise | collided_run | +0.00 [+0.00, +0.00] | 24 |
| ours - slow | noise | success_run | +0.00 [+0.00, +0.00] | 24 |
| ours - slow | noise | sim_time_s | +0.00 [+0.00, +0.00] | 24 |
| ours - slow | noise | stops | +5.25 [+0.04, +10.71] | 24 |
| ours - slow | reduced_fov | close_calls | -0.04 [-0.22, +0.14] | 50 |
| ours - slow | reduced_fov | collided_run | -0.06 [-0.16, +0.04] | 50 |
| ours - slow | reduced_fov | success_run | +0.00 [-0.14, +0.14] | 50 |
| ours - slow | reduced_fov | sim_time_s | +3.21 [-3.80, +10.36] | 50 |
| ours - slow | reduced_fov | stops | +9.44 [+6.20, +12.76] | 50 |
| ours - slow | occlusion | close_calls | +0.04 [-0.06, +0.18] | 50 |
| ours - slow | occlusion | collided_run | +0.02 [+0.00, +0.06] | 50 |
| ours - slow | occlusion | success_run | -0.02 [-0.06, +0.00] | 50 |
| ours - slow | occlusion | sim_time_s | +0.84 [-0.01, +2.55] | 50 |
| ours - slow | occlusion | stops | +2.48 [+0.54, +5.16] | 50 |
| ours - slow | motion_blur | close_calls | +0.00 [-0.08, +0.08] | 50 |
| ours - slow | motion_blur | collided_run | +0.00 [+0.00, +0.00] | 50 |
| ours - slow | motion_blur | success_run | -0.06 [-0.16, +0.02] | 50 |
| ours - slow | motion_blur | sim_time_s | +0.34 [-3.30, +4.40] | 50 |
| ours - slow | motion_blur | stops | +8.52 [+5.30, +12.04] | 50 |
| ood - none | danger | close_calls | +0.00 [-0.04, +0.04] | 149 |
| ood - none | danger | collided_run | +0.01 [+0.00, +0.02] | 149 |
| ood - none | danger | success_run | +0.00 [+0.00, +0.00] | 149 |
| ood - none | danger | sim_time_s | -0.01 [-0.12, +0.10] | 149 |
| ood - none | danger | stops | +6.37 [+4.12, +8.83] | 149 |
| ood - none | noise | close_calls | +0.00 [+0.00, +0.00] | 25 |
| ood - none | noise | collided_run | +0.00 [+0.00, +0.00] | 25 |
| ood - none | noise | success_run | +0.00 [+0.00, +0.00] | 25 |
| ood - none | noise | sim_time_s | +0.00 [+0.00, +0.00] | 25 |
| ood - none | noise | stops | +0.00 [+0.00, +0.00] | 25 |
| ood - none | reduced_fov | close_calls | +0.00 [+0.00, +0.00] | 50 |
| ood - none | reduced_fov | collided_run | +0.00 [+0.00, +0.00] | 50 |
| ood - none | reduced_fov | success_run | +0.00 [+0.00, +0.00] | 50 |
| ood - none | reduced_fov | sim_time_s | +0.00 [+0.00, +0.00] | 50 |
| ood - none | reduced_fov | stops | +0.00 [+0.00, +0.00] | 50 |
| ood - none | occlusion | close_calls | +0.00 [-0.12, +0.12] | 49 |
| ood - none | occlusion | collided_run | +0.02 [+0.00, +0.06] | 49 |
| ood - none | occlusion | success_run | +0.00 [+0.00, +0.00] | 49 |
| ood - none | occlusion | sim_time_s | -0.02 [-0.38, +0.31] | 49 |
| ood - none | occlusion | stops | +19.37 [+13.77, +25.41] | 49 |
| ood - none | motion_blur | close_calls | +0.00 [+0.00, +0.00] | 50 |
| ood - none | motion_blur | collided_run | +0.00 [+0.00, +0.00] | 50 |
| ood - none | motion_blur | success_run | +0.00 [+0.00, +0.00] | 50 |
| ood - none | motion_blur | sim_time_s | +0.00 [+0.00, +0.00] | 50 |
| ood - none | motion_blur | stops | +0.00 [+0.00, +0.00] | 50 |
| random - none | danger | close_calls | +0.00 [-0.05, +0.05] | 150 |
| random - none | danger | collided_run | +0.01 [-0.03, +0.04] | 150 |
| random - none | danger | success_run | +0.02 [-0.02, +0.06] | 150 |
| random - none | danger | sim_time_s | +3.33 [+1.54, +5.32] | 150 |
| random - none | danger | stops | +7.39 [+6.50, +8.29] | 150 |
| random - none | noise | close_calls | +0.00 [+0.00, +0.00] | 25 |
| random - none | noise | collided_run | +0.00 [+0.00, +0.00] | 25 |
| random - none | noise | success_run | +0.00 [+0.00, +0.00] | 25 |
| random - none | noise | sim_time_s | -0.35 [-1.06, +0.00] | 25 |
| random - none | noise | stops | +5.48 [+4.60, +6.32] | 25 |
| random - none | reduced_fov | close_calls | -0.02 [-0.16, +0.12] | 50 |
| random - none | reduced_fov | collided_run | +0.00 [-0.10, +0.10] | 50 |
| random - none | reduced_fov | success_run | +0.00 [-0.10, +0.10] | 50 |
| random - none | reduced_fov | sim_time_s | +9.38 [+5.86, +13.03] | 50 |
| random - none | reduced_fov | stops | +10.40 [+8.78, +11.90] | 50 |
| random - none | occlusion | close_calls | -0.02 [-0.06, +0.00] | 50 |
| random - none | occlusion | collided_run | +0.02 [+0.00, +0.06] | 50 |
| random - none | occlusion | success_run | +0.00 [+0.00, +0.00] | 50 |
| random - none | occlusion | sim_time_s | -1.17 [-3.50, +0.00] | 50 |
| random - none | occlusion | stops | +2.28 [+1.88, +2.70] | 50 |
| random - none | motion_blur | close_calls | +0.04 [+0.00, +0.10] | 50 |
| random - none | motion_blur | collided_run | +0.00 [+0.00, +0.00] | 50 |
| random - none | motion_blur | success_run | +0.06 [+0.00, +0.14] | 50 |
| random - none | motion_blur | sim_time_s | +1.78 [-0.73, +4.91] | 50 |
| random - none | motion_blur | stops | +9.48 [+8.40, +10.66] | 50 |
| slow - none | danger | close_calls | +0.01 [-0.06, +0.08] | 150 |
| slow - none | danger | collided_run | +0.01 [-0.03, +0.04] | 150 |
| slow - none | danger | success_run | -0.01 [-0.06, +0.05] | 150 |
| slow - none | danger | sim_time_s | +2.52 [-0.00, +4.84] | 150 |
| slow - none | danger | stops | +0.00 [+0.00, +0.00] | 150 |
| slow - none | noise | close_calls | +0.00 [+0.00, +0.00] | 25 |
| slow - none | noise | collided_run | +0.00 [+0.00, +0.00] | 25 |
| slow - none | noise | success_run | -0.04 [-0.12, +0.00] | 25 |
| slow - none | noise | sim_time_s | +0.03 [+0.00, +0.09] | 25 |
| slow - none | noise | stops | +0.00 [+0.00, +0.00] | 25 |
| slow - none | reduced_fov | close_calls | +0.02 [-0.18, +0.20] | 50 |
| slow - none | reduced_fov | collided_run | +0.04 [-0.06, +0.14] | 50 |
| slow - none | reduced_fov | success_run | -0.06 [-0.18, +0.06] | 50 |
| slow - none | reduced_fov | sim_time_s | +6.30 [-0.08, +12.52] | 50 |
| slow - none | reduced_fov | stops | +0.00 [+0.00, +0.00] | 50 |
| slow - none | occlusion | close_calls | +0.02 [+0.00, +0.06] | 50 |
| slow - none | occlusion | collided_run | -0.02 [-0.06, +0.00] | 50 |
| slow - none | occlusion | success_run | +0.02 [+0.00, +0.06] | 50 |
| slow - none | occlusion | sim_time_s | +0.64 [+0.00, +1.92] | 50 |
| slow - none | occlusion | stops | +0.00 [+0.00, +0.00] | 50 |
| slow - none | motion_blur | close_calls | +0.00 [-0.08, +0.08] | 50 |
| slow - none | motion_blur | collided_run | +0.00 [+0.00, +0.00] | 50 |
| slow - none | motion_blur | success_run | +0.02 [-0.06, +0.12] | 50 |
| slow - none | motion_blur | sim_time_s | +0.62 [-2.90, +4.47] | 50 |
| slow - none | motion_blur | stops | +0.00 [+0.00, +0.00] | 50 |
