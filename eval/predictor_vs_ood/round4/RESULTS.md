# Round 4: frozen setup, held-out corruptions, and the top-up sweep

**(a) Ours beats OOD on the fresh runs at the same false-alarm rate? Cannot say: the fresh runs do not exist.** The top-up sweep sized under your rule needs 36.7 wall-clock hours (limit 12), so I did not launch it (`eval/corner_starts/TOPUP_PLAN.md`).
**(b) On held-out corruptions, with the frozen setup (existing data)? Weak yes for picture + signals, no for picture-only.** Pooled over the four corruptions, picture + signals beats both OOD models at 2 false alarms/min, with intervals only just above 0 (+24 [+2,+51], +23 [+1,+50] points), and at 1/min and with the other threshold setting (B) nothing is clear. Neither version beats the Corruption-only oracle.

## What was done
1. **Frozen.** Code committed (`f7e4c4f`), then `eval/predictor_vs_ood/FROZEN_SETUP.md` dated 2026-11-28 (`3701fc5`): label = close call (<6 cm) within 3 s; false-alarm window 2 s; both predictors; OOD as in round 2; 4-picture average; metrics = % collisions warned >= 1 s early at 1 and 2 false alarms/min and timing AUC; collisions always next to close calls. No tuning since.
2. **Held-out corruptions, frozen setup** (5 seeds, both predictors retrained without the held-out corruption; OOD, Corruption-only, Random and Blocked scores as in round 2). Below.
3. **Top-up sweep sizing.** Rule: at least 40 close calls per danger corruption over all 20 mazes (old + new), severities 4-5; old-style or corner starts by close calls per simulated hour; limit 120 s for defocus_blur, 60 s otherwise.

| corruption | old events (sev 4-5) | new needed | start type | runs | simulated h | wall-clock h |
|---|---|---|---|---|---|---|
| reduced_fov | 44 | 0 | corner | 0 | 0 | 0 |
| occlusion | 16 | 24 | old-style random starts | 520 | 8.0 | 3.3 |
| motion_blur | 19 | 21 | old-style | 400 | 5.3 | 2.2 |
| defocus_blur | 7 | 33 | old-style | 2,760 | 74.7 | **31.1** |
| total | | | | 3,680 | 88.0 | **36.7** (23-46) |

Without defocus_blur it is 920 runs, 13.3 simulated hours, about 5.5 wall-clock hours. Two things to decide: (i) **reduced_fov gets no new runs** under the rule (it already has 44), so a fresh test would contain no reduced_fov unless a floor of about 20 new events (120 corner runs, +0.5 wall-clock hours) is added; (ii) defocus_blur: its rate rests on 3 old events (1,235-7,486 runs at 80% confidence), and nothing affordable reaches 40. Options are in `TOPUP_PLAN.md`. Step 4 (fresh test) waits for your choice; models for the main setting must then be retrained with weights kept (the held-out models below are already kept in `round4/models/`).

## Held-out corruptions, pooled over the four (30 collisions, 113 close calls), threshold A
Collisions / close calls warned >= 1 s early; FA = false alarms per minute really reached (at the thresholds chosen for 1 / 2). Mean over 5 seeds.

| method | collisions at 1/min | at 2/min | FA reached | close calls at 1/min | at 2/min | timing AUC coll. / close calls |
|---|---|---|---|---|---|---|
| Random | 3% | 6% | 0.96 / 1.94 | 3% | 6% | 0.50 / 0.52 |
| Corruption-only (oracle) | 20% | 23% | 0.94 / 4.83 | 18% | 28% | 0.50 / 0.50 |
| OOD-KL | 12% | 12% | 6.77 / 7.27 | 15% | 15% | 0.44 / 0.46 |
| OOD-AE | 13% | 13% | 6.52 / 7.19 | 16% | 18% | 0.52 / 0.56 |
| Ours: picture | 16% | 23% | 2.52 / 3.84 | 12% | 19% | 0.63 / 0.60 |
| Ours: picture + signals | 23% | 36% | 2.06 / 3.41 | 18% | 28% | 0.68 / 0.69 |

Per corruption, at 2/min [FA/min reached on that corruption], collisions warned (number of collisions); timing AUC picture / signals:

| held-out | Corruption-only | OOD-KL | OOD-AE | ours picture | ours signals | timing AUC (ours) |
|---|---|---|---|---|---|---|
| reduced_fov (14) | 36% [7.6] | 0% [0.1] | 0% [1.6] | 24% [5.6] | 34% [7.4] | 0.57 / 0.65 |
| occlusion (4) | 0% [4.0] | 90% [21] | 95% [20] | 5% [2.6] | 5% [2.0] | 0.54 / 0.54 |
| motion_blur (8) | 25% [6.9] | 0% [0.05] | 0% [0.3] | 42% [4.9] | 68% [4.4] | 0.73 / 0.76 |
| defocus_blur (4) | 0% [3.1] | 0% [0.01] | 0% [0.4] | 0% [3.8] | 10% [2.8] | 0.75 / 0.77 |

Paired differences, ours minus other, pooled, collisions (percentage points, [95% over mazes]; "raw" = the other method never reaches the rate, so it is compared at its thresholds for the target where it runs at more false alarms, which favours it):

| ours minus | A, 1/min | A, 2/min | B, 1/min | B, 2/min |
|---|---|---|---|---|
| picture - OOD-KL | +4 [-13,+23] raw | +11 [-8,+32] raw | +3 [-18,+24] raw | +5 [-13,+26] raw |
| picture - OOD-AE | +3 [-15,+22] raw | +11 [-9,+32] raw | -4 [-21,+12] raw | -4 [-22,+11] raw |
| picture - Corruption-only | -4 [-24,+14] | -9 [-28,+10] | -31 [-59,+5] raw | -28 [-57,+8] raw |
| signals - OOD-KL | +11 [-9,+37] raw | **+24 [+2,+51] raw** | +7 [-12,+31] raw | +15 [-6,+41] raw |
| signals - OOD-AE | +10 [-10,+36] raw | **+23 [+1,+50] raw** | +1 [-23,+25] raw | +5 [-17,+30] raw |
| signals - Corruption-only | -6 [-27,+15] | +1 [-20,+25] | -26 [-56,+14] raw | -19 [-48,+23] raw |

Close calls give the same picture, weaker: signals minus OOD-KL +3 [-10,+18] and +13 [-1,+28] (A, 1 and 2/min); signals minus Corruption-only -6 and -5 (intervals include 0). B (threshold from the held-out corruption's own validation runs) is worse for ours against Corruption-only, which then runs at 7.9 false alarms/min against 2-3 for ours (unfair to ours).

## Reading
- Timing is the clearest result: on the four held-out corruptions ours keeps AUC 0.63-0.68 (collisions) against 0.44-0.52 for OOD and 0.50 for Corruption-only.
- Catching: picture + signals is ahead of OOD at 2/min and level with the Corruption-only oracle; picture-only is not clearly ahead of anything. The gains come from motion_blur (ours 42-68% of 8 collisions, OOD 0%) and, for picture + signals, reduced_fov. In occlusion OOD warns almost always (always-on, 20 false alarms/min) and ours does not; in defocus_blur nobody catches anything (4 collisions).
- Limits: 4-14 collisions per corruption, from 2-5 mazes each, so per-corruption intervals are not informative (some show [+0,+0] because all events lie in one maze); 5 seeds move single numbers by several points; the corruption-only oracle includes the held-out corruption's rate; OOD models are the round-2 ones (untuned).

`check_round4.py` passes (slow loops reproduce collisions, close calls and false alarms of 3 method/corruption cases). Re-run:
```
python eval/predictor_vs_ood/round4/frozen_loco.py        # 45 min GPU, keeps weights in models/
python eval/predictor_vs_ood/round4/evaluate_round4.py
python eval/predictor_vs_ood/round4/make_round4.py        # tables.md (all tables, both calibrations)
python eval/predictor_vs_ood/round4/check_round4.py
python eval/corner_starts/topup_plan.py                   # the sweep size
```
