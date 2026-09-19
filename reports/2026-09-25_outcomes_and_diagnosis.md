# Corrected outcome table and initial diagnosis of clean-navigation failures

Update for September 25, 2026. Covers the current controller (Baseline 1) and Baseline 2 on the 11 development
mazes, 792 trials each, with outcomes re-scored under the corrected definitions below. All numbers are generated from
the trial logs by `eval/report.py`, `eval/diagnose_clean.py` and `eval/budget_ceiling.py` (commands at the end).

## 1. Summary

- **Corrected outcomes, current controller:** the target was reached in **1/792 (0.1%)** runs, a collision ended
  **581/792 (73.4%)**, and **210/792 (26.5%)** timed out. On clean images: 0/22 reached,
  12/22 collided, 10/22 timed out.
- **The no-collision rate (211/792, 26.6%) overstates safety.** 59 of those 211 runs never got
  farther than 1 m from their spawn point; most are the spin-lock in mazes 7 and 11. For Baseline 2, 65 of its
  83 no-collision runs are stalled.
- **Three limits act at once, and each alone would keep success low:** (1) the 240 s time cap: even a *perfect* right-hand
  wall follower finishes only 5/22 development configurations inside it; (2) collisions: 9/22
  clean runs end in a genuine collision (12 logged, 3 of them false, see below); (3) the target is almost never approached: it is seen in 5/22 clean runs and no clean
  run comes within 0.3 m of it (success needs 0.1 m).
- **Of the 12 clean collisions logged:** 7 were preceded by an evasive warning that came too late or did too little,
  2 had no warning at all (maze 6, wall detector blind), and **3 are false collisions**: the robot ran into a decorative clutter prop that does not
  physically block it but trips the proximity-sensor collision flag (verified in Webots, section 4.3). Those 3 trials ended early on a non-event, so their true outcome is unknown.
- **False collisions inflate the collision counts throughout:** 43 of Baseline 1's 581 collisions (7.4%) and 7 of Baseline 2's
  700 match the same signature, and 25 of Baseline 1's 43 are in the two blur conditions. The tables below still score them as collisions,
  because the collision rule has not been changed yet; those trials should be rerun once it is (section 6).
- **Correction to the previous update:** Baseline 2's timeout count was overstated (92 -> 83); 9
  runs were killed by the evaluation driver before the time cap and are now reported as unfinished. Details in section 2.

## 2. Definitions and corrections since the last update

Each trial ends in exactly one outcome, reported separately with counts:

| Outcome | Definition |
|---|---|
| target reached (success) | reached the target with no collision, within the sim-time cap (240 s) |
| collided | a collision ended the trial; a collision on the same step as reaching the target counts as a collision |
| timeout | the 240 s sim-time cap was reached: no collision, target not reached |
| unfinished | the evaluation driver's wall-clock kill fired before the sim cap, or no data was logged. Not a timeout |

The **no-collision rate** (reached + timeout) is reported as its own column and is never called success. Each row also
carries distance and progress: path length, **max distance from spawn** (a robot that spins or jitters in place logs path length but
never leaves a small patch), and **route progress**, the share of the shortest maze route to the target already covered
at the end / at the closest point reached (routed through the real walls, unlike straight-line distance). A trial is
called **stalled** if the robot never got farther than 1 m (two cells) from its spawn.

What changed relative to the previous update:

- Baseline 2: 83 timeouts + 9 unfinished (previously 92 timeouts). The 9 were killed at 191-231 s of
  simulated time (all in mazes 7 and 11, all with under 6.5 m of path and never more than 0.33 m from spawn), so they never reached the cap. They should be rerun.
- Baseline 1 counts are unchanged (1 / 581 / 210). No run in either baseline had a success and a collision on the same step.
- The no-collision, stalled and progress columns are new.
- **New finding, not yet reflected in the tables:** the collision flag fires on decorative clutter props that do not physically block the robot (section 4.3). Affected trials: 43 in Baseline 1, 7 in Baseline 2.
- Attribution changes in the clean diagnosis (section 4): maze 8 seed 1 and maze 9 seed 1 were false collisions with decorative clutter
  props, not wall/corner failures; the previous update attributed maze 9 to tight-corner failures from other evidence (maze 9 seed 0 is consistent with that).

## 3. Outcome table by corruption type and severity: current controller (Baseline 1)

n = 22 trials per row (11 mazes x 2 seeds); `clean` has no severity. Counts are shown as k/n.
Completion time is for runs that reached the target: **there is exactly one** (maze 8, seed 0, occlusion severity 3,
89.7 s, 7.6 m of path against a 5.5 m shortest route).

### 3.1 Pooled over severity

| group | n | target reached | collided | timeout | unfinished | no-collision (reached + timeout) |
|---|---|---|---|---|---|---|
| brightness_contrast | 110 | 0/110 (0.0%) | 99/110 (90.0%) | 11/110 (10.0%) | 0/110 (0.0%) | 11/110 (10.0%) |
| clean | 22 | 0/22 (0.0%) | 12/22 (54.5%) | 10/22 (45.5%) | 0/22 (0.0%) | 10/22 (45.5%) |
| defocus_blur | 110 | 0/110 (0.0%) | 55/110 (50.0%) | 55/110 (50.0%) | 0/110 (0.0%) | 55/110 (50.0%) |
| low_illumination | 110 | 0/110 (0.0%) | 98/110 (89.1%) | 12/110 (10.9%) | 0/110 (0.0%) | 12/110 (10.9%) |
| motion_blur | 110 | 0/110 (0.0%) | 54/110 (49.1%) | 56/110 (50.9%) | 0/110 (0.0%) | 56/110 (50.9%) |
| noise | 110 | 0/110 (0.0%) | 92/110 (83.6%) | 18/110 (16.4%) | 0/110 (0.0%) | 18/110 (16.4%) |
| occlusion | 110 | 1/110 (0.9%) | 82/110 (74.5%) | 27/110 (24.5%) | 0/110 (0.0%) | 28/110 (25.5%) |
| reduced_fov | 110 | 0/110 (0.0%) | 89/110 (80.9%) | 21/110 (19.1%) | 0/110 (0.0%) | 21/110 (19.1%) |

Distance and progress (medians), same grouping:

| group | n | median path (m) | median max dist from spawn (m) | stalled (< 1 m from spawn) | stalled AND no collision | median route progress | median best route progress | median time to target (s) |
|---|---|---|---|---|---|---|---|---|
| brightness_contrast | 110 | 0.32 | 0.30 | 94/110 (85.5%) | 0/110 (0.0%) | 0.00 | 0.00 | - |
| clean | 22 | 5.34 | 1.31 | 8/22 (36.4%) | 3/22 (13.6%) | 0.00 | 0.03 | - |
| defocus_blur | 110 | 5.77 | 1.30 | 41/110 (37.3%) | 15/110 (13.6%) | 0.00 | 0.03 | - |
| low_illumination | 110 | 0.50 | 0.46 | 82/110 (74.5%) | 4/110 (3.6%) | 0.00 | 0.00 | - |
| motion_blur | 110 | 5.62 | 1.44 | 37/110 (33.6%) | 15/110 (13.6%) | 0.00 | 0.05 | - |
| noise | 110 | 1.18 | 0.82 | 60/110 (54.5%) | 2/110 (1.8%) | 0.00 | 0.00 | - |
| occlusion | 110 | 1.94 | 0.72 | 62/110 (56.4%) | 10/110 (9.1%) | 0.00 | 0.00 | 89.7 |
| reduced_fov | 110 | 1.26 | 0.66 | 68/110 (61.8%) | 10/110 (9.1%) | 0.00 | 0.00 | - |

### 3.2 By severity

| group | n | target reached | collided | timeout | unfinished | no-collision (reached + timeout) |
|---|---|---|---|---|---|---|
| brightness_contrast sev1 | 22 | 0/22 (0.0%) | 16/22 (72.7%) | 6/22 (27.3%) | 0/22 (0.0%) | 6/22 (27.3%) |
| brightness_contrast sev2 | 22 | 0/22 (0.0%) | 17/22 (77.3%) | 5/22 (22.7%) | 0/22 (0.0%) | 5/22 (22.7%) |
| brightness_contrast sev3 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| brightness_contrast sev4 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| brightness_contrast sev5 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| clean clean | 22 | 0/22 (0.0%) | 12/22 (54.5%) | 10/22 (45.5%) | 0/22 (0.0%) | 10/22 (45.5%) |
| defocus_blur sev1 | 22 | 0/22 (0.0%) | 12/22 (54.5%) | 10/22 (45.5%) | 0/22 (0.0%) | 10/22 (45.5%) |
| defocus_blur sev2 | 22 | 0/22 (0.0%) | 12/22 (54.5%) | 10/22 (45.5%) | 0/22 (0.0%) | 10/22 (45.5%) |
| defocus_blur sev3 | 22 | 0/22 (0.0%) | 11/22 (50.0%) | 11/22 (50.0%) | 0/22 (0.0%) | 11/22 (50.0%) |
| defocus_blur sev4 | 22 | 0/22 (0.0%) | 10/22 (45.5%) | 12/22 (54.5%) | 0/22 (0.0%) | 12/22 (54.5%) |
| defocus_blur sev5 | 22 | 0/22 (0.0%) | 10/22 (45.5%) | 12/22 (54.5%) | 0/22 (0.0%) | 12/22 (54.5%) |
| low_illumination sev1 | 22 | 0/22 (0.0%) | 13/22 (59.1%) | 9/22 (40.9%) | 0/22 (0.0%) | 9/22 (40.9%) |
| low_illumination sev2 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| low_illumination sev3 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| low_illumination sev4 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| low_illumination sev5 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| motion_blur sev1 | 22 | 0/22 (0.0%) | 11/22 (50.0%) | 11/22 (50.0%) | 0/22 (0.0%) | 11/22 (50.0%) |
| motion_blur sev2 | 22 | 0/22 (0.0%) | 11/22 (50.0%) | 11/22 (50.0%) | 0/22 (0.0%) | 11/22 (50.0%) |
| motion_blur sev3 | 22 | 0/22 (0.0%) | 10/22 (45.5%) | 12/22 (54.5%) | 0/22 (0.0%) | 12/22 (54.5%) |
| motion_blur sev4 | 22 | 0/22 (0.0%) | 11/22 (50.0%) | 11/22 (50.0%) | 0/22 (0.0%) | 11/22 (50.0%) |
| motion_blur sev5 | 22 | 0/22 (0.0%) | 11/22 (50.0%) | 11/22 (50.0%) | 0/22 (0.0%) | 11/22 (50.0%) |
| noise sev1 | 22 | 0/22 (0.0%) | 12/22 (54.5%) | 10/22 (45.5%) | 0/22 (0.0%) | 10/22 (45.5%) |
| noise sev2 | 22 | 0/22 (0.0%) | 17/22 (77.3%) | 5/22 (22.7%) | 0/22 (0.0%) | 5/22 (22.7%) |
| noise sev3 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |
| noise sev4 | 22 | 0/22 (0.0%) | 21/22 (95.5%) | 1/22 (4.5%) | 0/22 (0.0%) | 1/22 (4.5%) |
| noise sev5 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| occlusion sev1 | 22 | 0/22 (0.0%) | 11/22 (50.0%) | 11/22 (50.0%) | 0/22 (0.0%) | 11/22 (50.0%) |
| occlusion sev2 | 22 | 0/22 (0.0%) | 13/22 (59.1%) | 9/22 (40.9%) | 0/22 (0.0%) | 9/22 (40.9%) |
| occlusion sev3 | 22 | 1/22 (4.5%) | 15/22 (68.2%) | 6/22 (27.3%) | 0/22 (0.0%) | 7/22 (31.8%) |
| occlusion sev4 | 22 | 0/22 (0.0%) | 21/22 (95.5%) | 1/22 (4.5%) | 0/22 (0.0%) | 1/22 (4.5%) |
| occlusion sev5 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| reduced_fov sev1 | 22 | 0/22 (0.0%) | 13/22 (59.1%) | 9/22 (40.9%) | 0/22 (0.0%) | 9/22 (40.9%) |
| reduced_fov sev2 | 22 | 0/22 (0.0%) | 16/22 (72.7%) | 6/22 (27.3%) | 0/22 (0.0%) | 6/22 (27.3%) |
| reduced_fov sev3 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |
| reduced_fov sev4 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |
| reduced_fov sev5 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |

Distance and progress (medians), same grouping:

| group | n | median path (m) | median max dist from spawn (m) | stalled (< 1 m from spawn) | stalled AND no collision | median route progress | median best route progress | median time to target (s) |
|---|---|---|---|---|---|---|---|---|
| brightness_contrast sev1 | 22 | 0.95 | 0.69 | 13/22 (59.1%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| brightness_contrast sev2 | 22 | 0.71 | 0.52 | 15/22 (68.2%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| brightness_contrast sev3 | 22 | 0.30 | 0.29 | 22/22 (100.0%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| brightness_contrast sev4 | 22 | 0.30 | 0.29 | 22/22 (100.0%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| brightness_contrast sev5 | 22 | 0.30 | 0.29 | 22/22 (100.0%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| clean clean | 22 | 5.34 | 1.31 | 8/22 (36.4%) | 3/22 (13.6%) | 0.00 | 0.03 | - |
| defocus_blur sev1 | 22 | 5.34 | 1.31 | 9/22 (40.9%) | 3/22 (13.6%) | 0.00 | 0.00 | - |
| defocus_blur sev2 | 22 | 5.60 | 1.30 | 8/22 (36.4%) | 3/22 (13.6%) | 0.03 | 0.03 | - |
| defocus_blur sev3 | 22 | 5.55 | 1.46 | 8/22 (36.4%) | 3/22 (13.6%) | 0.00 | 0.03 | - |
| defocus_blur sev4 | 22 | 6.32 | 1.30 | 8/22 (36.4%) | 3/22 (13.6%) | 0.00 | 0.03 | - |
| defocus_blur sev5 | 22 | 6.31 | 1.46 | 8/22 (36.4%) | 3/22 (13.6%) | 0.00 | 0.03 | - |
| low_illumination sev1 | 22 | 4.98 | 1.45 | 9/22 (40.9%) | 2/22 (9.1%) | 0.00 | 0.02 | - |
| low_illumination sev2 | 22 | 1.46 | 0.64 | 15/22 (68.2%) | 2/22 (9.1%) | 0.00 | 0.00 | - |
| low_illumination sev3 | 22 | 0.32 | 0.30 | 22/22 (100.0%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| low_illumination sev4 | 22 | 0.61 | 0.61 | 16/22 (72.7%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| low_illumination sev5 | 22 | 0.46 | 0.46 | 20/22 (90.9%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| motion_blur sev1 | 22 | 6.07 | 1.42 | 7/22 (31.8%) | 3/22 (13.6%) | 0.03 | 0.05 | - |
| motion_blur sev2 | 22 | 5.34 | 1.45 | 7/22 (31.8%) | 3/22 (13.6%) | 0.09 | 0.09 | - |
| motion_blur sev3 | 22 | 6.09 | 1.48 | 7/22 (31.8%) | 3/22 (13.6%) | 0.00 | 0.02 | - |
| motion_blur sev4 | 22 | 9.21 | 1.47 | 8/22 (36.4%) | 3/22 (13.6%) | 0.00 | 0.07 | - |
| motion_blur sev5 | 22 | 5.62 | 1.46 | 8/22 (36.4%) | 3/22 (13.6%) | 0.02 | 0.05 | - |
| noise sev1 | 22 | 6.16 | 1.49 | 7/22 (31.8%) | 2/22 (9.1%) | 0.00 | 0.03 | - |
| noise sev2 | 22 | 6.27 | 1.54 | 8/22 (36.4%) | 0/22 (0.0%) | 0.00 | 0.02 | - |
| noise sev3 | 22 | 1.29 | 0.87 | 12/22 (54.5%) | 0/22 (0.0%) | -0.04 | 0.00 | - |
| noise sev4 | 22 | 0.77 | 0.73 | 14/22 (63.6%) | 0/22 (0.0%) | -0.01 | 0.00 | - |
| noise sev5 | 22 | 0.49 | 0.49 | 19/22 (86.4%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| occlusion sev1 | 22 | 5.34 | 1.42 | 9/22 (40.9%) | 3/22 (13.6%) | 0.00 | 0.00 | - |
| occlusion sev2 | 22 | 5.34 | 1.29 | 9/22 (40.9%) | 3/22 (13.6%) | 0.00 | 0.00 | - |
| occlusion sev3 | 22 | 5.34 | 0.92 | 12/22 (54.5%) | 4/22 (18.2%) | 0.00 | 0.00 | 89.7 |
| occlusion sev4 | 22 | 1.56 | 0.71 | 13/22 (59.1%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| occlusion sev5 | 22 | 0.32 | 0.29 | 19/22 (86.4%) | 0/22 (0.0%) | 0.00 | 0.00 | - |
| reduced_fov sev1 | 22 | 5.34 | 1.33 | 9/22 (40.9%) | 2/22 (9.1%) | 0.00 | 0.02 | - |
| reduced_fov sev2 | 22 | 3.76 | 1.08 | 11/22 (50.0%) | 2/22 (9.1%) | 0.00 | 0.00 | - |
| reduced_fov sev3 | 22 | 1.38 | 0.69 | 12/22 (54.5%) | 2/22 (9.1%) | 0.00 | 0.00 | - |
| reduced_fov sev4 | 22 | 0.82 | 0.56 | 16/22 (72.7%) | 2/22 (9.1%) | 0.00 | 0.00 | - |
| reduced_fov sev5 | 22 | 0.61 | 0.54 | 20/22 (90.9%) | 2/22 (9.1%) | 0.00 | 0.00 | - |

**Reading the table.**
- Corruptions that degrade color (brightness/contrast, low illumination, noise, occlusion, reduced field of view) raise the collision rate with
  severity, reaching 91-100% at severity 5 for all five. The robot collides almost immediately: at severities 3-5 of brightness/contrast the median path is 0.3 m and every run is stalled.
- Defocus and motion blur are **not** better than clean: 49-50% collisions against 54.5% clean, with a similar stalled rate to clean
  (34-37% against 36%). They are less damaging than the color corruptions because they barely change what the
  color-based detector sees, not because they produce safer navigation. 25 of the blur collisions are false prop collisions; excluding them leaves 42/110 (defocus) and 42/110 (motion)
  collisions, which is a lower bound because those trials ended early. Whether any blur run avoided a collision by moving less is checked against matched
  trajectories for the October 9 update.
- A "no-collision" run is not a good run: in clean runs 3/22 (13.6%) were no-collision *and* stalled.

## 4. Clean-navigation failures: initial diagnosis

### 4.1 Where the 22 clean runs end

| maze | seed | outcome | ended (s) | path (m) | max dist from spawn (m) | cells visited | closest to target (m) | frames target seen | ideal wall-follower needs (s) | primary category |
|---|---|---|---|---|---|---|---|---|---|---|
| M01 | 0 | timeout | 240.0 | 20.6 | 2.25 | 17/100 | 2.00 | 0 | 592 | timeout: perfect wall-follower also needs more than the cap |
| M01 | 1 | timeout | 240.0 | 20.2 | 1.61 | 13/100 | 3.65 | 0 | 770 | timeout: perfect wall-follower also needs more than the cap |
| M02 | 0 | collided | 5.7 | 0.2 | 0.20 | 1/100 | 2.69 | 0 | 334 | collision: warned, still collided (action / geometry) |
| M02 | 1 | timeout | 240.0 | 20.9 | 3.14 | 30/100 | 1.67 | 143 | 429 | timeout: perfect wall-follower also needs more than the cap |
| M03 | 0 | collided | 3.9 | 0.3 | 0.24 | 1/100 | 2.69 | 0 | 472 | collision: warned, still collided (action / geometry) |
| M03 | 1 | collided | 66.3 | 5.6 | 1.26 | 7/100 | 3.40 | 0 | 922 | collision: warned, still collided (action / geometry) |
| M04 | 0 | timeout | 240.0 | 20.4 | 3.00 | 16/100 | 2.43 | 0 | 363 | timeout: perfect wall-follower also needs more than the cap |
| M04 | 1 | timeout | 240.0 | 20.6 | 3.08 | 21/100 | 1.92 | 0 | 844 | timeout: perfect wall-follower also needs more than the cap |
| M05 | 0 | collided | 2.8 | 0.2 | 0.19 | 1/100 | 2.69 | 0 | 170 | collision: warned, still collided (action / geometry) |
| M05 | 1 | collided | 18.0 | 1.5 | 1.30 | 4/100 | 3.33 | 0 | 230 | collision: warned, still collided (action / geometry) |
| M06 | 0 | collided | 3.6 | 0.3 | 0.31 | 1/100 | 2.69 | 0 | 535 | collision: no warning before impact (perception blind) |
| M06 | 1 | collided | 3.3 | 0.3 | 0.28 | 1/100 | 4.34 | 0 | 687 | collision: no warning before impact (perception blind) |
| M07 | 0 | timeout | 240.0 | 5.3 | 0.05 | 1/64 | 2.04 | 2799 | 301 | timeout: spin-lock (floor read as wall) |
| M07 | 1 | timeout | 240.0 | 5.3 | 0.05 | 1/64 | 4.59 | 0 | 453 | timeout: spin-lock (floor read as wall) |
| M08 | 0 | timeout | 240.0 | 20.1 | 2.19 | 8/81 | 1.30 | 0 | 72 | timeout: had time, did not arrive (search / target approach) |
| M08 | 1 | collided | 54.6 | 4.7 | 1.89 | 8/81 | 3.11 | 66 | 687 | false collision: clutter prop (non-physical, verified) |
| M09 | 0 | collided | 53.8 | 4.5 | 2.28 | 8/64 | 2.06 | 0 | 265 | collision: warned, still collided (action / geometry) |
| M09 | 1 | collided | 163.9 | 14.0 | 3.33 | 20/64 | 1.46 | 0 | 234 | false collision: clutter prop (non-physical, verified) |
| M10 | 0 | collided | 83.5 | 6.8 | 1.32 | 10/64 | 0.94 | 291 | 260 | false collision: clutter prop (non-physical, verified) |
| M10 | 1 | timeout | 240.0 | 20.8 | 3.79 | 20/64 | 2.45 | 0 | 543 | timeout: perfect wall-follower also needs more than the cap |
| M11 | 0 | timeout | 240.0 | 5.3 | 0.05 | 1/64 | 2.04 | 3434 | 93 | timeout: spin-lock (floor read as wall) |
| M11 | 1 | collided | 13.4 | 1.2 | 1.14 | 3/64 | 3.99 | 0 | 342 | collision: warned, still collided (action / geometry) |

"Cells visited" is out of the maze's cell count (mazes 1-6 are 10x10, maze 8 is 9x9, mazes 7 and 9-11 are 8x8).
"Ideal wall-follower needs" is defined in 4.2. Category rules are listed in 4.6.

### 4.2 The time cap is a hard ceiling

Every generated maze is a perfect maze, so a right-hand wall follower walks an Euler tour of it and reaches the target, but slowly.
`eval/budget_ceiling.py` simulates an *ideal* follower on the actual (maze, seed) configurations (no perception errors, no collisions, no time lost
searching for a wall); it is a lower bound on the time the real controller needs. Its spawn model reproduces the logged
start and target positions in 22/22 clean trials. Speed and turn time come from the E-puck's geometry and the fixed
5 rad/s wheel command (0.1025 m/s forward; a one-wheel 90-degree pivot takes about 0.8 s), not from measurements in Webots.

| time cap | configurations a perfect wall follower finishes |
|---|---|
| 240 s (current) | 5/22 (23%) |
| 400 s | 11/22 (50%) |
| 600 s | 17/22 (77%) |
| 900 s | 21/22 (95%) |

The median ideal time is 396 s; a robot that already knew the route would need a median of 127 s. So with the
current cap and a wall-following strategy, success is capped near 23% **even with perfect perception and control**. The real
controller is far below that bound: in the non-spin-lock timeout runs it traveled 20.1-20.9 m in 240 s but visited only 8-30 distinct cells, i.e. it loops.

### 4.3 Collisions: perception or action?

For each clean collision, did the perception raise any evasive warning (`wall_ahead`, `wall_left`, `wall_front_right`) in the 3 s before impact?
The ground-truth wall clearance is used here for diagnosis only.

| maze | seed | collided at (s) | any evasive warning in last 3 s | clearance at first warning (cm) | margin left at first warning (cm) | clearance at impact (cm) | nearest clutter prop at impact (cm) |
|---|---|---|---|---|---|---|---|
| M02 | 0 | 5.7 | yes | 10.7 | 7.0 | 4.7 | 431.9 |
| M03 | 0 | 3.9 | yes | 15.0 | 11.3 | 3.9 | 216.1 |
| M03 | 1 | 66.3 | yes | 9.9 | 6.2 | 3.7 | 205.6 |
| M05 | 0 | 2.8 | yes | 6.2 | 2.5 | 4.0 | 153.3 |
| M05 | 1 | 18.0 | yes | 6.7 | 3.0 | 3.9 | 171.5 |
| M06 | 0 | 3.6 | NO | - | - | 3.9 | 374.8 |
| M06 | 1 | 3.3 | NO | - | - | 3.7 | 107.4 |
| M08 | 1 | 54.6 | NO | - | - | 21.8 | 11.1 |
| M09 | 0 | 53.8 | yes | 11.7 | 8.0 | 3.9 | 181.0 |
| M09 | 1 | 163.9 | NO | - | - | 12.9 | 10.0 |
| M10 | 0 | 83.5 | NO | - | - | 21.8 | 10.7 |
| M11 | 1 | 13.4 | yes | 11.3 | 7.6 | 3.9 | 188.8 |

Among the 7 collisions that were warned: median clearance at the first warning 10.7 cm, i.e. a median margin of 7.0 cm above the 3.7 cm body radius (2.5-11.3 cm). At full forward speed (0.1025 m/s) that is about 0.7 s to contact (range 0.2-1.1 s), against about 0.8 s for the controller's one-wheel 90-degree pivot.

Collisions within 10 s of spawn: 5/12.

- **Warned but still collided (7 runs).** The first warning fires at a median clearance of 10.7 cm from
  the wall surface. The robot's body radius is 3.7 cm, so the median margin left is **7.0 cm** (range 2.5-11.3 cm),
  about 0.7 s to contact at full forward speed (range 0.2-1.1 s; assumes a straight approach).
  The controller's evasive turn is a one-wheel pivot that takes about 0.8 s and swings the body outward about 2.6 cm further than turning in
  place would. This is consistent with the warning arriving too late for the maneuver, but the pivot geometry is a hypothesis we have not yet tested. 5 of the 12 clean collisions happen
  within 10 s of spawn after under 0.3 m of travel: the robot starts at a cell center about 0.25 m from the walls facing a random heading.
- **No warning (2 runs, both maze 6).** All zone densities stay near zero for the whole trial; the wall's rendered color
  falls outside the detector's band. This matches the pixel-level analysis in `problem.md`.
- **False collisions with clutter props (3 runs: maze 8 seed 1, maze 9 seed 1, maze 10 seed 0).** At impact the robot is 10.0-11.1 cm from a clutter
  box's center (a 5.5 cm half-width plus the 3.7 cm body radius gives about 9.2 cm at contact), no wall is within 8 cm, both wheels are at full speed, and the proximity sensors read
  290-330 against the threshold of 250. The generator comments claim such props "can never register on a proximity sensor". We tested this in Webots
  (`eval/diagnostics/prop_collision_check/run.py`, headless): the robot drives at full speed straight at a clutter box built from the generator's own template, a real wall segment, or nothing.

  | world | final x (m) | max proximity reading | collision flag first fires | robot stopped by the object? |
  |---|---|---|---|---|
  | clutter box at x = -1.25 | -1.963 | 2426 | t = 9.25 s at x = -1.156 | **no, passed through** |
  | real wall at x = -1.25 | -1.188 | 535 | t = 9.60 s at x = -1.191 | yes |
  | nothing (arena wall at x = -2.0) | -1.963 | 430 | t = 17.34 s at x = -1.965 | no |

  The prop is **not physical** (the robot drives through it and ends where the empty run ends) yet the sensors spike to about 2,400 as the robot passes through it, so the `ps > 250` flag fires
  and the trial ends. The flag fires at 9.4 cm from the box's center, matching the 10-11 cm seen in the real trials. These 3 clean collisions are therefore not navigation failures, and
  the wall detector's blindness to the props does not matter for them; the robot would have continued.

### 4.4 Timeouts

- **Spin-lock (3 runs: maze 7 both seeds, maze 11 seed 0).** The robot turns in place for the whole 240 s, staying within 5 cm of its spawn; `wall_ahead` is true for
  99.99% of frames because the floor's color falls inside the wall's color band. It counts as "no collision" in the old measure. In maze 7 seed 0 and maze 11 seed 0 the target is visible for 2,799 and 3,434 frames but is never acted on.
- **Perfect wall follower also needs more than the cap (6 runs).** These would not finish in 240 s even without any perception or control error.
- **Had time, did not arrive (1 run: maze 8 seed 0).** An ideal follower needs 72 s here, but the robot covered 20 m in 240 s and visited only 8 of 81 cells: a loop trap.

### 4.5 Target detection and approach

The target is seen (at least 50 red pixels) in 5 of 22 clean runs (6733 of 89775 logged frames), and **none** of the 22 runs
gets within 0.3 m of it. Detection is not the only issue: in the spin-lock runs the target is seen thousands of times but the target-seeking branch only runs when
no wall is detected and no wall is on the right. In maze 2 seed 1 the target is seen for 143 frames and never approached (closest 1.67 m). Some detections in maze 10 may be the red-hued
clutter prop documented earlier rather than the target.

### 4.6 Summary by failure type

| Failure type | Clean runs | What the logs show |
|---|---|---|
| Obstacle detection: floor read as wall (spin-lock) | 3 | maze 7 (both seeds), maze 11 seed 0; stays within 5 cm of spawn |
| Obstacle detection: no warning (color mask blind) | 2 | maze 6, both seeds; densities near zero throughout |
| **False collision** (clutter prop; not a navigation failure) | 3 | maze 8 s1, maze 9 s1, maze 10 s0; robot passes through the prop but the sensors trip the flag; true outcome unknown |
| Action selection / geometry: warned, still collided | 7 | maze 2 s0, 3 s0, 3 s1, 5 s0, 5 s1, 9 s0, 11 s1; median margin at first warning 7.0 cm |
| Time cap / search: a perfect follower also needs more than 240 s | 6 | maze 1 (both), 2 s1, 4 (both), 10 s1 |
| Search / target approach: had time, did not arrive | 1 | maze 8 s0; loop trap, 8/81 cells |
| **Total** | **22** | |

Category rules are heuristics over the logs (ground-truth clearance and pose are used for diagnosis only, never as controller input):
collision, no warning: none of the three evasive flags true in the 3 s before impact; collision, warned: one of them true in that window;
clutter: impact within 15 cm of a clutter prop's center and no wall within 8 cm (checked first); spin-lock: never farther than 1 m from spawn
and `wall_ahead` true in over 50% of frames. The attributions for mazes 3, 5, 6 and 7, for maze 11 seed 0, and for maze 10 seed 0 (previously attributed to chasing the prop) are consistent with the earlier
pixel-level analysis in `problem.md` and `RESULTS.md`; maze 8 seed 1 and maze 9 seed 1 are new, and the remaining runs (e.g. maze 11 seed 1) have not been examined at pixel level.

## 5. What this implies and proposed next step

1. The low success rate is not one problem. With the 240 s cap, success is bounded near 23% even for a flawless wall follower, so the cap
   must be revisited alongside any controller change. Whichever cap we choose has to be fixed and reported before final evaluation.
2. **Diagnostic (October 9 milestone):** give the *existing* controller correct obstacle and target observations from the simulator, at a longer time cap, to
   separate perception failures from controller failures. This will be labeled a diagnostic and never used as input to the vision-only method. The results above predict that time
   cap, target-approach logic and evasive-turn geometry will matter even with perfect perception.
3. If the diagnostic still fails, fix the controller first (target approach, reverse/back-off, in-place turns, time budget), then replace the perception module with a learned
   segmentation model supervised by simulator masks, keeping the controller fixed.

## 6. Open items and decisions

- **Videos:** clean-vs-corrupted comparison videos are not yet included (placeholders in `RESULTS.md`).
- **Collision rule (needs a decision):** the collision flag (`any ps > 250`) fires on clutter props that do not physically block the robot. Proposed fix: count a collision only when a ground-truth wall
  is also within about 8 cm (evaluation-only, never a controller input), keep the props as visual distractors, and rerun the 50 affected trials (43 Baseline 1, 7 Baseline 2).
  Alternative: remove the props from the development mazes.
- **Baseline 2 rerun:** the 9 unfinished trials need to be rerun before Baseline 2 numbers are final.
- **Real-robot platform:** not yet identified; needs to be settled during the first milestone.
- **Noise reproducibility:** the noise corruption is not seeded, so noise trials are not bit-reproducible; to be fixed before the final sweep.

## 7. Appendix: Baseline 2 (relative saturation floor)

Same 792 trials, same scoring. Baseline 2 collides more than Baseline 1 (700/792 against 581/792) and converts most of Baseline 1's timeouts into collisions;
see `problem.md` for the diagnosis (its 25th-percentile saturation floor cuts genuine wall pixels in most mazes). Its target-reached count is 0/792.

### 7.1 Pooled over severity

| group | n | target reached | collided | timeout | unfinished | no-collision (reached + timeout) |
|---|---|---|---|---|---|---|
| brightness_contrast | 110 | 0/110 (0.0%) | 88/110 (80.0%) | 22/110 (20.0%) | 0/110 (0.0%) | 22/110 (20.0%) |
| clean | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| defocus_blur | 110 | 0/110 (0.0%) | 93/110 (84.5%) | 17/110 (15.5%) | 0/110 (0.0%) | 17/110 (15.5%) |
| low_illumination | 110 | 0/110 (0.0%) | 105/110 (95.5%) | 2/110 (1.8%) | 3/110 (2.7%) | 2/110 (1.8%) |
| motion_blur | 110 | 0/110 (0.0%) | 91/110 (82.7%) | 13/110 (11.8%) | 6/110 (5.5%) | 13/110 (11.8%) |
| noise | 110 | 0/110 (0.0%) | 104/110 (94.5%) | 6/110 (5.5%) | 0/110 (0.0%) | 6/110 (5.5%) |
| occlusion | 110 | 0/110 (0.0%) | 102/110 (92.7%) | 8/110 (7.3%) | 0/110 (0.0%) | 8/110 (7.3%) |
| reduced_fov | 110 | 0/110 (0.0%) | 98/110 (89.1%) | 12/110 (10.9%) | 0/110 (0.0%) | 12/110 (10.9%) |

| group | n | median path (m) | median max dist from spawn (m) | stalled (< 1 m from spawn) | stalled AND no collision | median route progress | median best route progress | median time to target (s) |
|---|---|---|---|---|---|---|---|---|
| brightness_contrast | 110 | 2.75 | 0.72 | 64/110 (58.2%) | 13/110 (11.8%) | 0.00 | 0.00 | - |
| clean | 22 | 2.96 | 0.67 | 14/22 (63.6%) | 3/22 (13.6%) | 0.00 | 0.00 | - |
| defocus_blur | 110 | 2.48 | 0.69 | 74/110 (67.3%) | 16/110 (14.5%) | 0.00 | 0.00 | - |
| low_illumination | 110 | 0.50 | 0.45 | 88/110 (80.0%) | 0/110 (0.0%) | 0.00 | 0.00 | - |
| motion_blur | 110 | 2.85 | 0.70 | 68/110 (61.8%) | 11/110 (10.0%) | 0.00 | 0.00 | - |
| noise | 110 | 0.73 | 0.66 | 79/110 (71.8%) | 3/110 (2.7%) | 0.00 | 0.00 | - |
| occlusion | 110 | 0.91 | 0.56 | 85/110 (77.3%) | 8/110 (7.3%) | 0.00 | 0.00 | - |
| reduced_fov | 110 | 0.79 | 0.58 | 81/110 (73.6%) | 11/110 (10.0%) | 0.00 | 0.00 | - |

### 7.2 By severity (outcomes)

| group | n | target reached | collided | timeout | unfinished | no-collision (reached + timeout) |
|---|---|---|---|---|---|---|
| brightness_contrast sev1 | 22 | 0/22 (0.0%) | 17/22 (77.3%) | 5/22 (22.7%) | 0/22 (0.0%) | 5/22 (22.7%) |
| brightness_contrast sev2 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| brightness_contrast sev3 | 22 | 0/22 (0.0%) | 18/22 (81.8%) | 4/22 (18.2%) | 0/22 (0.0%) | 4/22 (18.2%) |
| brightness_contrast sev4 | 22 | 0/22 (0.0%) | 17/22 (77.3%) | 5/22 (22.7%) | 0/22 (0.0%) | 5/22 (22.7%) |
| brightness_contrast sev5 | 22 | 0/22 (0.0%) | 17/22 (77.3%) | 5/22 (22.7%) | 0/22 (0.0%) | 5/22 (22.7%) |
| clean clean | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| defocus_blur sev1 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| defocus_blur sev2 | 22 | 0/22 (0.0%) | 18/22 (81.8%) | 4/22 (18.2%) | 0/22 (0.0%) | 4/22 (18.2%) |
| defocus_blur sev3 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| defocus_blur sev4 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| defocus_blur sev5 | 22 | 0/22 (0.0%) | 18/22 (81.8%) | 4/22 (18.2%) | 0/22 (0.0%) | 4/22 (18.2%) |
| low_illumination sev1 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 1/22 (4.5%) | 2/22 (9.1%) | 1/22 (4.5%) |
| low_illumination sev2 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 1/22 (4.5%) | 1/22 (4.5%) | 1/22 (4.5%) |
| low_illumination sev3 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| low_illumination sev4 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| low_illumination sev5 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| motion_blur sev1 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| motion_blur sev2 | 22 | 0/22 (0.0%) | 18/22 (81.8%) | 4/22 (18.2%) | 0/22 (0.0%) | 4/22 (18.2%) |
| motion_blur sev3 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| motion_blur sev4 | 22 | 0/22 (0.0%) | 18/22 (81.8%) | 1/22 (4.5%) | 3/22 (13.6%) | 1/22 (4.5%) |
| motion_blur sev5 | 22 | 0/22 (0.0%) | 17/22 (77.3%) | 2/22 (9.1%) | 3/22 (13.6%) | 2/22 (9.1%) |
| noise sev1 | 22 | 0/22 (0.0%) | 18/22 (81.8%) | 4/22 (18.2%) | 0/22 (0.0%) | 4/22 (18.2%) |
| noise sev2 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |
| noise sev3 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| noise sev4 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| noise sev5 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| occlusion sev1 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| occlusion sev2 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| occlusion sev3 | 22 | 0/22 (0.0%) | 21/22 (95.5%) | 1/22 (4.5%) | 0/22 (0.0%) | 1/22 (4.5%) |
| occlusion sev4 | 22 | 0/22 (0.0%) | 22/22 (100.0%) | 0/22 (0.0%) | 0/22 (0.0%) | 0/22 (0.0%) |
| occlusion sev5 | 22 | 0/22 (0.0%) | 21/22 (95.5%) | 1/22 (4.5%) | 0/22 (0.0%) | 1/22 (4.5%) |
| reduced_fov sev1 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| reduced_fov sev2 | 22 | 0/22 (0.0%) | 19/22 (86.4%) | 3/22 (13.6%) | 0/22 (0.0%) | 3/22 (13.6%) |
| reduced_fov sev3 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |
| reduced_fov sev4 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |
| reduced_fov sev5 | 22 | 0/22 (0.0%) | 20/22 (90.9%) | 2/22 (9.1%) | 0/22 (0.0%) | 2/22 (9.1%) |

## 8. Reproducing these numbers

Code versions: the two sweeps were run with the controller at `015dee0` (which checked success before collision on a step; the logs contain no run
where the two coincide, so re-scoring is unaffected). Scoring and reporting code: `main` at `72d9b26`, plus `eval/budget_ceiling.py`,
`eval/diagnose_clean.py` and this document (to be committed; hash to be filled in).
Runs: `eval/results/baseline1_full_corruption_sweep/`, `eval/results/baseline2_full_corruption_sweep/` (created by `eval/run_baseline_comparison.sh`, `--sim-timeout 240`, seeds 0 and 1).

```bash
python eval/report.py --run baseline1_full_corruption_sweep baseline2_full_corruption_sweep --by overall corruption corruption_severity maze
python eval/diagnose_clean.py --run baseline1_full_corruption_sweep
python eval/budget_ceiling.py --caps 240 400 600 900
python eval/diagnostics/prop_collision_check/run.py   # Webots: do clutter props block the robot / trip the collision flag?
```
