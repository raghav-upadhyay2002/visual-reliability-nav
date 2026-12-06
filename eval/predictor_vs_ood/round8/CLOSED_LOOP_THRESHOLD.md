# Ours' closed-loop threshold (round 8, step 1)

**Fixed on 2026-12-05, before any round-8 run on a test maze.** The frozen setup and its thresholds are not changed; this is a second threshold file, used only for round 8's closed loop: [thresholds_closed_loop.json](thresholds_closed_loop.json).

## Rule
- Data: 225 runs without warnings on the 15 train/val mazes, 5 corner starts each, reduced_fov, occlusion and motion_blur at severity 5, 120 s ([calib_run.py](calib_run.py); none crashed). New runs, because the earlier pilot and top-up have corner starts on these mazes for reduced_fov only.
- Ours = picture + robot signals, seed 0. Score as in the monitor: every 0.512 s, 4-picture average, the monitor's alarm rule.
- One threshold per model, from the 3 train/val mazes of its test fold, which that model never trained or validated on.
- Target: **1.5 warnings started per minute of driving** (unit chosen by Raghav). Take the first threshold, coming down from the top, that reaches 1.5.

## Result ([calibration.md](calibration.md))

| model | test maze | calibration mazes | frozen threshold (starts per driving min) | **new threshold** (starts per driving min) | alarm on, new |
|---|---|---|---|---|---|
| 0 | 01 | 01, 08, 18 | 0.3829 (1.09) | **0.2847** (1.48) | 11% |
| 1 | 02 | 02, 04, 09 | 0.4424 (1.29) | **0.8815** (1.50) | 4% |
| 2 | 03 | 05, 06, 10 | 0.5462 (0.04) | **0.0075** (1.48) | 8% |
| 3 | 04 | 11, 12, 16 | 0.8170 (1.98) | **0.9911** (1.52) | 2% |
| 4 | 05 | 13, 14, 20 | 0.3439 (1.17) | **0.2291** (1.51) | 6% |
| all | | 15 mazes | (1.07) | (1.50) | 6% |

- **Weak points, known now:** model 2 scores very low on its calibration mazes (99% of pictures below 0.14), so its threshold sits near zero and may not carry over to test maze 03. Three mazes per model is little.
- One threshold for all models was not used: 0.159 would give 3.0, 0.25, 0.43, 1.4 and 2.0 starts per driving minute.
- On these train/val runs the frozen thresholds already started **fewer** than 1.5 warnings per driving minute (1.07); on the test mazes in round 6 they started about 3.

## Why the frozen threshold gave about 5 false warnings per minute in the loop ([why_rate.md](why_rate.md))

**Correction to round 7:** its false warnings per minute counted one extra picture at the end of each alarm. Counted as when the thresholds were chosen: ours live **5.16** (not 5.51), without the response **3.74** (not 4.11). The thresholds above use warnings *started*, which this does not affect.

| the same frozen thresholds on | false warnings per run minute |
|---|---|
| the old validation recordings they were chosen on (all corruptions and severities) | 0.95 |
| the same recordings, only the 3 danger corruptions at severity 5 | 1.82 |
| old recordings of the 5 test mazes, same corruptions and severity | 3.65 |
| round-6 loop on the test mazes, no warnings acted on (fixed starts 4.23, corner starts 3.19) | 3.74 |
| round-6 loop, ours acting | 5.16 |

- **Mostly the choice of data:** the threshold was set on a mix where severity-5 danger corruptions are a small part (about x1.9), and the 5 test mazes give about twice the rate of the validation recordings (x2.0, already visible in the old recordings).
- **The response adds more** (+1.4): the alarm stays on longer once the robot reacts.
- **Not corner starts** (lower than fixed starts) and **not time near walls**: in the loop the rate within 10 cm of a wall (4.1 per minute spent there) is close to the rate elsewhere (3.7).
- These rows are different sets of runs, so the factors are a description, not a controlled split.

## Fixed now for step 2: matching random to ours
Random gets, per corruption, ours' onset probability while driving and while not driving, and warning lengths drawn from ours'. It counts as matched if looks per run minute and seconds under the speed cap per run (3 corruptions pooled) are both within 20% of ours. If not, both rates are scaled once and random is rerun; outcomes play no part in that decision.
