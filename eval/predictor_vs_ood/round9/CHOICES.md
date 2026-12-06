# Round 9: choices made on TRAIN/VAL data (before any test-maze run)

**Committed 2026-12-06 09:15:12.** Nothing below used a test-maze run of the closed loop. Method choices use the old recordings of the TRAIN mazes of each fold's validation group; thresholds use the 225 train/val corner-start runs without warnings of round 8 (models never saw those mazes). Disclosure: while testing the code I printed test-fold numbers of the frozen model and of the simple rules once; the choice rule (below) was written in [choose_val.py](choose_val.py) before it ran and uses validation data only.

## Units
- **Warning** = as in alarms.py: one when the alarm switches on and then one every 2 s while it stays on. **Warnings per driving minute** counts warnings that fall while the navigator is driving (explore, to ball) per minute of driving. Round 8 counted alarm *starts*; this round counts warnings, so a long alarm costs as much as several short ones (it is what the response pays for: a look every >= 3 s while the alarm is on).
- **False alarm** = a warning not followed by a collision within 2 s. **Warned >= 1 s early** = the alarm was on in the 2 s before the event and had been on >= 1 s (look back at most 10 s). Events = close calls (< 6 cm; collisions are among them) and collisions (< 4 cm). Success = reached the target without collision within the limit.

## A1. Label check ([a1_label_effect.md](a1_label_effect.md))
**The labels were wrong:** the last 3 s of every run that ended by the time limit were labelled "no close call", although the run was cut off. 5,706 of 700,535 old pictures (0.81%; 1.0% of the three danger corruptions at severity 4-5; 5,688 were used as negatives). Fixed: these pictures are neither training nor evaluation negatives ([r9_data.py](r9_data.py)). Effect: the evaluation mask changes AUROC by <= 0.001; models re-trained with the fix (5 seeds, [train_fixed.py](train_fixed.py)) differ from the frozen ones by no more than the seed spread (picture + signals AUROC on the danger corruptions 0.793 vs 0.778, picture only 0.716 vs 0.732). All "ours" below are the re-trained models, seed 0.

## Choices on validation ([val_table.md](val_table.md))
Rule fixed in advance: for each method, a threshold per fold gives 0.75 / 1.5 / 3 warnings per driving minute on the validation pictures; score = mean over the three rates of the % of all events (collisions + close calls, pooled) warned >= 1 s early.
| candidate | score |
|---|---|
| **brightness** (rule-based, chosen) | 24.0 |
| blur | 17.7 |
| logistic regression on signals | 11.5 |
| wall share | 5.2 |
| wall-share rise | 1.6 |
| ours, fixed rule (picture + signals) | 29.2 |
| **ours, relative rule** (chosen) | 29.7 |
- **(a) rule-based intervention = brightness:** score = mean brightness of the 64 x 48 picture (sign chosen on training pictures: **bright = danger**; fold thresholds 96-190), 4-picture moving average.
- **(b) ours = relative rule** (smoothed score minus the median of the run's own smoothed scores over the previous 20 s; [RELATIVE_RULE.md](RELATIVE_RULE.md)). **The margin over the fixed rule is 0.5 points (one event at one rate): a tie.** Its AUROC on validation is lower (0.767 vs 0.897). The pre-set criterion picks it, so it is "ours"; the fixed rule is not run in the closed loop.

## Thresholds for the closed loop ([calibration_closed_loop.md](calibration_closed_loop.md), [thresholds_closed_loop.json](thresholds_closed_loop.json))
One threshold per model (fold) from the 3 train/val mazes of its group, for 0.75 / 1.5 / 3 warnings per driving minute (225 runs of round 8). The relative score has an absolute scale (ours 0.2-0.55); brightness thresholds are 96-190.

## Response (the same for every method; round-8 code, only the monitor layer is extended)
- Look = stand still 0.3 s, **turn in place** (wheels at opposite speeds) 40 degrees towards the side the path bends to, turn back; at most 6 s. A look starts only while the navigator is driving, whenever the warning is on and no look ended in the last 3 s.
- **Resume rule:** after a look the navigator's own wheel commands drive again.
- **Warning still on after a look:** the 40% speed cap stays and the next look is allowed 3 s after the last one ended; no give-up.
- **Clearance:** the look is a turn in place (the robot is round); verified from the logs afterwards (true clearance during looks, diagnostic only).

## Step 2 plan, fixed now
Runs on the 150 test-maze starts, 120 s: ours at 0.75 / 1.5 / 3, brightness rule at 0.75 / 1.5 / 3, random matched to ours at 1.5 (per corruption: onset probability while driving and not driving and warning lengths from ours; matched if looks per driving minute and seconds under the cap per run are both within 20% of ours, else both rates are scaled once). No warning = round 6, ORACLE (diagnostic) = round 7, OOD-KL = round 8.
