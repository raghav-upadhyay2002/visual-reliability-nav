# Round 7, part 1 (round-6 logs)

## a) warnings per minute
| condition | corruption | runs | run min | driving min | alarm starts | starts per run min | starts while driving per driving min | false warnings per run min (target 1) | time with alarm on | runs with alarm on from the start |
|---|---|---|---|---|---|---|---|---|---|---|
| ours | reduced_fov | 50 | 41.2 | 36.8 | 103 | 2.50 | 2.31 | 10.98 | 34% | 16 |
| ours | occlusion | 50 | 97.2 | 17.1 | 49 | 0.50 | 2.34 | 1.76 | 5% | 5 |
| ours | motion_blur | 50 | 77.5 | 47.9 | 173 | 2.23 | 3.19 | 7.30 | 22% | 10 |
| ours | noise | 25 | 50.1 | 18.8 | 11 | 0.22 | 0.48 | 3.41 | 11% | 2 |
| ours | danger | 150 | 215.9 | 101.8 | 325 | 1.51 | 2.73 | 5.51 | 17% | 31 |
| ood | reduced_fov | 50 | 34.2 | 29.6 | 0 | 0.00 | 0.00 | 0.00 | 0% | 0 |
| ood | occlusion | 50 | 96.9 | 17.3 | 185 | 1.91 | 1.04 | 13.32 | 43% | 22 |
| ood | motion_blur | 50 | 77.1 | 46.9 | 0 | 0.00 | 0.00 | 0.00 | 0% | 0 |
| ood | noise | 25 | 49.6 | 18.9 | 0 | 0.00 | 0.00 | 0.00 | 0% | 0 |
| ood | danger | 150 | 208.1 | 93.7 | 185 | 0.89 | 0.19 | 6.20 | 20% | 22 |
| random | reduced_fov | 50 | 43.2 | 38.8 | 125 | 2.90 | 2.93 | 9.98 | 30% | 4 |
| random | occlusion | 50 | 96.8 | 16.8 | 55 | 0.57 | 0.42 | 1.65 | 5% | 1 |
| random | motion_blur | 50 | 78.3 | 49.3 | 185 | 2.36 | 2.52 | 5.01 | 14% | 3 |
| random | noise | 25 | 50.1 | 19.0 | 12 | 0.24 | 0.16 | 1.36 | 4% | 0 |
| random | danger | 150 | 218.3 | 104.9 | 365 | 1.67 | 2.34 | 4.50 | 13% | 8 |
| ours, recomputed on no-warning runs | reduced_fov | 50 | 34.2 | 29.6 | 105 | 3.07 | 2.94 | 8.16 | 24% | 16 |
| ours, recomputed on no-warning runs | occlusion | 50 | 96.8 | 15.6 | 57 | 0.59 | 2.12 | 1.40 | 4% | 5 |
| ours, recomputed on no-warning runs | motion_blur | 50 | 77.1 | 46.9 | 178 | 2.31 | 3.45 | 5.70 | 17% | 10 |
| ours, recomputed on no-warning runs | noise | 25 | 49.6 | 18.9 | 14 | 0.28 | 0.64 | 3.45 | 11% | 2 |
| ours, recomputed on no-warning runs | danger | 150 | 208.1 | 92.1 | 340 | 1.63 | 3.06 | 4.11 | 12% | 31 |

## b) feedback from the response into the predictor
### which wheel commands does the predictor read?
Live score against the score recomputed from the logged NAVIGATOR commands (ours runs of round 6):

| pictures | n | largest difference |
|---|---|---|
| during a look | 1241 | 0.00010 |
| warning on, no look | 3874 | 0.00011 |
| warning off | 26064 | 0.00018 |

Navigator commands during the looks (9196 steps; the motors meanwhile got 0 or +-1 rad/s): driving forward 41%, turning on the spot 57%, both zero 0%; median |left| 2.0, |right| 2.0 rad/s.

### score in the 2 s after a look against normal driving (ours runs; NOT a fair comparison: looks start when the score is high)
(mean threshold of the 5 folds: 0.506)

| corruption | pictures after a look | mean score | alarm on | pictures of normal driving | mean score | alarm on |
|---|---|---|---|---|---|---|
| reduced_fov | 276 | 0.530 | 58% | 3663 | 0.338 | 30% |
| occlusion | 126 | 0.637 | 70% | 1775 | 0.160 | 14% |
| motion_blur | 473 | 0.297 | 28% | 4705 | 0.329 | 26% |
| noise | 35 | 0.643 | 89% | 2130 | 0.252 | 27% |
| danger | 875 | 0.419 | 43% | 10143 | 0.303 | 26% |

### first look of an ours run against the same moments of the no-warning run (only runs identical until that look)
Runs with a look: 73; left out because the speed cap had changed the run before the first look: 2; identical until the look: 71 (largest score difference up to it 0.00011). Of these, both runs still going 5 s after the look: 67.

| corruption | pairs | score 2 s after: look / none / difference [95%] | alarm on in those 2 s: look / none | alarm starts from look start to 5 s after: look / none | pairs with more / fewer starts |
|---|---|---|---|---|---|
| reduced_fov | 28 | 0.558 / 0.514 / +0.044 [-0.048, +0.129] | 54% / 54% | 6 / 5 (diff per pair +0.036 [-0.143, +0.214]) | 4 / 3 |
| occlusion | 4 | 0.641 / 0.558 / +0.083 [-0.002, +0.232] | 73% / 56% | 3 / 1 (diff per pair +0.500 [+0.000, +1.000]) | 2 / 0 |
| motion_blur | 31 | 0.395 / 0.364 / +0.030 [-0.045, +0.109] | 30% / 35% | 10 / 7 (diff per pair +0.097 [-0.129, +0.323]) | 7 / 3 |
| noise | 4 | 0.484 / 0.523 / -0.039 [-0.159, +0.075] | 75% / 75% | 0 / 0 (diff per pair +0.000 [+0.000, +0.000]) | 0 / 0 |
| danger | 63 | 0.483 / 0.443 / +0.040 [-0.014, +0.096] | 44% / 45% | 19 / 13 (diff per pair +0.095 [-0.048, +0.238]) | 13 / 6 |

### whole runs from the same starts, with and without the response (they differ after the first intervention)
| corruption | measure | with the response | without | difference [95% over starts] |
|---|---|---|---|---|
| reduced_fov | alarm starts per run min | 2.50 | 3.07 | -0.57 [-1.07, -0.06] |
| reduced_fov | false warnings per run min | 10.98 | 8.16 | +2.82 [+1.52, +3.90] |
| reduced_fov | % of time alarm on | 34.36 | 23.59 | +10.77 [+6.44, +14.42] |
| occlusion | alarm starts per run min | 0.50 | 0.59 | -0.08 [-0.22, +0.01] |
| occlusion | false warnings per run min | 1.76 | 1.40 | +0.35 [+0.00, +0.79] |
| occlusion | % of time alarm on | 5.42 | 4.03 | +1.39 [+0.17, +2.90] |
| motion_blur | alarm starts per run min | 2.23 | 2.31 | -0.08 [-0.51, +0.35] |
| motion_blur | false warnings per run min | 7.30 | 5.70 | +1.60 [+0.71, +2.72] |
| motion_blur | % of time alarm on | 21.96 | 16.70 | +5.25 [+2.13, +9.15] |
| noise | alarm starts per run min | 0.22 | 0.28 | -0.06 [-0.16, +0.00] |
| noise | false warnings per run min | 3.41 | 3.45 | -0.04 [-0.16, +0.04] |
| noise | % of time alarm on | 11.20 | 11.23 | -0.03 [-0.40, +0.27] |
| danger | alarm starts per run min | 1.51 | 1.63 | -0.13 [-0.32, +0.06] |
| danger | false warnings per run min | 5.51 | 4.11 | +1.40 [+0.87, +1.98] |
| danger | % of time alarm on | 16.87 | 11.94 | +4.94 [+3.11, +6.95] |
