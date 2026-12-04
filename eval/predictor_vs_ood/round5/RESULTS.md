# Round 5: fresh test and closed-loop pilot

**(a) Does our predictor beat OOD detection on the fresh runs? Yes, when the corruption was part of training. Not clearly when it was left out of training.**

**(b) In the closed-loop pilot, does acting on our warning reduce close calls or collisions, against no warning, random warnings and OOD, at a similar cost in time? No.** No reduction is visible against any of them. Ours cost extra time against no warning and OOD, and succeeded less often than random warnings.

"Ours" means the picture + robot signals predictor unless it says picture only. Close call = robot centre within 6 cm of a wall (collisions included); collision = within 4 cm.

## A. Top-up sweep and fresh test

1,040 new runs: 308 success, 14 collided, 717 timeout, 1 crashed (wall-clock limit). Mean progress: reduced_fov 0.84, motion_blur 0.47, occlusion 0.16.

Close calls (of which collisions), severities 4-5:

| corruption | old data | new runs | new events | total |
|---|---|---|---|---|
| reduced_fov | 44 (11) | 120 | 25 (4) | 69 (15) |
| motion_blur | 19 (7) | 400 | 32 (10) | 51 (17) |
| occlusion | 16 (3) | 520 | 7 (0) | 23 (3) |
| defocus_blur: **too few to judge** | 7 (3) | none | none | 7 (3) |

Occlusion gave 7 new events where the plan expected about 24, so it stays well short of 40.

### Main table (models trained on old data only, all 1,040 new runs)

Percent of events warned at least 1 s early. Thresholds aim for 1 or 2 false alarms per minute and were chosen on old validation data. A false alarm is a warning with no collision in the next 2 s.

| method | collisions (14), 1/min | 2/min | close calls (64), 1/min | 2/min | timing AUC coll. / close | false alarms/min really reached (1 / 2) |
|---|---|---|---|---|---|---|
| Random | 3 | 6 | 2 | 5 | 0.49 / 0.47 | 1.1 / 2.0 |
| Blocked rule | 0 | 0 | 0 | 0 | 0.24 / 0.26 | 0.0 / 0.0 |
| Corruption-only (oracle) | 14 | 21 | 6 | 16 | 0.50 / 0.50 | 0.5 / 3.1 |
| OOD-KL | 0 | 0 | 2 | 9 | 0.42 / 0.42 | 4.8 / 8.7 |
| OOD-AE | 1 | 7 | 3 | 8 | 0.56 / 0.48 | 4.6 / 7.7 |
| Ours: picture only | 34 | 44 | 37 | 45 | 0.65 / 0.65 | 2.6 / 3.7 |
| **Ours: picture + signals** | **50** | **61** | **46** | **59** | **0.81 / 0.77** | 2.4 / 3.7 |

Timing AUC: is the score higher just before an event than earlier in the same run (0.5 = no sense of timing; needs no threshold).

Ours at 1/min minus the other method, percentage points [95% interval over mazes]. Collisions / close calls: OOD-KL +50 [+15, +64] / +44 [+24, +56]; OOD-AE +49 [+13, +63] / +43 [+22, +55]; Corruption-only +36 [-24, +56] / +40 [+16, +53]. At 2/min ours is also ahead of both OOD detectors with intervals above zero. Picture only beats both at 1/min; its collision lead over OOD-AE is not clear at 2/min.

- **No method held its false-alarm target.** OOD never gets down to the rate, so it is compared while raising *more* false alarms than ours.
- **OOD's alarms are almost all on occlusion.** OOD-KL at the 1/min threshold: 8.7 false alarms/min on occlusion, 0.0 on motion_blur, 0.06 on reduced_fov. All 14 collisions were in the last two.
- **Per corruption** (close calls warned at 1/min, ours / OOD-KL / OOD-AE): motion_blur 53 / 0 / 0; reduced_fov 32 / 0 / 4; occlusion 66 / 17 / 17 (only 7 events). Close-call timing AUC: motion_blur 0.83 / 0.32 / 0.41; reduced_fov 0.70 / 0.47 / 0.52; occlusion 0.75 / 0.73 / 0.62. On occlusion at 2/min OOD-KL is level with ours (80 vs 74).

### Corruption left out of training (reduced_fov, occlusion, motion_blur pooled)

| threshold chosen on | method | collisions warned, 1/min | close calls warned, 1/min | ours minus it: collisions | close calls |
|---|---|---|---|---|---|
| other corruptions (primary) | ours | 44 | 36 | | |
| | OOD-KL | 0 | 11 | +44 [0, +80] | +25 [-12, +55] |
| | OOD-AE | 1 | 12 | +43 [-7, +80] | +24 [-14, +54] |
| the left-out corruption | ours | 31 | 28 | | |
| | OOD-KL | 7 | 12 | +24 [-38, +72] | +15 [-22, +44] |
| | OOD-AE | 7 | 10 | +24 [-38, +72] | +18 [-16, +43] |

Ours is ahead on average but every interval reaches zero. It is not uniform: with occlusion left out (primary threshold) OOD warned far more of the 7 close calls, and with reduced_fov left out (second threshold) OOD was ahead on average (interval includes zero).

## B. Closed-loop pilot

A separate monitor stops the robot for 1.0 s on a warning; the navigator is unchanged. Test mazes only, with models that never saw them (1 of the 5 seeds). reduced_fov, occlusion, motion_blur at severity 5: 5 fixed + 5 corner starts per maze. Noise 5: 5 fixed starts. 90 s limit. 875 runs, 873 finished (crashed: OOD on occlusion, test_maze_03 start3; ours on noise, test_maze_02 start2).

Checked before the pilot: the monitor's live scores equal an offline recomputation from the logged pictures (largest difference 0.0001), and the robot stands still during a stop.

### Three danger corruptions pooled

| condition | runs | success | collided | timeout | close calls (runs with any) | progress | path m | mean run s | stops per run |
|---|---|---|---|---|---|---|---|---|---|
| No warning | 150 | 60 | 4 | 86 | 15 (13) | 0.47 | 1.55 | 66.4 | 0 |
| Random warnings | 150 | 63 | 5 | 82 | 15 (15) | 0.46 | 1.50 | 69.7 | 7.4 |
| OOD-KL warnings | 149 | 60 | 5 | 84 | 15 (13) | 0.47 | 1.56 | 66.2 | 6.4 |
| **Ours** | 150 | 55 | 3 | 92 | 17 (12) | 0.43 | 1.46 | 70.4 | 6.8 |
| Always slower | 150 | 59 | 5 | 86 | 17 (15) | 0.45 | 1.47 | 68.9 | 0 |

The controls matched reasonably: random stopped 8% more often than ours, and "always slower" used 2% less total time.

Ours minus the other condition, same maze and start, per run, 95% interval:

| minus | collisions | close calls | success | run time s |
|---|---|---|---|---|
| No warning | -0.01 [-0.02, 0.00] | +0.01 [-0.03, +0.07] | -0.03 [-0.07, 0.00] | +4.0 [+2.0, +6.1] |
| Random | -0.01 [-0.05, +0.01] | +0.01 [-0.05, +0.09] | **-0.05 [-0.09, -0.01]** | +0.7 [-1.4, +2.9] |
| OOD-KL | -0.01 [-0.03, 0.00] | +0.01 [-0.05, +0.08] | -0.03 [-0.07, 0.00] | +4.0 [+2.0, +6.2] |
| Always slower | -0.01 [-0.05, +0.02] | 0.00 [-0.07, +0.08] | -0.03 [-0.09, +0.03] | +1.5 [-1.2, +4.3] |

### Per corruption (collided / close calls / success)

| condition | reduced_fov (50) | motion_blur (50) | occlusion (50) | noise (25): collided / close / success, progress, stops |
|---|---|---|---|---|
| No warning | 3 / 10 / 43 | 0 / 2 / 16 | 1 / 3 / 1 | 0 / 0 / 1, 0.08, 0 |
| Random | 3 / 9 / 43 | 0 / 4 / 19 | 2 / 2 / 1 | 0 / 0 / 1, 0.09, 5.5 |
| OOD-KL | 3 / 10 / 43 | 0 / 2 / 16 | 2 / 3 / 1 (49 runs) | 0 / 0 / 1, 0.08, 0 |
| Ours | 2 / 9 / 40 | 0 / 2 / 14 | 1 / 6 / 1 | 0 / 0 / 0, 0.04, 5.3 (24 runs) |
| Always slower | 5 / 11 / 40 | 0 / 2 / 17 | 0 / 4 / 2 | 0 / 0 / 0, 0.05, 0 |

### What limits this pilot
- **Too few events.** 3 to 5 collisions per 150 runs. The close-call interval against no warning runs from about 30% fewer to 70% more.
- **Ours warned very often.** Stops per minute of run time: reduced_fov about 12, motion_blur 7, noise 3.5, occlusion 2. On reduced_fov the robot stood still for about 20% of the run.
- **OOD only ever stopped on occlusion** (19 stops per run). Elsewhere its runs are the same as with no warning.
- **Occlusion and noise barely move the robot** even without a monitor (1 success in 50 and in 25), so they say little. On noise, ours stopped although no close call happened in any condition.
- A possible reason for no benefit, **not tested**: after the stop the robot sees the same thing and carries on with the same plan.

Full tables are on `main` in `eval/predictor/results/`. There, the per-corruption timing AUC columns of `tables_fresh.md` are really pooled over all runs; the values above are correct.
