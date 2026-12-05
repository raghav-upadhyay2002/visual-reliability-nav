# Round 7: alarm rate, feedback from stops, and an ORACLE diagnostic of "stop and look"

**(1) Is the alarm rate far above 1 per minute? Yes.** On the three danger corruptions ours gave 5.5 false warnings per minute (random 4.5, OOD-KL 6.2).

**(2) Do stops feed back into the predictor? Not through the wheel commands, and no clear extra warnings right after a stop.** With the response, though, ours' alarm stayed on longer.

**(3) ORACLE DIAGNOSTIC (not a method): do warnings read from the simulator's truth, with stop and look, reduce close calls and collisions against no warning? Yes.** Close calls fell from 18 to 2 and collisions from 5 to 1 in 150 runs. Success did not change overall (67 and 66).

## 1. Existing round-6 logs

Each cell: **warnings started per minute of driving / false warnings per minute of run time**. The 1-per-minute target was set on the second (a warning at the start and every 2 s while on, false unless a collision follows within 2 s).

| | reduced_fov | occlusion | motion_blur | noise | three danger |
|---|---|---|---|---|---|
| ours | 2.3 / 11.0 | 2.3 / 1.8 | 3.2 / 7.3 | 0.5 / 3.4 | 2.7 / 5.5 |
| ours' alarm recomputed on no-warning runs | 2.9 / 8.2 | 2.1 / 1.4 | 3.5 / 5.7 | 0.6 / 3.5 | 3.1 / 4.1 |
| OOD-KL | 0 / 0 | 1.0 / 13.3 | 0 / 0 | 0 / 0 | 0.2 / 6.2 |
| random | 2.9 / 10.0 | 0.4 / 1.7 | 2.5 / 5.0 | 0.2 / 1.4 | 2.3 / 4.5 |

**Feedback.** The predictor reads the navigator's wheel commands, not the monitor's stop, turn or cap: the live score matches the score recomputed from the logged navigator commands (largest difference 0.0002, 31,179 pictures). So during a look it is told "driving forward" (41% of steps) or "turning" (57%) while the motors do the look.

- First look of a run against the same moments without it (63 matched pairs): score in the next 2 s 0.48 against 0.44 (difference +0.04, 95% interval -0.01 to +0.10); alarm on 44% against 45%; new warnings from look start to 5 s after, 19 against 13 (not a clear difference). Against all normal driving the score after a look is higher (0.42 against 0.30), but looks only start when it is already high.
- Whole runs from the same starts, with against without the response: warnings started per run minute 1.51 against 1.63; time with alarm on 17% against 12% (difference +3 to +7 points); false warnings per minute 5.5 against 4.1. The paths differ after the first stop, so these logs do not show why.

## 2. ORACLE DIAGNOSTIC: warnings from the simulator's truth

Warning ON when the true centre-to-wall distance is below 8 cm, or keeping the current wheel commands for 1 s would bring it within 6 cm of a true wall. Round-6 stop and look, but a look whenever the warning is on and there was none in the last 3 s. Test mazes 1-5, round-6 starts, severity 5, 120 s; no-warning runs reused from round 6. Close call = within 6 cm; collision = within 4 cm.

| runs | condition | success | collided | timeout | no collision | close calls (runs) | progress | path m | run time s | looks per run minute |
|---|---|---|---|---|---|---|---|---|---|---|
| all three (150) | no warning | 67 | 5 | 78 | 97% | 18 (13) | 0.49 | 1.75 | 83.0 | - |
| | **ORACLE** | 66 | 1 | 83 | 99% | 2 (2) | 0.48 | 1.87 | 85.1 | 1.1 |
| reduced_fov (50) | no warning | 46 | 3 | 1 | 94% | 10 (9) | 0.96 | 2.52 | 40.8 | - |
| | **ORACLE** | 49 | 0 | 1 | 100% | 1 (1) | 0.99 | 2.56 | 44.0 | 2.1 |
| occlusion (50) | no warning | 1 | 2 | 47 | 96% | 6 (2) | 0.03 | 0.13 | 115.9 | - |
| | **ORACLE** | 1 | 1 | 48 | 98% | 1 (1) | 0.04 | 0.14 | 116.1 | 0.3 |
| motion_blur (50) | no warning | 20 | 0 | 30 | 100% | 2 (2) | 0.48 | 2.62 | 92.3 | - |
| | **ORACLE** | 16 | 0 | 34 | 100% | 0 (0) | 0.41 | 2.91 | 95.2 | 1.6 |

- **Paired by start, all three, ORACLE minus no warning (95% interval):** close calls per run -0.11 (-0.20 to -0.04; fewer in 12 pairs, more in 1); collisions -0.027 (-0.053 to -0.007; fewer in 4, more in 0); success -0.007 (-0.05 to +0.03); run time +2.1 s (+0.3 to +4.2). Resampling the 5 mazes instead also keeps the close-call and collision differences below zero.
- **Cost:** 235 looks in 64 runs, 3.8 s of looking per run; warning on 5% of the time. In motion_blur, 5 successes became timeouts and 1 the reverse; two of the 5 had succeeded after about 43 s without warnings, so the cause is more than seconds lost.
- **Occlusion** rests on little: one run held 5 of its 6 no-warning close calls, and the robot barely progresses.
- **The 2 close calls left** (one a collision) came with the warning already on for 2.6 and 4.2 s, about 2 s after a look ended, inside the 3 s with no new look.

**What it shows.** Given correct, repeated warnings, stop and look prevents most close calls. It does not show how much of that needs the new repeat rule, so ORACLE is not comparable with the round-6 methods, which looked only when a warning started. It says nothing about whether a camera-based predictor can warn this well.

**Choices I made:** the 1 s rollout uses the navigator's current commands; the truth is checked every control step without smoothing; looks start only while the navigator is driving; the 40% speed cap still applies while the warning is on; noise was not in this run.

**Checks:** all 150 ORACLE runs match their no-warning run up to the first warning; none crashed (sweep 1 h 35 min). Details: [part 1](alarm_feedback.md), [ORACLE tables](oracle_tables.md).
