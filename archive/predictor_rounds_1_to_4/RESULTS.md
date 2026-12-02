# Failure predictor vs OOD detection (offline, existing sweep data only)

Data: the main sweep (old reduced_fov rows dropped) + the reduced-FOV crop sweep = 3,600 runs, 700,535 pictures (0.512 s apart, 99.6 h of driving), **31 collisions** (<4 cm, 13 mazes) and 127 close calls. Nothing was run in Webots; no existing file was changed; nothing committed. Model inputs are only the robot's own picture and log signals; simulator truth builds labels and scores only.

## What was done
- **Folds:** 5 maze groups (each: 1 original test maze + 3 train/val mazes, dealt out so each holds 6-7 collisions). Test on group k, validate on k+1, train on the other 3. Every maze is tested once.
- **Methods** (all use a 4-picture moving average of the score): Random; Blocked rule (score = closeness of `wall_ahead_m`); OOD-KL (VIB, 32-d bottleneck, rebuilds the picture, score = KL; I wrote it because `infer_tools.py` was not given); OOD-AE (score = reconstruction error); Ours picture-only and Ours picture + robot signals (small CNN; last 0.9 s of wheel commands, `wall_ahead_m`, `wall_share`). Both OOD models see only the ~5,000 pictures of the 60 clean runs of the training mazes. Label type (collision or close call within H) was chosen by validation AUC for collisions: close call for picture-only, collision for picture+signals.
- **Warnings:** alarm is ON while the smoothed score >= threshold (one-picture dips ignored); an ON alarm gives a warning at its start and then one every H s. A warning is a **false alarm** unless a collision follows within H (H = 2 s). Rates are per minute over ALL pictures of the test runs, including noise / brightness_contrast / low_illumination. A collision is **warned >= T s early** if the alarm was ON in the H s before it and had been ON for >= T s (lookback at most 10 s). Thresholds are chosen on the validation fold for 0.5 / 1 / 2 false alarms per minute, then applied to the test fold. Error bars: 95% bootstrap over mazes (models not retrained).

## 1. Collisions warned >= 1 s early (H = 2 s, 31 collisions)
Cell: share (count) [false alarms per minute really reached on the test mazes]; median lead time of the warned ones.

| method | target 0.5 | target 1 | target 2 |
|---|---|---|---|
| Random | 0% (0) [0.49] | 0% (0) [0.97] | 3% (1) [1.98]; 0.9 s |
| Blocked rule | 13% (4) [6.1]; 8.0 s | same | same |
| OOD-KL | 16% (5) [0.69]; 10 s | 19% (6) [1.13]; 10 s | 32% (10) [1.98]; 10 s |
| OOD-AE | 10% (3) [1.30]; 10 s | 10% (3) [1.72]; 10 s | 19% (6) [2.45]; 8.7 s |
| Ours, picture | 23% (7) [0.50]; 2.9 s | 26% (8) [1.43]; 4.5 s | 55% (17) [3.16]; 10 s |
| Ours, picture + signals | 23% (7) [0.83]; 2.4 s | 35% (11) [1.61]; 5.7 s | 61% (19) [3.01]; 5.7 s |

The methods did not land exactly on the target, so the fair comparison is at the **same reached rate** (curves interpolated, plot below; 95% interval in brackets):

| method | 1 false alarm / min | 2 false alarms / min |
|---|---|---|
| OOD-KL | 19% (3-41) | 32% (12-58) |
| OOD-AE | not reached (it ran 1.1-4.5) | 14% (2-34) |
| Blocked rule | not reached (always 6.1) | not reached |
| Ours, picture | 25% (9-44) | 38% (19-58) |
| Ours, picture + signals | 26% (8-45) | 44% (29-60) |

Same, original 5 test mazes only (8 collisions) at target 1: picture 3, signals 2, OOD-KL 2, OOD-AE 1, blocked 2, random 0 (of 8). Close calls (127, secondary, thresholds still set by collision false alarms), target 1: OOD-KL 28%, picture 28%, signals 24%, OOD-AE 15%, blocked 9%, random 1%.

![caught vs false alarms](collisions_caught.png)

## 2. Unseen corruptions (reduced_fov, occlusion, motion_blur, defocus_blur; 30 collisions)
Our predictors never saw the held-out corruption in training; OOD never sees any. Tested only on its runs. **A** = threshold set on validation runs without it; **B** = threshold set on validation runs of it (training still blind). Target 1 / min, share (count) [reached rate]:

| method | A | B |
|---|---|---|
| Random | 0% (0) [0.95] | 0% (0) [0.95] |
| Blocked rule | 0% (0) [0.0] | 3% (1) [6.7] |
| OOD-KL | 33% (10) [2.89] | 7% (2) [4.65] |
| OOD-AE | 13% (4) [3.74] | 17% (5) [6.52] |
| Ours, picture | 17% (5) [1.53] | 10% (3) [2.83] |
| Ours, picture + signals | 7% (2) [1.39] | 13% (4) [1.89] |

OOD-KL's 10 catches in A are mostly reduced_fov (8 of 14) at **15.9 false alarms/min** there (the black borders make every picture "unusual", the alarm is simply always on). Per corruption, ours caught collisions only in motion_blur (2 of 8) and reduced_fov (3 of 14, picture-only); none in occlusion (4) or defocus_blur (4).

## 3. Honest reading
- **In-distribution, our predictors are ahead of OOD at the same false-alarm rate, but not significantly** (e.g. 44% vs 32% at 2/min; the intervals overlap). The same predictor trained with other random seeds moved by a lot (picture-only at target 1: 8, 11, 14 of 31; at the same time it reached 1.4-2.3 false alarms/min), so picture-only vs picture+signals cannot be separated. Horizons 1 and 3 give a noisy, non-monotone picture (table in `tables.md`).
- **For unseen corruptions the claim is not supported.** In B every method catches only 0-5 of 30, at reached rates that differ (1.9-6.7/min), and there is no pattern; in A the method with the most catches (OOD-KL) pays 2.9/min overall and 15.9/min on reduced_fov.
- Where the catches come from (target 1): OOD-KL 5 of its 6 are reduced_fov collisions; ours: 6 of 14 reduced_fov and 2 (picture) / 5 (signals) of the 17 others. Test false alarms per minute at target 1 are 8-12 in reduced_fov for all four learned methods and mostly 0-2 elsewhere (occlusion: 2.5 for OOD-KL, 5.3 for OOD-AE), so part of every learned method is a corruption detector.
- The blocked rule saturates: with noise / defocus / motion blur the network calls everything wall, so `wall_ahead_m` is small all the time (6-18 false alarms/min there) and no threshold reaches 2/min.
- Median lead times are inflated by alarms that are on for long (10 s is the cap); they cost false alarms, but read them with that in mind. T = 2 s at H = 2 s means "ON for the whole window".
- Tiny numbers: 31 collisions (30 unseen, 4 in each of occlusion and defocus_blur, 8 in the test mazes), one 4-maze fold each; models are trained once per fold (plus 2 extra seeds for the two predictors only). OOD got 5k clean pictures, which may under-train it; I did not try more.

## Checks and re-run
Counts match the earlier report (31 collisions, 127 events). A random score reaches its target rate (0.97 for target 1). The vectorised alarm code equals a slow picture-by-picture loop (`check_alarms_bruteforce.py`, also on the table numbers of 3 methods); `test_alarms.py` passes.
```
python eval/predictor_vs_ood/build_dataset.py              # 10 min, writes cache/ (6.5 GB)
python eval/predictor_vs_ood/run_experiments.py main       # about 25 min on the GPU
python eval/predictor_vs_ood/run_experiments.py loco
python eval/predictor_vs_ood/run_experiments.py seeds
python eval/predictor_vs_ood/evaluate.py main; python eval/predictor_vs_ood/evaluate.py loco; python eval/predictor_vs_ood/evaluate.py seeds
python eval/predictor_vs_ood/make_results.py               # tables.md (all tables), collisions_caught.png
python eval/predictor_vs_ood/test_alarms.py; python eval/predictor_vs_ood/check_alarms_bruteforce.py
```
