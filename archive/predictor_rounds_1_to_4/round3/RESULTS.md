# Round 3: placebo, paired catching, label/H choice

**1. Placebo timing about 0.5? Yes for random fake impacts; at the end of a run it is not (ours is far below 0.5, OOD far above).**
**2. Ours beats OOD on catching (paired)? Yes in the maze folds; no on held-out corruptions.**
**3. Did the label/H choice change anything? Yes: both predictors move to "close call, H = 3 s" and improve, but the gain is partly selection luck.**

All from round-2 scores and caches; 5 seeds; intervals are 95% bootstrap over mazes (paired draws in part 2).

## 1. Placebo timing AUC (0.5 = no sense of timing)
Runs without a collision (3,569 runs). Random: 20 fake impacts per run, at least 10 s in (71,380 events). End: the run's end (reached the ball or time limit).

| method | real collisions (31) | fake, random time | fake, end of run (reached ball / time limit) |
|---|---|---|---|
| Random / Corruption-only | 0.50 | 0.50 | 0.50 / 0.50 |
| Blocked rule | 0.34 | 0.41 | 0.24 / 0.49 |
| OOD-KL | 0.45 | 0.54 [0.51-0.57] | **0.94 / 0.50** |
| OOD-AE | 0.52 | 0.55 [0.53-0.57] | 0.70 / 0.49 |
| Ours: picture | **0.64** [0.59-0.71] | 0.50 [0.47-0.52] | 0.24 / 0.51 |
| Ours: picture + signals | **0.70** [0.65-0.75] | 0.52 [0.50-0.53] | 0.22 / 0.51 |

Ours is 0.50-0.52 at random times, against 0.64-0.70 before real impacts, so the round-2 timing signal is not a drift over the run (picture + signals is a hair above 0.5, 0.02). At the end of runs ours is far *below* 0.5 when the robot reaches the ball (its score is lowest there), so the timing effect is not an "end of run looks different" artefact. OOD-KL does the opposite: its score is highest when the robot reaches the ball (0.94), i.e. it flags the ball, not danger.

## 2. Paired catching difference (percentage points warned >= 1 s early, ours minus other)
Same false-alarm rate where both methods reach it; `*` = OOD-AE never gets below 1.7 false alarms/min, so compared at the thresholds chosen for 1/min (OOD runs at about the same or more false alarms, which favours it). Held-out corruptions: OOD runs at 5-8 false alarms/min vs 2-3 for ours (thresholds chosen for the target; also favours OOD).

| ours minus | maze folds 1/min | 2/min | held-out A 1/min | 2/min | held-out B 1/min | 2/min |
|---|---|---|---|---|---|---|
| picture - OOD-KL | +14 [+5,+28] | +18 [+3,+36] | +6 [-12,+26] | +9 [-11,+32] | +2 [-17,+21] | +10 [-10,+32] |
| picture - OOD-AE | +21* [+9,+37] | +24 [+11,+42] | +5 [-13,+26] | +8 [-12,+31] | -5 [-22,+10] | +1 [-17,+14] |
| signals - OOD-KL | +12 [-2,+32] | +20 [+5,+39] | +10 [-2,+26] | +18 [+4,+36] | +3 [-12,+20] | +9 [-9,+30] |
| signals - OOD-AE | +16* [+1,+35] | +26 [+10,+47] | +9 [-5,+26] | +17 [+1,+36] | -3 [-30,+17] | -1 [-30,+24] |

Maze folds: all 8 differences positive, 7 of 8 intervals above 0. Held-out: 13 of 16 positive but only 2 of 16 intervals above 0 (both signals, A, 2/min).
**Against Corruption-only** (oracle), on the 17 collisions that are not reduced_fov: picture +18 [0,+46] / +13 [-9,+49] and signals +15 [-4,+46] / +17 [-3,+50] at 1 / 2 per minute: ours is ahead on the point estimates, intervals touch or include 0. On all 31 collisions ours is behind: picture -9 / -8, signals -11 / -6 (intervals include 0).

## 3. Re-choosing label type and H (validation folds only, H = 2 false-alarm rule for all)
12 configurations x 5 seeds x 5 folds. Rule: collisions warned >= 1 s on the validation folds, mean of 1 and 2/min. Winner for both predictors: **close call, H = 3 s** (checked: the test folds were not used for the choice).

| predictor | validation score | test: warned at 1 / 2 per min | timing AUC | paired vs OOD-KL / OOD-AE at 2/min | vs Corruption-only, all 31 (1 / 2 per min) |
|---|---|---|---|---|---|
| picture, round 2 (close call, H=2) | 0.35 (0.27-0.48) | 20% / 28% | 0.64 | +18 / +24 | -9 / -8 |
| **picture, re-chosen (close call, H=3)** | 0.38 (0.27-0.45) | 26% / 32% | 0.68 | +22 [+6,+40] / +29 [+15,+43] | -4 / -3 |
| picture + signals, round 2 (collision, H=2) | 0.34 (0.23-0.47) | 18% / 30% | 0.70 | +20 / +26 | -11 / -6 |
| **picture + signals, re-chosen (close call, H=3)** | 0.50 (0.37-0.63) | 32% / 43% | 0.74 | +33 [+17,+51] / +40 [+27,+55] | +3 / +8 |

So the main table changes in the direction of ours: all 8 paired differences against OOD now exclude 0, and picture + signals reaches Corruption-only on all 31 collisions (+3 / +8, intervals still include 0, e.g. [-16,+25]). The gain is modest for the picture-only model and its seed ranges overlap.

## Limits
- Selection and test use the same 31 collisions (each validation fold is another model's test fold), and I picked the best of 12 noisy configurations: part of the gain is winner's curse. The winner is also the edge of the grid (H = 3); longer H was not tried.
- Placebo covers only runs without collisions; real collision runs differ in unknown ways. The held-out corruptions were not re-run with the new configurations.
- Checks passed (`check_round3.py`): the placebo AUC of one method/fold recomputed with an all-pairs loop, and the validation counts of one configuration with the round-1 slow loop; the other numbers reuse round-2 code that was checked there.

## Re-run
```
python eval/predictor_vs_ood/round3/placebo.py                 # 3 min
python eval/predictor_vs_ood/round3/paired.py                  # 2 min -> cache/paired.csv
python eval/predictor_vs_ood/round3/run_round3.py              # 50 min GPU: 10 new configurations x 5 seeds x 5 folds
python eval/predictor_vs_ood/round3/select_labels.py select    # validation-only choice
python eval/predictor_vs_ood/round3/select_labels.py test      # test folds of all 12 configurations
python eval/predictor_vs_ood/round3/make_round3.py             # tables.md (all tables)
python eval/predictor_vs_ood/round3/check_round3.py
```
