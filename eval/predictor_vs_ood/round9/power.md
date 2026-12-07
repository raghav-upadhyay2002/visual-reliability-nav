# Power: runs per condition for the best setting against no warning and random (all 20 mazes, fold models)

Best setting = the ours / rule setting with the fewest collisions among those whose success is within 3 points of no warning (paired mean), in this round's 150 starts.

| setting | collisions | success difference vs no warning (points) | within 3 points? |
|---|---|---|---|
| ours_0.75 | 6 | -0.7 | yes |
| ours_1.5 | 3 | +1.3 | yes |
| ours_3.0 | 5 | -2.0 | yes |
| rule_0.75 | 4 | -3.3 | no |
| rule_1.5 | 4 | -2.7 | yes |
| rule_3.0 | 5 | -3.3 | no |

**Best setting: ours_1.5.**

| scenario | comparison | starts with only the reference colliding / only the method | collision difference (points) | runs per condition (collisions, McNemar) | runs per condition (success within 3 points) |
|---|---|---|---|---|---|
| observed | ours_1.5 vs none | 0.013 / 0.000 | -1.3 | 586 | 115 |
| 50% of the ORACLE's reduction | ours_1.5 vs none | 0.020 / 0.007 | -1.3 | 1175 | 115 |
| observed | ours_1.5 vs random | 0.007 / 0.000 | -0.7 | 1175 | 283 |
| 50% of the ORACLE's reduction | ours_1.5 vs random | 0.020 / 0.007 | -1.3 | 1175 | 283 |

**Planning number: about 1180 runs per condition** (the larger of the two comparisons in the 50% scenario, rounded up to a multiple of 20) = 59 per maze = 19.7 starts per maze and corruption.
Conditions to run: no warning, ours_1.5, random matched to it (and the ORACLE diagnostic if wanted) = 3540 runs, about 28.1 h at 126 runs per hour (round 8 speed). The 225 no-warning corner-start runs on the 15 train/val mazes of round 8 can be reused for no warning only if the same starts are used.
