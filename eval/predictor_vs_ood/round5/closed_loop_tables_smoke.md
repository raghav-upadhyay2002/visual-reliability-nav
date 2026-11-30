## danger corruptions pooled (reduced_fov 5, occlusion 5, motion_blur 5)
| condition | name | runs | close_calls | runs_with_close_call | collisions | successes | timeouts | run_time_s | progress | path_m | stops_per_run | stopped_s_per_run | close_calls_per_run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | No warning | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.0 | 0.034 | 0.0 | 0.0 | 0.0 |
| random | Random warnings (same stop rate as ours) | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.013 | 0.102 | 41.0 | 41.6 | 0.0 |
| ood | OOD-KL warnings | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.004 | 0.056 | 45.0 | 46.08 | 0.0 |
| ours | Ours (picture + signals) | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.0 | 0.034 | 0.0 | 0.0 | 0.0 |
| slow | Always slow (same run time as ours) | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.0 | 0.058 | 0.0 | 0.0 | 0.0 |

## noise 5 (no-danger check)
| condition | name | runs | close_calls | runs_with_close_call | collisions | successes | timeouts | run_time_s | progress | path_m | stops_per_run | stopped_s_per_run | close_calls_per_run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## danger corruptions, per corruption
| corruption | condition | runs | close_calls | runs_with_close_call | collisions | successes | timeouts | run_time_s | progress | path_m | stops_per_run | stopped_s_per_run | close_calls_per_run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| occlusion | none | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.0 | 0.034 | 0.0 | 0.0 | 0.0 |
| occlusion | ood | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.004 | 0.056 | 45.0 | 46.08 | 0.0 |
| occlusion | ours | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.0 | 0.034 | 0.0 | 0.0 | 0.0 |
| occlusion | random | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.013 | 0.102 | 41.0 | 41.6 | 0.0 |
| occlusion | slow | 2 | 0 | 0 | 0 | 0 | 2 | 90.05 | 0.0 | 0.058 | 0.0 | 0.0 | 0.0 |

## paired differences (same maze, start and corruption)
| comparison (A minus B) | group | metric | mean difference per run [95% over pairs] | pairs |
|---|---|---|---|---|
| ours - none | danger | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - none | danger | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - none | danger | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - none | danger | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - none | danger | stops | +0.00 [+0.00, +0.00] | 2 |
| ours - none | occlusion | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - none | occlusion | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - none | occlusion | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - none | occlusion | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - none | occlusion | stops | +0.00 [+0.00, +0.00] | 2 |
| ours - random | danger | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - random | danger | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - random | danger | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - random | danger | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - random | danger | stops | -41.00 [-41.00, -41.00] | 2 |
| ours - random | occlusion | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - random | occlusion | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - random | occlusion | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - random | occlusion | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - random | occlusion | stops | -41.00 [-41.00, -41.00] | 2 |
| ours - ood | danger | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | danger | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | danger | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | danger | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | danger | stops | -45.00 [-45.00, -45.00] | 2 |
| ours - ood | occlusion | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | occlusion | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | occlusion | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | occlusion | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - ood | occlusion | stops | -45.00 [-45.00, -45.00] | 2 |
| ours - slow | danger | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | danger | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | danger | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | danger | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | danger | stops | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | occlusion | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | occlusion | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | occlusion | success_run | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | occlusion | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ours - slow | occlusion | stops | +0.00 [+0.00, +0.00] | 2 |
| ood - none | danger | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ood - none | danger | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ood - none | danger | success_run | +0.00 [+0.00, +0.00] | 2 |
| ood - none | danger | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ood - none | danger | stops | +45.00 [+45.00, +45.00] | 2 |
| ood - none | occlusion | close_calls | +0.00 [+0.00, +0.00] | 2 |
| ood - none | occlusion | collided_run | +0.00 [+0.00, +0.00] | 2 |
| ood - none | occlusion | success_run | +0.00 [+0.00, +0.00] | 2 |
| ood - none | occlusion | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| ood - none | occlusion | stops | +45.00 [+45.00, +45.00] | 2 |
| random - none | danger | close_calls | +0.00 [+0.00, +0.00] | 2 |
| random - none | danger | collided_run | +0.00 [+0.00, +0.00] | 2 |
| random - none | danger | success_run | +0.00 [+0.00, +0.00] | 2 |
| random - none | danger | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| random - none | danger | stops | +41.00 [+41.00, +41.00] | 2 |
| random - none | occlusion | close_calls | +0.00 [+0.00, +0.00] | 2 |
| random - none | occlusion | collided_run | +0.00 [+0.00, +0.00] | 2 |
| random - none | occlusion | success_run | +0.00 [+0.00, +0.00] | 2 |
| random - none | occlusion | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| random - none | occlusion | stops | +41.00 [+41.00, +41.00] | 2 |
| slow - none | danger | close_calls | +0.00 [+0.00, +0.00] | 2 |
| slow - none | danger | collided_run | +0.00 [+0.00, +0.00] | 2 |
| slow - none | danger | success_run | +0.00 [+0.00, +0.00] | 2 |
| slow - none | danger | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| slow - none | danger | stops | +0.00 [+0.00, +0.00] | 2 |
| slow - none | occlusion | close_calls | +0.00 [+0.00, +0.00] | 2 |
| slow - none | occlusion | collided_run | +0.00 [+0.00, +0.00] | 2 |
| slow - none | occlusion | success_run | +0.00 [+0.00, +0.00] | 2 |
| slow - none | occlusion | sim_time_s | +0.00 [+0.00, +0.00] | 2 |
| slow - none | occlusion | stops | +0.00 [+0.00, +0.00] | 2 |
