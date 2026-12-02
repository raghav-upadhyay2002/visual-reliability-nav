# Round 2: predictor vs OOD vs "just know the corruption"

Same data, folds, labels (H = 2 s), warnings and false-alarm rules as round 1. New: reduced_fov pictures are **stretched** (no black borders; checked: 0 black columns), OOD models trained on **50,000 clean pictures** per fold (the `_clean.jpg` frames of all runs of the 3 training maze groups + clean runs), **5 seeds** for every learned method (OOD-KL, OOD-AE, both of ours; also for random), and two new checks (below). Numbers: mean over seeds (min-max over seeds). Intervals in `tables.md`, 95% bootstrap over mazes.

## Table 1: main result (31 collisions, 127 close calls)
"Warned" = alarm ON in the 2 s before impact and ON for >= 1 s. Shares are at the **same** reached false-alarm rate (interpolated). Timing AUC = in each collided run, last 2 s before impact vs earlier pictures of that run (0.5 = no sense of timing); 31 collisions, 127 close calls.

| method | warned at 1 FA/min | warned at 2 FA/min | timing AUC, collisions | timing AUC, close calls |
|---|---|---|---|---|
| Random | 3% (0-6) | 6% (3-10) | 0.50 (0.48-0.53) | 0.52 (0.50-0.54) |
| Blocked rule | not reached (6.1/min) | not reached | 0.34 | 0.33 |
| **Corruption-only** (oracle) | **30%** | **35%** | 0.50 | 0.50 |
| OOD-KL | 6% (3-9) | 10% (10-10) | 0.45 (0.43-0.48) | 0.45 (0.43-0.47) |
| OOD-AE | not reached | 3% (3-4) | 0.52 (0.48-0.54) | 0.55 (0.53-0.58) |
| Ours: picture | 20% (16-25) | 28% (23-33) | **0.64** (0.59-0.70) | **0.61** (0.56-0.66) |
| Ours: picture + signals | 18% (13-25) | 30% (20-38) | **0.70** (0.68-0.73) | **0.66** (0.64-0.69) |

95% intervals over mazes (1 / 2 per min): corruption-only 14-46 / 21-49%, ours 6-37 / 14-49%, OOD-KL 0-14 / 0-20%.

False alarms per minute per corruption for the same thresholds (target rates 1 and 2; these are the raw thresholds, so the sums differ a little from the exact 1 and 2 above):

| method (target) | reached | clean | low_ill | bri_con | noise | mot_blur | defocus | occl | red_fov |
|---|---|---|---|---|---|---|---|---|---|
| Random (1) | 0.96 | 1.1 | 0.9 | 1.0 | 1.0 | 1.0 | 0.9 | 0.9 | 1.1 |
| Corruption-only (1) | 0.77 | 0 | 0 | 0 | 0 | 0 | 0.9 | 1.4 | 6.1 |
| OOD-KL (1) | 1.11 | 0 | 0 | 0.1 | 0 | 0 | 0 | 6.0 | 0.1 |
| OOD-AE (1) | 1.75 | 1.3 | 0 | 1.6 | 1.4 | 0.1 | 0.2 | 7.1 | 0.5 |
| Ours picture (1) | 1.55 | 2.7 | 0.3 | 1.5 | 1.1 | 2.7 | 2.3 | 0.9 | 4.3 |
| Ours pic+signals (1) | 1.29 | 2.7 | 0.4 | 0.8 | 1.2 | 2.1 | 1.4 | 0.9 | 4.2 |
| Corruption-only (2) | 1.20 | 0 | 0 | 0 | 0 | 3.4 | 0.9 | 1.4 | 6.1 |
| OOD-KL (2) | 1.97 | 0.1 | 0 | 0.5 | 0 | 0.1 | 0 | 10.4 | 0.1 |
| OOD-AE (2) | 2.86 | 1.8 | 0 | 2.3 | 2.1 | 0.4 | 0.7 | 11.1 | 1.8 |
| Ours picture (2) | 2.40 | 4.3 | 0.4 | 2.1 | 2.1 | 4.2 | 3.6 | 1.4 | 6.4 |
| Ours pic+signals (2) | 2.09 | 4.2 | 0.8 | 1.6 | 1.9 | 3.3 | 2.3 | 1.5 | 6.3 |

(Blocked rule: 6.1 reached; 18.4 in defocus, 13.2 in noise, 5.9 in motion blur, 0 elsewhere.)

## Does ours beat OOD AND Corruption-only on timing? **Yes, on timing; no, on catching collisions.**
- **Timing: yes.** Ours is above all three in the same maze folds: AUC 0.64 / 0.70 against 0.45 (OOD-KL), 0.52 (OOD-AE), 0.50 (corruption-only; constant, so no timing by construction). Paired differences over mazes, collisions: picture-only minus OOD-AE +0.12 (95% +0.04 to +0.19), minus OOD-KL +0.19 (+0.08 to +0.29), minus corruption-only +0.14 (+0.09 to +0.21); with signals +0.18, +0.25, +0.20, all intervals above 0. Close calls the same direction, the one borderline case is picture-only minus OOD-AE: +0.06 (0.00 to +0.12). So the predictor does track *when* inside a run danger arrives, but the effect is modest (AUC 0.6-0.7), and picture-only vs picture + signals cannot be separated reliably.
- **Catching: no.** Knowing only the corruption (oracle) catches 30% / 35% of collisions at 1 / 2 false alarms per minute, ours 18-20% / 28-30% (intervals overlap heavily). Corruption-only gets 8 of its catches from the 14 reduced_fov collisions (at 6 false alarms/min inside reduced_fov); ours gets about 4-5 of 14 reduced_fov and 5-6 of the 17 others (corruption-only: 2 of 17).
- **OOD:** after the fixes OOD collapses to 3-10%. In round 1 its gains came from the black borders of reduced_fov; with stretched pictures it no longer flags reduced_fov at all (0 of 14). It still fires 6-11 times per minute in occlusion. Training check (clean validation pictures): AE error 0.045 untrained -> 0.0050 (0.0015-0.0132 over folds and seeds; train 0.0021); VIB KL 0.017 -> 30.4 (train 29.4), reconstruction 5,652 vs 5,555 nats on train. As corruption detectors they work only for some corruptions (AUC corrupted vs clean pictures, severity 4-5): occlusion 1.00 / 0.95 (KL / AE), brightness_contrast 0.84 / 0.74, but noise 0.47 / 0.57, motion blur 0.48 / 0.34, defocus 0.48 / 0.34, reduced_fov 0.46 / 0.41, and the AE reads low illumination as *less* unusual (0.13).

## Held-out corruptions (reduced_fov, occlusion, motion_blur, defocus_blur; 30 collisions)
Ours never saw the held-out corruption; OOD never sees any. A = threshold from validation runs without it; B = from validation runs of it. Corruption-only is an oracle that knows each corruption's rate (including the held-out one).

| method | A, target 1: warned [FA/min reached] | matched 2 FA/min, A | matched 2 FA/min, B | timing AUC collisions |
|---|---|---|---|---|
| Random | 3% [0.96] | 6% | 6% | 0.50 |
| Blocked rule | 0% [0.0] | not reached | not reached | 0.33 |
| Corruption-only (oracle) | 20% [0.94] | 22% | not reached (7.9) | 0.50 |
| OOD-KL | 12% [6.8] | not reached | not reached | 0.44 |
| OOD-AE | 13% [6.5] | not reached | not reached | 0.52 |
| Ours: picture | 18% (3-27) [2.2] | 15% (3-23) | 13% (3-20) | 0.60 (0.57-0.64) |
| Ours: picture + signals | 22% (17-27) [2.0] | 23% (17-32) | 14% (8-17) | 0.66 (0.64-0.70) |

Per corruption (picture-only / with signals) timing AUC is 0.60 / 0.64 in reduced_fov, 0.67 / 0.73 in motion_blur, 0.63 / 0.76 in defocus_blur (4 collisions), 0.45 / 0.50 in occlusion (4 collisions). Both OOD models flag nearly every occlusion collision, at about 19 false alarms/min inside occlusion.

## Honest limits
- 31 collisions in 13 mazes (30 held-out, 4 each in occlusion and defocus_blur). Seeds alone move ours by 9-18 points (the min-max ranges in Table 1); mazes by more. Do not read differences of a few points.
- Timing AUC shows the score rises in the last 2 s, not that it is collision-specific (it may follow "near a corner"). Plain wall distance does not do it (blocked rule 0.34); other proxies untested.
- Corruption-only is an oracle with few levels (reaches 0.8-1.2 false alarms/min with one level, mostly reduced_fov 5): a bar, not a method.
- Ours fires also on clean runs (2.7 false alarms/min at target 1, 4.3 at target 2) and in reduced_fov (4-6): it is partly still a "this looks risky" detector.
- My OOD models are small and untuned (12 epochs); a stronger OOD baseline might do better. Label types kept from round 1 (chosen with the black-border pictures); H = 1, 3 and label variants not re-run.

## Checks and re-run
`check_round2.py` passes: slow loops reproduce collisions warned and false alarms of 3 methods, the timing AUC of every collision of 2 methods (all-pairs, no ranking), the corruption-only scores (e.g. reduced_fov 5 = 7 of 60 training runs collided), and no black columns in stretched pictures. Random scores reach their targets (0.96, 1.96).
```
python eval/predictor_vs_ood/round2/build_round2_data.py       # 15 min; round-1 cache must exist
python eval/predictor_vs_ood/round2/run_round2.py main         # about 55 min on the GPU
python eval/predictor_vs_ood/round2/run_round2.py loco         # about 45 min
python eval/predictor_vs_ood/round2/evaluate_round2.py         # about 10 min (the word 'main' = maze folds only)
python eval/predictor_vs_ood/round2/make_round2.py             # tables.md (all tables), results_round2_table1.csv
python eval/predictor_vs_ood/round2/check_round2.py
```
