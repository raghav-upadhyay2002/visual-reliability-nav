# Round 7: alarm rate, feedback from stops, ORACLE diagnostic

**(1) Alarm rate far above 1 per minute? Yes.** Ours: 5.2 false warnings per minute on the three danger corruptions (corrected, see the note below; first written as 5.5).

**(2) Feedback from stops into the predictor? Not through the wheel commands, and no clear extra warnings right after a stop.** With the response, though, the alarm stayed on longer.

**(3) ORACLE DIAGNOSTIC (simulator truth, not a method): fewer close calls and collisions than no warning? Yes.** Close calls 18 → 2, collisions 5 → 1 in 150 runs; success about the same.

**Correction, 2026-12-06 (found in round 8):** the false-warning numbers in this report counted the extra picture the alarm stays on at its end as one more warning, which the threshold-choosing code does not. Corrected here; `alarm_feedback.md` still shows the first numbers (ours danger 5.51 / 4.11, OOD-KL 6.20). Warnings started, time on and all ORACLE results are unaffected.

## 1. Existing round-6 logs

Warnings **started per driving minute / false warnings per run minute** (the 1-per-minute target is the second: counted at the start and every 2 s while on, false unless a collision follows within 2 s).

| | reduced_fov | occlusion | motion_blur | noise | 3 danger |
|---|---|---|---|---|---|
| ours | 2.3 / 10.4 | 2.3 / 1.7 | 3.2 / 6.8 | 0.5 / 3.4 | 2.7 / 5.2 |
| ours, recomputed on no-warning runs | 2.9 / 7.3 | 2.1 / 1.3 | 3.5 / 5.3 | 0.6 / 3.4 | 3.1 / 3.7 |
| OOD-KL | 0 / 0 | 1.0 / 13.1 | 0 / 0 | 0 / 0 | 0.2 / 6.1 |
| random | 2.9 / 10.0 | 0.4 / 1.7 | 2.5 / 5.0 | 0.2 / 1.4 | 2.3 / 4.5 |

- The predictor reads the navigator's wheel commands, not the monitor's stop, turn or speed cap (live and recomputed scores differ by at most 0.0002). So during a look it is told "forward" (41% of steps) or "turning" (57%) while the motors do the look.
- Score in the 2 s after a look vs normal driving: 0.42 vs 0.30 (alarm on 43% vs 26%), but looks only start when the score is already high.
- Fairer: after a run's first look, against the same moments without it (63 pairs): score 0.48 vs 0.44 (difference 95% interval -0.01 to +0.10), alarm on 44% vs 45%, new warnings from look start to 5 s after 19 vs 13 (not a clear difference).
- Whole runs, with vs without the response: warnings started per run minute 1.51 vs 1.63, alarm on 17% vs 12% of the time, false warnings per minute 5.2 vs 3.7 (difference +1.4, 95% +0.9 to +2.0). Paths differ after the first stop, so the logs do not show why.

## 2. ORACLE DIAGNOSTIC

Warning ON when the true centre-to-wall distance is under 8 cm, or 1 s more of the current wheel commands would bring it within 6 cm of a true wall. Stop and look whenever it is on and there was no look in the last 3 s. Test mazes 1-5, round-6 starts, severity 5, 120 s. Close call = within 6 cm; collision = within 4 cm.

| runs | condition | success / collided / timeout | no collision | close calls (runs) | progress | path m | run time s | looks per min |
|---|---|---|---|---|---|---|---|---|
| all (150) | no warning | 67 / 5 / 78 | 97% | 18 (13) | 0.49 | 1.75 | 83.0 | - |
| | **ORACLE** | 66 / 1 / 83 | 99% | 2 (2) | 0.48 | 1.87 | 85.1 | 1.1 |
| reduced_fov (50) | no warning | 46 / 3 / 1 | 94% | 10 (9) | 0.96 | 2.52 | 40.8 | - |
| | **ORACLE** | 49 / 0 / 1 | 100% | 1 (1) | 0.99 | 2.56 | 44.0 | 2.1 |
| occlusion (50) | no warning | 1 / 2 / 47 | 96% | 6 (2) | 0.03 | 0.13 | 115.9 | - |
| | **ORACLE** | 1 / 1 / 48 | 98% | 1 (1) | 0.04 | 0.14 | 116.1 | 0.3 |
| motion_blur (50) | no warning | 20 / 0 / 30 | 100% | 2 (2) | 0.48 | 2.62 | 92.3 | - |
| | **ORACLE** | 16 / 0 / 34 | 100% | 0 (0) | 0.41 | 2.91 | 95.2 | 1.6 |

- **Paired by start, ORACLE minus no warning (95% interval):** close calls per run -0.11 (-0.20 to -0.04); collisions -0.027 (-0.053 to -0.007; 4 runs fewer, 0 more); success -0.007 (-0.05 to +0.03); run time +2.1 s (+0.3 to +4.2).
- **Costs and limits:** in motion_blur 5 successes became timeouts (1 the reverse). Two of those had succeeded in about 43 s without warnings, so lost seconds do not explain all of it. In occlusion one run held 5 of the 6 close calls.
- **The 2 close calls left** came with the warning already on, about 2 s after a look ended, inside the 3 s with no new look.
- **Reading:** correct, repeated warnings plus stop and look prevent most close calls. The repeat rule is new, so do not compare ORACLE with the round-6 methods (look only at a warning's start). It does not show that a camera-based predictor can warn this well.
- **Choices:** the rollout uses the navigator's current commands; truth is checked every control step, unsmoothed; looks start only while the navigator is driving; the speed cap still applies.

All 150 ORACLE runs match their no-warning run up to the first warning; none crashed. Details: [part 1](alarm_feedback.md), [ORACLE tables](oracle_tables.md).
