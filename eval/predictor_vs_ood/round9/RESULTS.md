# Round 9: does an early warning reduce collisions without losing the target?

**1. Does ours reduce collisions against no warning and keep success within 3 points? Not shown.** At the middle setting (1.5) collisions went 5 → 3 and success 67 → 69 of 150 (success +1.3 points [0.0, +2.7], collisions -1.3 points [-2.7, 0.0], intervals over 5 mazes). That is two runs. The other two settings do not repeat it: 0.75 gave 6 collisions, 3 gave 5 (success 66 and 64).
**2. Is ours better than the rule-based intervention and random at the same intervention rate? No, not shown.** Collisions: ours 3, brightness rule 4 / 4 / 5, random 4. Ours costs less (success 69 against 62-63 for the rule and 64 for random) but the collision difference is one run.
**3. Which offline baselines does ours beat?** OOD-KL (clearly), wall-share rise, and the blur rule on ranking in the test folds only. It does not beat wall-share, logistic regression, brightness or its own ablations (details below).

The professor's test needs a warning that is early, acted on, and followed by fewer collisions with the target still reached. Here the response itself is harmless (see checks), but too few real warnings come before a close call for the gain to show. **ORACLE is a diagnostic** (warnings from simulator truth): collisions 5 → 1, close calls 18 → 2, success 67 → 66. It shows the response can work when the warning is right.

## Closed loop (150 test-maze starts: reduced_fov, occlusion, motion_blur, severity 5, 120 s; same response for all)

Success = reached the target without collision. Collision = centre under 4 cm. Close call < 6 cm (counts, runs with any in brackets).

| condition | success / collided / timeout | no collision | close calls | progress | path m | time to target s | looks per driving min | looks with no close call in 5 s | seconds under cap per run |
|---|---|---|---|---|---|---|---|---|---|
| no warning | 67 / 5 / 78 | 96.7% | 18 (13) | 0.49 | 1.75 | 43.2 | - | - | - |
| ORACLE (diagnostic) | 66 / 1 / 83 | 99.3% | 2 (2) | 0.48 | 1.87 | 42.2 | 2.34 | 233/235 | 0.2 |
| ours 0.75 | 66 / 6 / 78 | 96.0% | 20 (14) | 0.49 | 1.75 | 44.4 | 0.40 | 37/37 | 0.1 |
| **ours 1.5** | 69 / 3 / 78 | 98.0% | 15 (11) | 0.50 | 1.76 | 44.8 | 0.74 | 68/70 | 0.2 |
| ours 3 | 64 / 5 / 81 | 96.7% | 20 (15) | 0.47 | 1.75 | 42.5 | 1.47 | 144/144 | 0.7 |
| brightness rule 0.75 | 62 / 4 / 84 | 97.3% | 20 (13) | 0.46 | 1.64 | 44.1 | 3.21 | 332/332 | 4.2 |
| brightness rule 1.5 | 63 / 4 / 83 | 97.3% | 18 (13) | 0.46 | 1.63 | 44.9 | 3.24 | 334/334 | 4.2 |
| brightness rule 3 | 62 / 5 / 83 | 96.7% | 18 (13) | 0.46 | 1.59 | 44.5 | 3.39 | 345/345 | 4.3 |
| random (x1.12) | 64 / 4 / 82 | 97.3% | 20 (16) | 0.48 | 1.83 | 42.9 | 0.87 | 84/85 | 0.2 |
| OOD-KL (round 8, side baseline) | 67 / 4 / 79 | 97.3% | 13 (12) | 0.49 | 1.75 | 43.3 | 3.78 | 364/364 | 0.1 |

![collisions against success](tradeoff.png)

- **Paired by start, ours 1.5:** minus no warning: collisions -1.3 points (2 starts fewer, none more), close calls per run -0.02 [-0.06, 0.00], time to target +1.0 s. Minus brightness rule 1.5: success +4.0 [-1.3, +12.7], collisions -0.7 [-2.0, 0.0]. Minus random: success +3.3 [0.0, +8.7], collisions -0.7 [-2.0, 0.0]. All tables: [tables.md](tables.md), runs: [runs.csv](runs.csv).
- **The rule did not hold its rates.** Chosen on train/val to give 0.75 / 1.5 / 3 warnings per driving minute, it warned 3.2-3.4 looks per driving minute at all three thresholds on the test mazes (in reduced_fov and motion_blur; in occlusion it never warned). So the rule is never at ours' rate. It spends 4 s per run at the speed cap against 0.2 for ours, and loses 4-5 successes and 0.12-0.16 m of path against no warning, with no collision gain.
- **Almost every look is unnecessary:** 97-100% of looks were not followed by a close call within 5 s, because close calls are rare (18 in 150 runs). With so few events, one look cannot be shown to be the cause of an avoided collision.
- **Random** was rerun once at x1.12 under the rule fixed in CHOICES.md ([random_matching.md](random_matching.md)): looks per driving minute 0.87 against ours' 0.74 (+17%), seconds under the cap 0.15 against 0.21 per run (-29%, outside 20%; cap times are tiny). First try (x1): 81 looks, collisions 4, success 63 ([tables_random_first_try.md](tables_random_first_try.md)).
- **Checks (run):** 1100 new runs identical to the no-warning run until their first warning (0.000 cm); collision counts re-counted from the raw step logs match (ours 3 / 6 / 5, rule 4, random 4); every look is a turn in place: over 1946 looks the clearance never fell below 5.0 cm and dropped at most 1.15 cm from the look's start (30 looks dropped over 0.5 cm); shortest gap between looks 3.01 s; thresholds are those in the JSON.

## Offline (Part A, no new runs; [offline_tables.md](offline_tables.md))
Test folds of the old recordings (21 collisions, 79 close calls) and the fresh runs (14 collisions, 64 close calls), 20 mazes, intervals over mazes.
- **Labels (A1):** the last 3 s of time-limit runs were labelled "no close call": 5,706 of 700,535 pictures (0.81%). Fixed. AUROC changes by at most 0.001; retrained models differ from the frozen ones by about the seed spread (0.793 against 0.778).
- **Ours (relative rule, the pre-chosen one):** AUROC 0.76 (test folds) / 0.69 (fresh), warned 24-38% of collisions and 8-19% of close calls ≥ 1 s early at the three rates (test folds). Against **OOD-KL**: AUROC +0.47 / +0.43 (OOD-KL scores below chance, 0.29 / 0.26) and +10 to +28 points of events warned early. Against **wall-share rise**: +17 to +29 points early. Against **wall-share** and **logistic regression (no CNN)**: ours warns earlier at the same rate (+8 to +22 points, some intervals include 0) but ranks worse (AUROC -0.11 to -0.18); the simple signals are strong rankers that rarely warn before an event. **Brightness, blur, no action history, single picture:** no difference (intervals include 0); picture-only ranks higher on fresh runs (0.78 against 0.69), within the interval. **Fixed rule:** ranks better than the relative one (0.81 / 0.85 against 0.76 / 0.69), same early warnings.
- **Choice rule (validation only, [CHOICES.md](CHOICES.md), committed before any test run):** brightness is the best rule-based method; ours' relative rule won by 0.5 points over the fixed rule, effectively a tie, and then did worse offline on both AUROC and timing. I kept the pre-set rule.

## Power (how many runs would settle it; [power.md](power.md))
For the best setting (ours 1.5, picked from these results, so its gain is probably overstated) to beat no warning and random on collisions with success within 3 points, all 20 mazes: **about 1,180 runs per condition** if the true gain is half the ORACLE's (observed gain alone would need 586 against no warning and 1,175 against random). Three conditions: 3,540 runs, about 28 hours at 126 runs per hour.

## Caveats
- Only 3-6 collisions per condition; one run changes a point by 0.67, and a setting-to-setting swing of 3 collisions (0.75 against 1.5) is noise-sized. The middle setting was the planned headline, but it is the best of three.
- The thresholds carried over from train/val corner starts to the test mazes imperfectly: ours made 0.4 / 0.74 / 1.47 looks per driving minute for targets 0.75 / 1.5 / 3 (warnings are counted every 2 s, looks at most every 3 s), the rule 3.2+.
- Closed-loop sweep: 1,050 runs, no crashes, about 9.2 h, plus 150 runs for the random rescale.
