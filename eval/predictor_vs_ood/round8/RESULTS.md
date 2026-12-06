# Round 8: how much of the ORACLE's gain does each real warning method get?

**Answer: No, not shown.** Ours has fewer close calls and collisions than no warning (close calls 18 → 14, collisions 5 → 2 in 150 runs), but the difference is inside the noise, and it is **not distinguishable from random warnings** with a similar time cost (14 vs 15 close calls, 2 vs 3 collisions). Its share of the ORACLE's close-call reduction is **0.25 [-0.20, +0.85]**, against **0.31 [0.00, +0.59]** for OOD-KL and 0.19 [-0.19, +0.50] for random; ours minus OOD-KL is -0.06 [-0.70, +0.85]. Intervals are over only 5 mazes, so they are wide. **ORACLE = diagnostic only** (warnings from simulator truth), not a method.

Same response for every method: a look whenever the warning is on and none in the last 3 s, 40% speed cap while on. 150 test-maze starts (reduced_fov, occlusion, motion_blur, severity 5, 120 s), no crashes.

## Results (150 runs each; close call = within 6 cm of a wall, in runs with any)

| condition | success / collided / timeout | no collision | close calls (runs) | progress | path m | run time s | looks per run min | s under cap per run |
|---|---|---|---|---|---|---|---|---|
| no warning | 67 / 5 / 78 | 97% | 18 (13) | 0.49 | 1.75 | 83.0 | - | - |
| **ours** (round-8 threshold) | 62 / 2 / 86 | 99% | 14 (9) | 0.47 | 1.55 | 89.2 | 2.4 | 5.5 |
| random, matched to ours | 59 / 3 / 88 | 98% | 15 (12) | 0.44 | 1.68 | 90.2 | 2.6 | 4.2 |
| OOD-KL (frozen threshold) | 67 / 4 / 79 | 97% | 13 (12) | 0.49 | 1.75 | 83.0 | 1.8 | 0.1 |
| ORACLE (diagnostic) | 66 / 1 / 83 | 99% | 2 (2) | 0.48 | 1.87 | 85.1 | 1.1 | 0.2 |

Close calls by corruption (no warning / ours / random / OOD-KL / ORACLE): reduced_fov 10 / 4 / 8 / 10 / 1; occlusion 6 / 8 / 4 / 1 / 1; motion_blur 2 / 2 / 3 / 2 / 0. Collisions: reduced_fov 3 / 0 / 1 / 3 / 0; occlusion 2 / 2 / 2 / 1 / 1; motion_blur 0 everywhere.

## Paired by start (mean difference per run, 95% over pairs / over mazes)
- **Ours - no warning:** close calls -0.03 [-0.07, +0.02] / [-0.08, +0.01]; collisions -0.02 [-0.05, 0.00] / [-0.03, -0.01]; success -0.03 [-0.07, 0.00]; run time **+6.2 s** [+3.6, +9.1] (60 runs where both succeed: +7.1 s); path -0.21 m [-0.34, -0.09]; 6 starts with fewer close calls, 2 with more.
- **Ours - random:** close calls -0.01 [-0.07, +0.05]; collisions -0.01 (3 vs 2 in 150); run time -1.0 s [-4.3, +2.3]. No difference.
- **Ours - OOD-KL:** close calls +0.01 [-0.07, +0.09]; run time +6.1 s [+3.6, +9.0].
- **Random - no warning:** close calls -0.02 [-0.07, +0.03]; run time +7.2 s [+4.5, +10.1].
- **ORACLE - no warning:** close calls -0.11 [-0.20, -0.04]; collisions -0.03 [-0.05, -0.01]; run time +2.1 s.

## What drives this
- **reduced_fov** (most close calls): ours 10 → 4 (share 0.67 [0.20, 1.00]), OOD-KL never warns (10 → 10). Random with the first rates gave 10 → 4 as well; with the rescaled rates 10 → 8. Two random draws differ by 4 close calls, so the noise is as large as the gap to ours.
- **occlusion:** 6 close calls in 2 runs, one run holds most. OOD-KL warned (3.8 looks per run minute) and got 6 → 1 (the whole ORACLE gain, from 2 runs); ours 6 → 8; ours barely warns here (0.23 looks per run minute). OOD-KL's best possible pooled share is about 0.31 (occlusion is 5 of the oracle's 16).
- **motion_blur:** 2 close calls, nothing to separate.
- **Costs:** ours and random both cost about 6-7 s per run and 8-10 more timeouts than no warning; success 67 → 62 (ours), 59 (random). OOD-KL costs nothing because it rarely warned outside occlusion.
- **Threshold carry-over (step 1):** ours started 2.3 warnings per driving minute on the test mazes, target 1.5. By maze: 01 3.0, 02 0.95, 03 3.9, 04 **0.0** (never warned), 05 2.9 with the alarm on 54% of the time and success 12 → 6. Maze 05 lost 6 successes, the other four mazes net +1; calibration used 3 mazes per model and corner starts only.

## Threshold and false-warning rate
Closed-loop threshold per model fixed on 2026-12-05 before any test run ([CLOSED_LOOP_THRESHOLD.md](CLOSED_LOOP_THRESHOLD.md), 15 train/val mazes, 225 runs, 1.5 starts per driving minute). The frozen threshold's ~5 false warnings per run minute in the loop (5.2 after a counting correction to round 7, 3.7 without the response) was mostly **the data it was chosen on** (x1.9 for severity-5 danger corruptions, x2.0 for the test mazes; frozen threshold gives 0.95 on its validation recordings) plus **the response** (+1.4); not corner starts, not time near walls ([why_rate.md](why_rate.md)). It is a description from different run sets, not a controlled split.

## Caveats
- **Random matching:** rule fixed before the runs. First try (rate x1): looks -8%, seconds under the cap -33%, not matched, so both rates were scaled once (x1.25, chosen from those two numbers only; [random_matching.md](random_matching.md)). Result: looks +6%, cap seconds **-23%**, three points outside the 20% rule; I did not rescale again. Random therefore drives slowly a bit less than ours. Both random runs are in the tables (first try: [tables_random_first_try.md](tables_random_first_try.md)).
- Ours was recalibrated for the loop; OOD-KL kept its frozen threshold.
- Close calls are few (18 / 14 / 12-15 / 13 / 2); a single run can hold several. Bootstrap draws with a denominator of zero or less were left out (3 of 4000 pooled; many in the per-corruption occlusion and motion_blur rows, ignore those intervals).
- Checks (run): OOD-KL never warned in the round-6 reduced_fov and motion_blur runs (identical to no warning, 0.000 cm); all 350 new runs are identical to the no-warning run until their first warning; 1488 looks, all with the warning on, shortest gap 3.01 s; ours' thresholds are those in the JSON; close-call and collision counts re-counted from the raw step logs.

Files: [analysis.py](analysis.py), [tables.md](tables.md), [runs.csv](runs.csv).
