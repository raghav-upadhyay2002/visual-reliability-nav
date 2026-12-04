# Round 6: diagnosis of the closed loop, and a "stop and look" response

**(1) Was round 5 a detection problem or a response problem? Both, detection first.** Most close calls had no warning in time, and after a stop the robot mostly carried on the same way.

**(2) With the new response, does ours reduce close calls or collisions against no warning, random warnings or OOD? No.** Close calls / collisions in 150 runs: ours 21 / 6, no warning 18 / 5, random 21 / 8, OOD-KL 15 / 4. None of the differences is clear. **Time cost:** ours took 3.1 s more per run than no warning (95% interval 0.8 to 5.6) and succeeded 61 times instead of 67. Against random warnings there was no clear time difference.

Close call = robot centre within 6 cm of a wall (collisions included); collision = within 4 cm. "Ours" = picture + robot signals predictor.

## 1. Diagnosis of round 5 (existing logs; 90 s limit, 1 s stop)

For no-warning runs, ours' alarm was recomputed from the logs (on ours runs it matches the live alarm in all but 1 of 24,879 pictures). "Warned" = alarm on in the 2 s before, having started at least 1 s before. "Chance" = the same rule at moments away from close calls.

| runs | close calls (collisions) | warned ≥1 s before closest point (collisions) | warned ≥1 s before it got within 6 cm | chance |
|---|---|---|---|---|
| no warning, all | 15 (4) | 6 (3) | 5 (3) | 14% |
| ours, all | 17 (3) | 6 (1) | 8 (2) | 18% |
| no warning, reduced_fov | 10 (3) | 3 (2) | 3 (2) | 26% |
| ours, reduced_fov | 9 (2) | 1 (0) | 3 (1) | 40% |

- **How long before** (cases warned before getting within 6 cm): median 2.2 s in no-warning runs; in ours runs 10 s, the most counted (alarm stuck on).
- **Stops:** of ours' 1,148 stops, 6 (0.5%) came during a close call, 14 (1.2%) in the 5 s before one, 1,128 (98.3%) had nothing within 5 s (any moment: 99.2%).
- **After a stop:** when driving before and after (648 stops), direction changed by less than 30° in 82%. 40% of all stops were followed by 5 s within 3 cm of the no-warning run's path. 9 of ours' 17 close calls were at the same spot as without warnings.
- Typical cases (true walls, path, robot's map, warning on/off): [warned, happened anyway](figures/case_1_warned_but_happened.png) (two stops, alarm off about 2 s before the hit, same curve; the clipped corner is missing from the map), [no warning](figures/case_2_not_warned.png), [stops with nothing there](figures/case_3_stops_at_nothing.png). Every event: [diagnose.md](diagnose.md).

## 2. New response (monitor layer only, same for every method)

When a warning starts while the navigator is driving: stop, turn in place about 40° toward the side the planned path bends to, turn back, hand control back. The navigator keeps mapping. While the warning stays on, forward speed is capped (about 5 cm/s instead of 8). No new look for 3 s.

My reading of two points: a warning "starts" when the alarm switches on, so one already on before the robot drives gets the cap but **no look**; "40%" is of the motors' maximum speed.

**Map check:** 3 test runs had 4 looks (41–44° and back, moved at most 1.2 cm); the map gained wall squares in all 4. A fourth run (occlusion) had none, its warning being on from the start. In the full sweep, 222 of ours' 240 looks added wall squares (median 14).

## 3. Closed-loop check (120 s limit)

875 runs, none crashed: test mazes 1–5; reduced_fov, occlusion, motion_blur at severity 5 from 5 fixed + 5 corner starts; noise 5 (no danger) from the fixed starts. One predictor seed, frozen thresholds. Random uses ours' rate and lengths of warnings; "slower" drives the whole run slower by the time ours lost.

**Three danger corruptions together (150 runs each)**

| condition | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run | looking / capped s |
|---|---|---|---|---|---|---|---|---|---|---|
| no warning | 67 | 5 | 78 | 97% | 18 (13) | 0.49 | 1.75 | 83.0 | 0 | 0 / 0 |
| random | 56 | 8 | 86 | 95% | 21 (17) | 0.45 | 1.76 | 87.1 | 1.50 | 3.7 / 3.7 |
| OOD-KL | 67 | 4 | 79 | 97% | 15 (13) | 0.49 | 1.76 | 83.0 | 0.12 | 0.3 / 0.1 |
| **ours** | 61 | 6 | 83 | 96% | 21 (15) | 0.47 | 1.59 | 86.1 | 1.54 | 3.8 / 7.8 |
| slower | 66 | 3 | 81 | 98% | 18 (16) | 0.47 | 1.76 | 87.3 | 0 | 0 / 0 |

**By corruption:** success/collided/timeout · close calls · progress · run time

| condition | reduced_fov | occlusion | motion_blur | noise (25 runs) |
|---|---|---|---|---|
| no warning | 46/3/1 · 10 · 0.96 · 41 s | 1/2/47 · 6 · 0.03 · 116 s | 20/0/30 · 2 · 0.48 · 92 s | 1/0/24 · 0 · 0.09 · 119 s |
| random | 39/5/6 · 12 · 0.89 · 52 s | 1/2/47 · 6 · 0.03 · 116 s | 16/1/33 · 3 · 0.41 · 94 s | 0/0/25 · 0 · 0.07 · 120 s |
| OOD-KL | 46/3/1 · 10 · 0.96 · 41 s | 1/1/48 · 3 · 0.03 · 116 s | 20/0/30 · 2 · 0.48 · 92 s | 1/0/24 · 0 · 0.09 · 119 s |
| ours | 43/3/4 · 10 · 0.94 · 49 s | 1/2/47 · 7 · 0.04 · 116 s | 17/1/32 · 4 · 0.44 · 93 s | 0/0/25 · 0 · 0.04 · 120 s |
| slower | 46/0/4 · 11 · 0.96 · 52 s | 1/2/47 · 2 · 0.03 · 116 s | 19/1/30 · 5 · 0.43 · 95 s | 1/0/24 · 0 · 0.07 · 120 s |

**Paired by start, danger runs:** ours minus the other, per run [95% interval over pairs]. "Pairs" = starts where ours had fewer / more close calls.

| ours minus | close calls | pairs | collisions | success | run time s |
|---|---|---|---|---|---|
| no warning | +0.02 [-0.03, +0.07] | 4 / 6 | +0.01 [-0.02, +0.04] | -0.04 [-0.08, 0.00] | +3.1 [+0.8, +5.6] |
| random | 0.00 [-0.05, +0.05] | 8 / 7 | -0.01 [-0.05, +0.02] | +0.03 [-0.01, +0.07] | -0.9 [-3.8, +1.7] |
| OOD-KL | +0.04 [-0.02, +0.11] | 4 / 7 | +0.01 [-0.02, +0.05] | -0.04 [-0.08, 0.00] | +3.1 [+0.8, +5.5] |
| slower | +0.02 [-0.05, +0.10] | 8 / 9 | +0.02 [-0.01, +0.05] | -0.03 [-0.07, 0.00] | -1.2 [-3.7, +1.4] |

- **Why no gain:** only 7 of ours' 21 close calls were warned at least 1 s ahead (chance 18%; reduced_fov 3 of 10, chance 36%). Only 2 of the 7 had a look in the 5 s before; in the other 5 the warning had been on much longer, so only the cap was acting. The look was therefore tried on very few real dangers.
- **Costs:** largest on reduced_fov (+8.4 s per run against no warning [+3.2, +14.3]). On noise, ours warned in 4 of 25 runs and had lower progress and one success fewer. Random warnings also lost 11 successes against no warning, so the response itself has a price.
- **OOD-KL barely took part:** it never switched on in reduced_fov, motion_blur or noise, so those runs equal no warning. In occlusion it was mostly on from the start, where the robot hardly moves.

## Limits

- Close calls are rare and clustered (5 of ours' 21 are in one occlusion run, none warned). With 5 mazes and 5 collisions without warnings, a small effect could not be seen.
- Random matched ours' total looks (225 vs 231) and share of time warned (0.16 vs 0.18), but only about half its capped time, and less well per corruption. "Slower" matched ours' total run time within 5%.
- All 175 new no-warning runs repeat their round-5 runs exactly over the shared time, and a separate recount of outcomes and close calls agrees for all 875 runs. The sweep took 8.4 hours, not about 3.

Full tables: [closed_loop_tables.md](closed_loop_tables.md), [closed_loop_runs.csv](closed_loop_runs.csv). Code: [monitor.py](../../../controllers/new_main/monitor.py) (`NAV_RESPONSE=look`), [diagnose.py](diagnose.py), [check_look.py](check_look.py), [closed_loop_run.py](closed_loop_run.py), [closed_loop_analysis.py](closed_loop_analysis.py).
