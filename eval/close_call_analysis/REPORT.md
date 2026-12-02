# Close-call analysis (existing sweep data only)

Target: **close call** = robot centre < 6 cm from a wall. **Collision** = < 4 cm (reported separately). Data: main sweep (its old reduced_fov rows ignored) + reduced-FOV crop sweep = 3,600 runs (2,700 train+val, 900 test). "tv / test" in a table means train+val mazes / test mazes. This analysis uses simulator ground truth (`true_*` columns, `_true.png`) for labelling and diagnosis only; the robot never sees it. Every number below comes from the scripts listed at the end.

**Where the data differs from your description (adapted, nothing guessed):** pictures are in `<run>/images/`, saved every 8 steps (0.51 s, not 0.5 s); the 100 clean runs are in folders without `_0`; the step log has no "blocked" / "backing up" state names, so I read them from the log (blocked = wall < 6 cm straight ahead in a driving state; backing up = both wheel commands negative). Runs under 6 cm: 111 from the step logs (4-digit clearance), 110 from `runs_scored.csv` (clearance rounded to 3 digits, so one run at 0.0596 m rounds up to 0.060). The world files give a camera field of view of 1.4 rad (80 degrees), not 48.

## Findings in short
1. There are **127 close-call events in 111 runs; 31 of them are collisions** (all 31 collided runs). Nearly half (61) are reduced_fov, and reduced_fov is the only corruption whose network wall edge is as good as clean.
2. The "wall looks too far" explanation holds in some mazes, **not on average**. The danger is **not visible** in the bottom-edge error in the seconds before a close call.
3. Only reduced_fov (24 of 30) comes near the target of 30 close calls per held-out corruption on the test mazes. The others have 0 to 9.

## Task 1: how wrong is the wall bottom edge? (severity 5 and clean; all severities in `bottom_edge_error.csv`)
Row error = true bottom row - network bottom row on the 64x48 mask (one row = 4 camera rows). Positive = edge too high = wall looks farther.

| corruption | sev | median row error | columns >= 1 row too high | columns >= 1 row too low | median distance error, walls < 20 cm | walls < 50 cm |
|---|---|---|---|---|---|---|
| clean | 0 | 0 / 0 | 9% / 8% | 11% / 12% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| low_illumination | 5 | -30 / -31 | 0% / 0% | 100% / 100% | -12.9 / -11.7 cm | -18.2 / -19.2 cm |
| motion_blur | 5 | -2 / 0 | 24% / 47% | 66% / 44% | -4.2 / 0.9 cm | -11.4 / 0.0 cm |
| defocus_blur | 5 | -30 / -28 | 6% / 17% | 83% / 69% | -11.6 / -10.0 cm | -17.3 / -12.6 cm |
| occlusion | 5 | -16 / -17 | 15% / 11% | 66% / 71% | -8.0 / -6.8 cm | -11.0 / -10.0 cm |
| noise | 5 | -23 / -25 | 3% / 2% | 82% / 81% | -6.3 / -9.9 cm | -13.2 / -11.8 cm |
| brightness_contrast | 5 | 0 / 0 | 8% / 7% | 13% / 18% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |
| reduced_fov | 5 | 0 / 0 | 12% / 12% | 13% / 14% | 0.0 / 0.0 cm | 0.0 / 0.0 cm |

![bottom edge error](bottom_edge_error.png)

- Your motion-blur-5 observation is real **for some mazes**: train_maze_02 has 83% of columns >= 1 row too high (median +1 row, +3.1 cm for walls < 20 cm). But across the 20 mazes only 6 have a median >= +1 row, while in 10 more than half the columns are too **low** (walls look nearer). On the test mazes motion blur 5 is split: 47% too high, 44% too low.
- With strong blur, noise, occlusion and low light the network often calls almost everything wall (median -16 to -31 rows). Those robots see walls everywhere and time out; they are not the ones that touch walls.
- brightness_contrast and reduced_fov leave the wall edge untouched (same as clean).

## Task 2: close calls
| corruption | runs (tv / test) | collisions | close-call events | runs with a close call | test events: short of 30 by |
|---|---|---|---|---|---|
| clean | 75 / 25 | 0 / 0 | 3 / 0 | 3 / 0 | - |
| low_illumination | 375 / 125 | 0 / 0 | 2 / 0 | 2 / 0 | 30 |
| motion_blur | 375 / 125 | 6 / 2 | 17 / 4 | 16 / 4 | 26 |
| defocus_blur | 375 / 125 | 4 / 0 | 9 / 1 | 8 / 1 | 29 |
| occlusion | 375 / 125 | 2 / 2 | 12 / 9 | 8 / 5 | 21 |
| noise | 375 / 125 | 1 / 0 | 6 / 0 | 6 / 0 | 30 |
| brightness_contrast | 375 / 125 | 0 / 0 | 3 / 0 | 3 / 0 | 30 |
| reduced_fov | 375 / 125 | 10 / 4 | 37 / 24 | 33 / 22 | 6 |
| **all** | 2700 / 900 | 23 / 8 | 89 / 38 | 79 / 32 | |

Each leave-one-corruption-out fold is the held-out row's test column, so **no fold reaches 30**. By severity (all splits) the events are 3 (clean), 5, 12, 16, 42, 49 for severity 1 to 5, and collisions 0, 1, 0, 5, 10, 15. By split: train 57 events (14 collisions), val 32 (9), test 38 (8). At the minimum the robot was in the explore state in 100 of 127 events and turning (wheel commands differ by > 1 rad/s) in 83. Only 5 of the 31 collision events were preceded by backing up.

## Task 3: is the danger visible early?
Measure: bottom-edge error in the centre third of the picture (median row error). Case = picture in the 2 s before a close call; control = picture with no close call in the next 2 s, same corruption, severity and 1 cm distance bin, same split group.

| group | pictures | share >= 2 rows too high, case / control | mean row error, case / control |
|---|---|---|---|
| train+val, all corruptions | 344 | 6% / 7% | -1.50 / -3.57 |
| test, all corruptions | 145 | 17% / 14% | 0.27 / -0.27 |
| test, reduced_fov | 90 | 0% / 2% | -0.09 / -0.02 |
| test, occlusion | 34 | 58% / 49% | 1.41 / 0.67 |
| train+val, motion_blur | 67 | 19% / 12% | 0.44 / -5.02 |

Using all columns or only the outer thirds gives the same answer (pooled shares 15% / 13% and 6% / 5%; 12% / 8% and 7% / 3%, test and train+val). Motion blur and occlusion lean slightly higher before a close call, but from 4 to 16 runs each; reduced_fov shows nothing.

Lead time before the minimum clearance (looking back at most 10 s):

| | close calls | error warning (>= 2 rows, unbroken) | >= 1 s early | navigator blocked | >= 1 s early | median blocked lead |
|---|---|---|---|---|---|---|
| all | 127 | 9 | 6 | 75 | 41 | 1.8 s |
| reduced_fov | 61 | 0 | 0 | 32 | 15 | 0.8 s |
| motion_blur | 21 | 3 | 2 | 13 | 8 | 1.8 s |
| occlusion | 21 | 5 | 4 | 16 | 10 | 2.1 s |
| collisions only | 31 | 2 | 1 | 18 | 12 | 2.7 s |
| test mazes | 38 | 5 | 4 | 23 | 10 | 0.6 s |

![lead times](before_close_calls.png)

The bottom-edge error gives a warning before only 6 of 127 close calls (>= 1 s early). "Blocked" is the better signal (41 of 127 at least 1 s early) but is mostly a last-second one: 34 of the 75 fire within 1 s of the minimum.

## What this means for the next sweep
- The danger is mainly not a wall-distance error. In reduced_fov (61 of 127 events) the edge error equals clean, which fits a robot cutting a corner it cannot see; I did not test that directly. A failure predictor on bottom-edge error alone would miss almost all close calls. Needs a signal that also uses view coverage, steering and map or odometry state.
- 30 close calls per held-out corruption on the test mazes needs about 160 (reduced_fov), 210 (occlusion), 260 (motion_blur) and 425 (defocus_blur) corner-start runs at severity 4 to 5; noise needs about 1,800, brightness_contrast about 7,650, and low_illumination never gets there (no close calls; 100 of 100 runs at severities 4 and 5 time out).
- Proposed: pilot of 80 runs, then 220 corner starts x 2 severities x 4 corruptions = 1,760 runs, about 14.7 simulated hours (3.9 to 7.7 wall-clock hours), pictures every 0.25 s (about 1.2 GB). The per-run rate at corner starts is only an estimate (selected hotspots, probably optimistic): details and code changes in `sweep_plan.md`.
- Decision for you: noise, brightness_contrast and low_illumination cannot reach 30 by adding starts. Either drop those folds from the target or change the target (for example "close call or stuck").

## Method notes
No speck cleaning was applied to the saved masks (the robot cleans the full-size mask; the saved masks are 4x smaller). Distances use `WallScan.to_floor` from `controllers/new_main/wall_scan.py` at the saved size, with the narrower field of view in reduced_fov. Collision = event minimum < 4 cm (31 events, equal to the 31 runs with outcome collided). Events: a new event starts after 1 s above 6 cm.

## Commands (from the repository root; about 8 minutes for the first one, the rest are fast)
```
python eval/close_call_analysis/bottom_edge_error.py     # Task 1; builds cache/ first (3,600 runs), writes bottom_edge_error.csv/.png
python eval/close_call_analysis/close_calls.py           # Task 2; close_calls.csv, close_call_counts.csv, close_call_folds.csv
python eval/close_call_analysis/before_close_calls.py    # Task 3 (needs the other two); *_matched.csv, *_events.csv, .png
python eval/close_call_analysis/sweep_numbers.py         # Task 4 numbers for sweep_plan.md
python eval/close_call_analysis/make_report_tables.py    # the tables above
```
