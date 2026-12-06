# Relative warning rule for ours (round 9, step A1)

**Fixed on 2026-12-06 08:56:52, before any test-maze data was read for round 9.** Only the 225 train/val no-warning corner-start runs of round 8 were used ([relative_threshold.py](relative_threshold.py), [calibration.md](calibration.md)).

## Rule
- Ours = picture + signals (seed 0); score as in the monitor: every 0.512 s, 4-picture average (= "smoothed score").
- **Relative score** = smoothed score now minus the **median of the same run's smoothed scores over the previous 20 s**. At the start of a run the window is whatever exists; the first picture has no history, so its relative score is 0. The alarm (on at or above the threshold, off after 2 pictures below) and warnings are the monitor's, fed with the relative score.
- Threshold: one per model (fold), from the 3 train/val mazes of its group (models never saw them), the first from the top that reaches **1.5 warnings started per driving minute** (or the one above if closer) - exactly as in round 8.

| model | relative threshold | starts per driving min (train/val) | round-8 fixed threshold |
|---|---|---|---|
| 0 | 0.2014 | 1.52 | 0.2847 |
| 1 | 0.1753 | 1.54 | 0.8815 |
| 2 | 0.0067 | 1.48 | 0.0075 |
| 3 | 0.2497 | 1.52 | 0.9911 |
| 4 | 0.1730 | 1.51 | 0.2291 |

On the 15 train/val mazes the spread of warnings per driving minute between mazes (max / min) is 32.6 for the relative rule (0.1 to 4.4) and infinite for the fixed rule (3 mazes with none): [calibration.md](calibration.md). Thresholds: [thresholds_relative.json](thresholds_relative.json).

## How the rule will be judged (fixed now, before the test mazes are opened)
Test data: (1) the round-5 fresh-test runs on the 5 test mazes (models that never saw the maze; severities 4 and 5), (2) the round-6 no-warning runs on the 5 test mazes (severity 5). Against the round-8 fixed threshold, per set:
- at the committed thresholds: warnings started per driving minute, per maze, spread max / min;
- **at the same warnings per driving minute** (1.5, each rule given a threshold per maze that reaches 1.5 on that maze's runs; test runs are used only for this matching): % of close calls and of collisions warned at least 1 s early (alarm on in the 2 s before the event, counted from the start of the ON stretch, as in round 5);
- timing AUC (score higher in the 2 s before an event than earlier in the same run).

**"Relative rule better" means all of:** the % of close calls warned >= 1 s early at the same rate is higher in both sets; the 95% interval of its difference (bootstrap over the 5 mazes, both sets pooled) is above zero; and the spread across test mazes at the committed thresholds is not larger. Otherwise the answer is "not shown" and no closed loop (step C) is run.
