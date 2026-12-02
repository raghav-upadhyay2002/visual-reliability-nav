## placebo timing AUC: mean (min-max over seeds) [95% interval over mazes]
| method | real collisions (31) | fake impact at a random time | fake impact at the end of the run |
|---|---|---|---|
| Random | 0.50 (0.48-0.53) [0.45-0.55] | 0.50 (0.50-0.50) [0.50-0.50] | 0.50 (0.50-0.50) [0.50-0.50] |
| Blocked rule (wall_ahead_m) | 0.34 [0.26-0.44] | 0.41 [0.40-0.43] | 0.31 [0.28-0.33] |
| Corruption-only (oracle, constant per run) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 0.45 (0.43-0.48) [0.37-0.55] | 0.54 (0.53-0.54) [0.51-0.57] | 0.82 (0.81-0.83) [0.81-0.84] |
| OOD-AE | 0.52 (0.48-0.54) [0.44-0.62] | 0.55 (0.55-0.55) [0.53-0.57] | 0.64 (0.62-0.65) [0.57-0.71] |
| Ours: picture only | 0.64 (0.59-0.70) [0.59-0.71] | 0.50 (0.47-0.51) [0.47-0.52] | 0.32 (0.28-0.37) [0.27-0.36] |
| Ours: picture + signals | 0.70 (0.68-0.73) [0.65-0.75] | 0.52 (0.50-0.53) [0.50-0.53] | 0.30 (0.28-0.31) [0.26-0.33] |

(placebo events: 71380 random, 3569 at the end of a run)

## fake impact at the end of the run, by how the run ended
| method | end of run: reached the ball | end of run: time limit |
|---|---|---|
| Random | 0.50 (0.50-0.51) [0.50-0.50] | 0.50 (0.49-0.51) [0.49-0.51] |
| Blocked rule (wall_ahead_m) | 0.24 [0.21-0.27] | 0.49 [0.48-0.50] |
| Corruption-only (oracle, constant per run) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 0.94 (0.92-0.95) [0.92-0.95] | 0.50 (0.50-0.51) [0.49-0.52] |
| OOD-AE | 0.70 (0.67-0.72) [0.60-0.79] | 0.49 (0.49-0.50) [0.48-0.51] |
| Ours: picture only | 0.24 (0.19-0.31) [0.19-0.30] | 0.51 (0.51-0.52) [0.50-0.52] |
| Ours: picture + signals | 0.22 (0.20-0.25) [0.18-0.27] | 0.51 (0.50-0.52) [0.50-0.52] |

## paired catching differences (percentage points)
| comparison (ours minus ...) | setting | target/min | mode | ours | other | difference [95% over mazes] | FA/min ours / other (raw) |
|---|---|---|---|---|---|---|---|
| Ours: picture only - OOD-KL (VIB) (vs OOD) | maze folds (31 collisions) | 1 | matched | 20% | 6% | +14 [+5 to +28] | equal |
| Ours: picture only - OOD-KL (VIB) (vs OOD) | held-out A (30) | 1 | raw | 18% | 12% | +6 [-12 to +26] | 2.2 / 6.8 |
| Ours: picture only - OOD-KL (VIB) (vs OOD) | held-out B (30) | 1 | raw | 12% | 10% | +2 [-17 to +21] | 2.0 / 4.7 |
| Ours: picture only - OOD-KL (VIB) (vs OOD) | maze folds (31 collisions) | 2 | matched | 28% | 10% | +18 [+3 to +36] | equal |
| Ours: picture only - OOD-KL (VIB) (vs OOD) | held-out A (30) | 2 | raw | 21% | 12% | +9 [-11 to +32] | 3.3 / 7.3 |
| Ours: picture only - OOD-KL (VIB) (vs OOD) | held-out B (30) | 2 | raw | 20% | 10% | +10 [-10 to +32] | 2.8 / 6.2 |
| Ours: picture only - OOD-AE (vs OOD) | maze folds (31 collisions) | 1 | raw | 24% | 3% | +21 [+9 to +37] | 1.5 / 1.7 |
| Ours: picture only - OOD-AE (vs OOD) | held-out A (30) | 1 | raw | 18% | 13% | +5 [-13 to +26] | 2.2 / 6.5 |
| Ours: picture only - OOD-AE (vs OOD) | held-out B (30) | 1 | raw | 12% | 17% | -5 [-22 to +10] | 2.0 / 6.5 |
| Ours: picture only - OOD-AE (vs OOD) | maze folds (31 collisions) | 2 | matched | 28% | 3% | +24 [+11 to +42] | equal |
| Ours: picture only - OOD-AE (vs OOD) | held-out A (30) | 2 | raw | 21% | 13% | +8 [-12 to +31] | 3.3 / 7.2 |
| Ours: picture only - OOD-AE (vs OOD) | held-out B (30) | 2 | raw | 20% | 19% | +1 [-17 to +14] | 2.8 / 8.1 |
| Ours: picture only - Corruption-only (oracle, constant per run) (vs corruption-only, non-reduced_fov) | maze folds (17 collisions) | 1 | matched | 25% | 7% | +18 [+0 to +46] | equal |
| Ours: picture only - Corruption-only (oracle, constant per run) (vs corruption-only, all) | maze folds (31 collisions) | 1 | matched | 20% | 30% | -9 [-28 to +12] | equal |
| Ours: picture only - Corruption-only (oracle, constant per run) (vs corruption-only, non-reduced_fov) | maze folds (17 collisions) | 2 | matched | 30% | 17% | +13 [-9 to +49] | equal |
| Ours: picture only - Corruption-only (oracle, constant per run) (vs corruption-only, all) | maze folds (31 collisions) | 2 | matched | 28% | 35% | -8 [-26 to +15] | equal |
| Ours: picture + signals - OOD-KL (VIB) (vs OOD) | maze folds (31 collisions) | 1 | matched | 18% | 6% | +12 [-2 to +32] | equal |
| Ours: picture + signals - OOD-KL (VIB) (vs OOD) | held-out A (30) | 1 | raw | 22% | 12% | +10 [-2 to +26] | 2.0 / 6.8 |
| Ours: picture + signals - OOD-KL (VIB) (vs OOD) | held-out B (30) | 1 | raw | 13% | 10% | +3 [-12 to +20] | 1.8 / 4.7 |
| Ours: picture + signals - OOD-KL (VIB) (vs OOD) | maze folds (31 collisions) | 2 | matched | 30% | 10% | +20 [+5 to +39] | equal |
| Ours: picture + signals - OOD-KL (VIB) (vs OOD) | held-out A (30) | 2 | raw | 30% | 12% | +18 [+4 to +36] | 3.1 / 7.3 |
| Ours: picture + signals - OOD-KL (VIB) (vs OOD) | held-out B (30) | 2 | raw | 19% | 10% | +9 [-9 to +30] | 2.8 / 6.2 |
| Ours: picture + signals - OOD-AE (vs OOD) | maze folds (31 collisions) | 1 | raw | 19% | 3% | +16 [+1 to +35] | 1.3 / 1.7 |
| Ours: picture + signals - OOD-AE (vs OOD) | held-out A (30) | 1 | raw | 22% | 13% | +9 [-5 to +26] | 2.0 / 6.5 |
| Ours: picture + signals - OOD-AE (vs OOD) | held-out B (30) | 1 | raw | 13% | 17% | -3 [-30 to +17] | 1.8 / 6.5 |
| Ours: picture + signals - OOD-AE (vs OOD) | maze folds (31 collisions) | 2 | matched | 30% | 3% | +26 [+10 to +47] | equal |
| Ours: picture + signals - OOD-AE (vs OOD) | held-out A (30) | 2 | raw | 30% | 13% | +17 [+1 to +36] | 3.1 / 7.2 |
| Ours: picture + signals - OOD-AE (vs OOD) | held-out B (30) | 2 | raw | 19% | 19% | -1 [-30 to +24] | 2.8 / 8.1 |
| Ours: picture + signals - Corruption-only (oracle, constant per run) (vs corruption-only, non-reduced_fov) | maze folds (17 collisions) | 1 | matched | 22% | 7% | +15 [-4 to +46] | equal |
| Ours: picture + signals - Corruption-only (oracle, constant per run) (vs corruption-only, all) | maze folds (31 collisions) | 1 | matched | 18% | 30% | -11 [-34 to +16] | equal |
| Ours: picture + signals - Corruption-only (oracle, constant per run) (vs corruption-only, non-reduced_fov) | maze folds (17 collisions) | 2 | matched | 34% | 17% | +17 [-3 to +50] | equal |
| Ours: picture + signals - Corruption-only (oracle, constant per run) (vs corruption-only, all) | maze folds (31 collisions) | 2 | matched | 30% | 35% | -6 [-29 to +23] | equal |

## validation scores of the 12 configurations (collisions warned >= 1 s on validation folds, mean of 1 and 2 /min; 5 seeds)
     config  score  score_min  score_max  warned_at_1  warned_at_2  n  val_auc   fa1   fa2 model
  pic_cc_H3  0.384      0.274      0.452          9.4         14.4 31    0.794 0.948 1.906   pic
  pic_cc_H2  0.345      0.274      0.484          9.2         12.2 31    0.794 0.943 1.917   pic
pic_coll_H3  0.306      0.274      0.355          8.0         11.0 31    0.751 0.960 1.912   pic
  pic_cc_H1  0.287      0.226      0.387          7.0         10.8 31    0.778 0.950 1.902   pic
pic_coll_H1  0.236      0.177      0.323          5.2          9.4 31    0.756 0.947 1.897   pic
pic_coll_H2  0.203      0.113      0.290          5.2          7.4 31    0.746 0.952 1.897   pic
  sig_cc_H3  0.500      0.371      0.629         13.4         17.6 31    0.846 0.955 1.908   sig
  sig_cc_H2  0.397      0.290      0.452         10.0         14.6 31    0.828 0.958 1.920   sig
sig_coll_H3  0.355      0.290      0.419          9.6         12.4 31    0.796 0.953 1.882   sig
sig_coll_H1  0.342      0.290      0.436          8.2         13.0 31    0.818 0.948 1.890   sig
sig_coll_H2  0.342      0.226      0.468          8.8         12.4 31    0.808 0.950 1.878   sig
  sig_cc_H1  0.336      0.290      0.403          8.4         12.4 31    0.824 0.958 1.893   sig

## TEST folds, all 12 configurations (looked at AFTER the choice, not used for it)
| configuration | warned >= 1 s at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|
| pic_coll_H1 | 12% (5-17) | 22% (14-28) | 0.66 (0.60-0.72) [0.59-0.71] | 0.61 (0.58-0.63) [0.57-0.65] |
| pic_coll_H2 | 13% (6-20) | 23% (14-32) | 0.62 (0.58-0.66) [0.56-0.67] | 0.61 (0.58-0.63) [0.56-0.66] |
| pic_coll_H3 | 13% (3-20) | 24% (14-35) | 0.61 (0.57-0.65) [0.53-0.69] | 0.59 (0.56-0.62) [0.53-0.65] |
| pic_cc_H1 | 19% (13-23) | 27% (27-28) | 0.65 (0.60-0.71) [0.58-0.73] | 0.61 (0.59-0.64) [0.55-0.68] |
| pic_cc_H2 | 20% (16-25) | 28% (23-33) | 0.64 (0.59-0.70) [0.59-0.71] | 0.61 (0.56-0.66) [0.55-0.67] |
| pic_cc_H3 | 26% (20-39) | 32% (25-40) | 0.68 (0.63-0.72) [0.61-0.77] | 0.62 (0.60-0.64) [0.56-0.67] |
| sig_coll_H1 | 20% (18-24) | 33% (27-40) | 0.73 (0.69-0.77) [0.67-0.79] | 0.69 (0.68-0.71) [0.66-0.73] |
| sig_coll_H2 | 18% (13-25) | 30% (20-38) | 0.70 (0.68-0.73) [0.65-0.75] | 0.66 (0.64-0.69) [0.62-0.71] |
| sig_coll_H3 | 21% (15-28) | 35% (28-42) | 0.66 (0.60-0.72) [0.59-0.74] | 0.63 (0.61-0.66) [0.59-0.67] |
| sig_cc_H1 | 23% (9-33) | 34% (27-42) | 0.72 (0.71-0.73) [0.65-0.79] | 0.69 (0.65-0.71) [0.64-0.73] |
| sig_cc_H2 | 22% (17-28) | 36% (23-45) | 0.71 (0.69-0.75) [0.64-0.78] | 0.69 (0.66-0.71) [0.63-0.74] |
| sig_cc_H3 | 32% (30-37) | 43% (30-62) | 0.74 (0.72-0.77) [0.67-0.81] | 0.70 (0.65-0.73) [0.66-0.74] |

chosen now: {'pic': 'pic_cc_H3', 'sig': 'sig_cc_H3'}; round 2 used: {'pic': 'pic_cc_H2', 'sig': 'sig_coll_H2'}

## paired differences, round-2 choice vs re-chosen (maze folds)
model     which      config     other  target    mode  ours  theirs   diff     lo    hi
  pic   round 2   pic_cc_H2   ood_vib     1.0 matched 0.203   0.058  0.145  0.049 0.282
  pic   round 2   pic_cc_H2   ood_vib     2.0 matched 0.276   0.097  0.179  0.031 0.362
  pic   round 2   pic_cc_H2    ood_ae     1.0     raw 0.239   0.032  0.206  0.090 0.368
  pic   round 2   pic_cc_H2    ood_ae     2.0 matched 0.276   0.034  0.241  0.111 0.421
  pic   round 2   pic_cc_H2 corr_only     1.0 matched 0.203   0.296 -0.092 -0.283 0.120
  pic   round 2   pic_cc_H2 corr_only     2.0 matched 0.276   0.352 -0.077 -0.260 0.154
  pic re-chosen   pic_cc_H3   ood_vib     1.0 matched 0.258   0.058  0.200  0.082 0.329
  pic re-chosen   pic_cc_H3   ood_vib     2.0 matched 0.320   0.097  0.223  0.055 0.400
  pic re-chosen   pic_cc_H3    ood_ae     1.0     raw 0.277   0.032  0.245  0.126 0.374
  pic re-chosen   pic_cc_H3    ood_ae     2.0 matched 0.320   0.034  0.285  0.149 0.428
  pic re-chosen   pic_cc_H3 corr_only     1.0 matched 0.258   0.296 -0.038 -0.154 0.118
  pic re-chosen   pic_cc_H3 corr_only     2.0 matched 0.320   0.352 -0.033 -0.141 0.130
  sig   round 2 sig_coll_H2   ood_vib     1.0 matched 0.183   0.058  0.125 -0.017 0.316
  sig   round 2 sig_coll_H2   ood_vib     2.0 matched 0.296   0.097  0.199  0.049 0.390
  sig   round 2 sig_coll_H2    ood_ae     1.0     raw 0.194   0.032  0.161  0.009 0.350
  sig   round 2 sig_coll_H2    ood_ae     2.0 matched 0.296   0.034  0.262  0.099 0.467
  sig   round 2 sig_coll_H2 corr_only     1.0 matched 0.183   0.296 -0.112 -0.337 0.157
  sig   round 2 sig_coll_H2 corr_only     2.0 matched 0.296   0.352 -0.056 -0.287 0.230
  sig re-chosen   sig_cc_H3   ood_vib     1.0 matched 0.322   0.058  0.264  0.142 0.415
  sig re-chosen   sig_cc_H3   ood_vib     2.0 matched 0.430   0.097  0.333  0.170 0.512
  sig re-chosen   sig_cc_H3    ood_ae     1.0     raw 0.394   0.032  0.361  0.232 0.538
  sig re-chosen   sig_cc_H3    ood_ae     2.0 matched 0.430   0.034  0.396  0.270 0.549
  sig re-chosen   sig_cc_H3 corr_only     1.0 matched 0.322   0.296  0.026 -0.158 0.247
  sig re-chosen   sig_cc_H3 corr_only     2.0 matched 0.430   0.352  0.077 -0.062 0.296
