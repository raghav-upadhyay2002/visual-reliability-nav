# Round 9, Part A: offline comparison

Danger corruptions only (reduced_fov, occlusion, motion_blur), severity 4-5. Thresholds: validation data (train mazes), 0.75 / 1.5 / 3 warnings per driving minute. Intervals: 95% over 20 mazes.

### Test folds of the old recordings (models and rules never saw the maze)

| method | AUROC | AUPRC | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|
| ours (relative rule; chosen) | 0.758 [0.679, 0.835] | 0.0288 [0.0173, 0.0421] | 0.72 [0.65, 0.81] | 0.66 [0.62, 0.71] |
| ours, fixed rule | 0.811 [0.734, 0.881] | 0.0703 [0.0280, 0.1255] | 0.77 [0.68, 0.89] | 0.72 [0.68, 0.78] |
| ours without action history (picture only) | 0.764 [0.685, 0.839] | 0.0402 [0.0186, 0.0650] | 0.69 [0.59, 0.84] | 0.62 [0.55, 0.71] |
| ours without temporal information (single picture) | 0.758 [0.685, 0.829] | 0.0305 [0.0156, 0.0477] | 0.65 [0.55, 0.78] | 0.62 [0.57, 0.67] |
| brightness rule | 0.764 [0.674, 0.850] | 0.0350 [0.0128, 0.0643] | 0.63 [0.51, 0.79] | 0.62 [0.54, 0.70] |
| blur rule | 0.623 [0.526, 0.718] | 0.0090 [0.0046, 0.0143] | 0.36 [0.21, 0.52] | 0.51 [0.40, 0.60] |
| wall-share rule | 0.864 [0.819, 0.904] | 0.0182 [0.0124, 0.0246] | 0.71 [0.62, 0.82] | 0.64 [0.60, 0.70] |
| wall-share-rise rule | 0.583 [0.537, 0.635] | 0.0164 [0.0036, 0.0409] | 0.59 [0.52, 0.67] | 0.55 [0.52, 0.58] |
| logistic regression (signals) | 0.874 [0.838, 0.910] | 0.0631 [0.0164, 0.1509] | 0.73 [0.67, 0.82] | 0.71 [0.65, 0.76] |
| OOD-KL | 0.286 [0.211, 0.368] | 0.0035 [0.0019, 0.0056] | 0.44 [0.32, 0.56] | 0.43 [0.36, 0.51] |
| ours, frozen round-5 model (old labels) | 0.789 [0.699, 0.865] | 0.0477 [0.0192, 0.0820] | 0.74 [0.65, 0.86] | 0.67 [0.61, 0.75] |

**0.75 warnings per driving minute, threshold from the validation pictures (the achieved rate on the test pictures is shown)**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 0.71 [0.40, 1.10] | 0.70 [0.40, 1.09] | 24 [5, 50] | 8 [0, 18] |
| ours, fixed rule | 0.89 [0.23, 1.99] | 0.88 [0.23, 1.98] | 19 [0, 39] | 5 [0, 11] |
| ours without action history (picture only) | 1.97 [0.58, 4.08] | 1.96 [0.57, 4.07] | 38 [17, 62] | 19 [9, 34] |
| ours without temporal information (single picture) | 1.34 [0.42, 2.89] | 1.33 [0.42, 2.89] | 29 [10, 54] | 15 [6, 28] |
| brightness rule | 2.32 [0.10, 5.23] | 2.32 [0.10, 5.22] | 14 [0, 37] | 13 [2, 32] |
| blur rule | 1.54 [0.43, 3.14] | 1.53 [0.43, 3.13] | 14 [0, 38] | 10 [1, 23] |
| wall-share rule | 0.66 [0.46, 0.93] | 0.66 [0.46, 0.93] | 0 [0, 0] | 0 [0, 0] |
| wall-share-rise rule | 1.45 [0.36, 2.51] | 1.45 [0.36, 2.51] | 0 [0, 0] | 1 [0, 5] |
| logistic regression (signals) | 0.85 [0.60, 1.14] | 0.85 [0.60, 1.14] | 5 [0, 17] | 4 [0, 9] |
| OOD-KL | 2.37 [1.05, 4.02] | 2.37 [1.05, 4.02] | 5 [0, 17] | 6 [0, 16] |
| ours, frozen round-5 model (old labels) | 1.79 [0.42, 3.96] | 1.79 [0.42, 3.95] | 14 [0, 31] | 8 [1, 17] |

**1.5 warnings per driving minute, threshold from the validation pictures (the achieved rate on the test pictures is shown)**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 1.25 [0.78, 1.86] | 1.24 [0.77, 1.84] | 33 [13, 62] | 16 [8, 29] |
| ours, fixed rule | 1.55 [0.42, 3.24] | 1.54 [0.41, 3.23] | 24 [6, 46] | 8 [2, 17] |
| ours without action history (picture only) | 2.64 [1.01, 5.07] | 2.63 [1.00, 5.04] | 38 [17, 62] | 24 [11, 41] |
| ours without temporal information (single picture) | 2.49 [1.05, 4.56] | 2.48 [1.05, 4.54] | 29 [10, 54] | 20 [7, 38] |
| brightness rule | 2.79 [0.45, 6.23] | 2.79 [0.44, 6.22] | 14 [0, 37] | 13 [2, 32] |
| blur rule | 2.28 [0.80, 4.45] | 2.28 [0.80, 4.45] | 14 [0, 38] | 11 [3, 24] |
| wall-share rule | 1.56 [1.09, 2.17] | 1.56 [1.09, 2.17] | 14 [0, 33] | 5 [0, 13] |
| wall-share-rise rule | 2.30 [0.84, 3.68] | 2.30 [0.84, 3.68] | 0 [0, 0] | 1 [0, 5] |
| logistic regression (signals) | 1.69 [1.22, 2.27] | 1.69 [1.22, 2.26] | 5 [0, 17] | 8 [3, 14] |
| OOD-KL | 2.83 [1.30, 4.64] | 2.83 [1.30, 4.64] | 5 [0, 17] | 8 [0, 19] |
| ours, frozen round-5 model (old labels) | 2.62 [0.88, 5.25] | 2.62 [0.88, 5.24] | 19 [0, 39] | 10 [2, 23] |

**3.0 warnings per driving minute, threshold from the validation pictures (the achieved rate on the test pictures is shown)**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 2.58 [1.71, 3.54] | 2.56 [1.69, 3.51] | 38 [19, 63] | 19 [11, 31] |
| ours, fixed rule | 2.51 [1.05, 4.69] | 2.50 [1.04, 4.68] | 33 [15, 56] | 19 [7, 33] |
| ours without action history (picture only) | 3.82 [1.87, 6.68] | 3.81 [1.86, 6.67] | 43 [19, 70] | 28 [13, 47] |
| ours without temporal information (single picture) | 3.80 [1.97, 6.43] | 3.79 [1.95, 6.40] | 38 [17, 62] | 29 [15, 47] |
| brightness rule | 5.51 [2.13, 10.08] | 5.50 [2.12, 10.06] | 33 [11, 70] | 25 [8, 49] |
| blur rule | 3.19 [1.36, 5.81] | 3.18 [1.36, 5.80] | 24 [5, 46] | 16 [5, 29] |
| wall-share rule | 3.43 [2.34, 5.04] | 3.42 [2.33, 5.03] | 29 [11, 50] | 13 [5, 23] |
| wall-share-rise rule | 3.75 [2.12, 5.31] | 3.75 [2.12, 5.31] | 0 [0, 0] | 3 [0, 6] |
| logistic regression (signals) | 3.33 [2.46, 4.42] | 3.32 [2.45, 4.41] | 19 [5, 38] | 18 [8, 28] |
| OOD-KL | 3.13 [1.47, 5.01] | 3.13 [1.46, 5.00] | 5 [0, 17] | 8 [0, 19] |
| ours, frozen round-5 model (old labels) | 4.20 [1.92, 7.25] | 4.18 [1.91, 7.24] | 29 [7, 54] | 18 [8, 31] |

**0.75 warnings per driving minute, DIAGNOSTIC: threshold set on the test pictures themselves, so every method has the same rate**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 0.74 [0.49, 1.04] | 0.73 [0.48, 1.03] | 24 [7, 45] | 10 [3, 20] |
| ours, fixed rule | 0.75 [0.31, 1.28] | 0.74 [0.31, 1.27] | 24 [5, 44] | 13 [4, 25] |
| ours without action history (picture only) | 0.74 [0.32, 1.25] | 0.73 [0.32, 1.24] | 24 [6, 44] | 8 [1, 17] |
| ours without temporal information (single picture) | 0.75 [0.36, 1.22] | 0.74 [0.35, 1.21] | 19 [5, 38] | 9 [2, 19] |
| brightness rule | 0.75 [0.22, 1.55] | 0.74 [0.22, 1.55] | 19 [4, 41] | 11 [2, 27] |
| blur rule | 0.75 [0.27, 1.38] | 0.74 [0.27, 1.37] | 14 [0, 40] | 9 [0, 23] |
| wall-share rule | 0.74 [0.56, 1.01] | 0.74 [0.56, 1.01] | 0 [0, 0] | 0 [0, 0] |
| wall-share-rise rule | 0.75 [0.53, 0.96] | 0.75 [0.53, 0.96] | 0 [0, 0] | 1 [0, 5] |
| logistic regression (signals) | 0.75 [0.58, 0.93] | 0.75 [0.58, 0.92] | 0 [0, 0] | 4 [0, 9] |
| OOD-KL | 0.76 [0.40, 1.16] | 0.75 [0.39, 1.16] | 5 [0, 14] | 6 [0, 18] |
| ours, frozen round-5 model (old labels) | 0.75 [0.31, 1.28] | 0.74 [0.30, 1.27] | 24 [0, 48] | 10 [2, 21] |

**1.5 warnings per driving minute, DIAGNOSTIC: threshold set on the test pictures themselves, so every method has the same rate**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 1.51 [1.04, 2.04] | 1.50 [1.04, 2.02] | 33 [13, 62] | 14 [6, 25] |
| ours, fixed rule | 1.49 [0.65, 2.54] | 1.48 [0.64, 2.53] | 24 [5, 44] | 16 [5, 32] |
| ours without action history (picture only) | 1.48 [0.65, 2.50] | 1.48 [0.65, 2.49] | 29 [7, 55] | 15 [4, 32] |
| ours without temporal information (single picture) | 1.51 [0.73, 2.44] | 1.50 [0.72, 2.42] | 29 [7, 55] | 11 [3, 24] |
| brightness rule | 1.50 [0.45, 3.12] | 1.50 [0.45, 3.11] | 19 [4, 41] | 13 [3, 28] |
| blur rule | 1.49 [0.65, 2.58] | 1.48 [0.65, 2.56] | 19 [0, 50] | 11 [0, 28] |
| wall-share rule | 1.50 [1.15, 1.95] | 1.50 [1.15, 1.95] | 14 [0, 33] | 5 [0, 14] |
| wall-share-rise rule | 1.50 [1.11, 1.88] | 1.50 [1.11, 1.88] | 0 [0, 0] | 1 [0, 5] |
| logistic regression (signals) | 1.50 [1.21, 1.82] | 1.50 [1.21, 1.81] | 5 [0, 17] | 6 [1, 15] |
| OOD-KL | 1.51 [0.82, 2.28] | 1.51 [0.82, 2.28] | 5 [0, 14] | 13 [2, 24] |
| ours, frozen round-5 model (old labels) | 1.50 [0.65, 2.54] | 1.49 [0.65, 2.52] | 24 [0, 48] | 14 [4, 28] |

**3.0 warnings per driving minute, DIAGNOSTIC: threshold set on the test pictures themselves, so every method has the same rate**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 3.03 [2.22, 3.86] | 3.01 [2.21, 3.84] | 43 [19, 77] | 25 [15, 39] |
| ours, fixed rule | 3.01 [1.57, 4.82] | 3.00 [1.57, 4.80] | 48 [21, 80] | 27 [12, 44] |
| ours without action history (picture only) | 2.99 [1.36, 4.91] | 2.98 [1.35, 4.89] | 38 [12, 70] | 22 [8, 40] |
| ours without temporal information (single picture) | 2.97 [1.53, 4.63] | 2.96 [1.53, 4.60] | 33 [11, 61] | 19 [7, 36] |
| brightness rule | 3.02 [1.25, 5.45] | 3.01 [1.25, 5.44] | 24 [5, 50] | 16 [3, 34] |
| blur rule | 3.01 [1.51, 4.89] | 3.00 [1.51, 4.87] | 29 [6, 62] | 18 [3, 35] |
| wall-share rule | 3.00 [2.39, 3.73] | 3.00 [2.39, 3.73] | 19 [6, 35] | 10 [4, 20] |
| wall-share-rise rule | 3.00 [2.35, 3.59] | 3.00 [2.35, 3.59] | 0 [0, 0] | 1 [0, 5] |
| logistic regression (signals) | 2.99 [2.53, 3.55] | 2.99 [2.53, 3.54] | 19 [4, 43] | 15 [8, 27] |
| OOD-KL | 2.97 [1.91, 4.26] | 2.97 [1.91, 4.26] | 10 [0, 22] | 13 [2, 24] |
| ours, frozen round-5 model (old labels) | 3.01 [1.57, 4.90] | 3.00 [1.56, 4.88] | 29 [7, 55] | 16 [5, 33] |

**Ours (relative rule) minus each other method** (paired over the same mazes): mean over the three rates of the % of all events warned >= 1 s early, validation thresholds / same-rate thresholds, and AUROC:

| other method | early, points (validation thresholds) | early, points (same rate) | AUROC |
|---|---|---|---|
| ours, fixed rule | +4.3 [-6.5, +16.1] | -1.3 [-9.3, +5.5] | -0.054 [-0.118, -0.002] |
| ours without action history (picture only) | -9.0 [-23.6, +2.8] | +2.0 [-8.2, +11.7] | -0.006 [-0.071, +0.056] |
| ours without temporal information (single picture) | -5.7 [-19.6, +5.4] | +4.0 [-5.5, +13.6] | +0.000 [-0.061, +0.058] |
| brightness rule | +0.3 [-19.5, +17.5] | +5.0 [-11.0, +21.9] | -0.007 [-0.101, +0.092] |
| blur rule | +4.3 [-4.8, +14.9] | +5.7 [-6.7, +19.0] | +0.135 [+0.026, +0.258] |
| wall-share rule | +10.3 [-0.4, +22.3] | +13.7 [+3.1, +26.4] | -0.107 [-0.163, -0.054] |
| wall-share-rise rule | +16.7 [+6.5, +30.6] | +19.0 [+8.8, +32.2] | +0.175 [+0.087, +0.266] |
| logistic regression (signals) | +8.3 [-1.1, +19.7] | +11.7 [+2.5, +22.6] | -0.117 [-0.197, -0.046] |
| OOD-KL | +11.3 [+0.8, +25.6] | +10.3 [-6.6, +27.2] | +0.472 [+0.334, +0.600] |
| ours, frozen round-5 model (old labels) | +4.3 [-8.2, +15.4] | +4.0 [-7.3, +15.6] | -0.032 [-0.093, +0.029] |

Events in this set: 79 close calls (of which 21 collisions counted again as collisions), 551 driving minutes.

### Fresh-test runs (top-up sweep, models and rules never saw the maze)

| method | AUROC | AUPRC | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|
| ours (relative rule; chosen) | 0.691 [0.612, 0.775] | 0.0352 [0.0132, 0.0679] | 0.66 [0.29, 0.87] | 0.62 [0.54, 0.71] |
| ours, fixed rule | 0.851 [0.812, 0.887] | 0.0311 [0.0143, 0.0511] | 0.82 [0.53, 0.94] | 0.77 [0.69, 0.83] |
| ours without action history (picture only) | 0.781 [0.718, 0.842] | 0.0303 [0.0130, 0.0515] | 0.76 [0.32, 0.92] | 0.68 [0.54, 0.76] |
| ours without temporal information (single picture) | 0.766 [0.713, 0.820] | 0.0227 [0.0104, 0.0386] | 0.64 [0.29, 0.79] | 0.62 [0.53, 0.67] |
| brightness rule | 0.767 [0.683, 0.843] | 0.0425 [0.0199, 0.0713] | 0.65 [0.21, 0.84] | 0.67 [0.51, 0.77] |
| blur rule | 0.631 [0.566, 0.698] | 0.0102 [0.0044, 0.0170] | 0.39 [0.21, 0.84] | 0.42 [0.35, 0.52] |
| wall-share rule | 0.849 [0.797, 0.887] | 0.0198 [0.0117, 0.0290] | 0.80 [0.57, 0.91] | 0.74 [0.63, 0.82] |
| wall-share-rise rule | 0.508 [0.457, 0.558] | 0.0077 [0.0033, 0.0131] | 0.61 [0.44, 0.70] | 0.55 [0.47, 0.59] |
| logistic regression (signals) | 0.869 [0.841, 0.894] | 0.0206 [0.0117, 0.0310] | 0.84 [0.60, 0.95] | 0.79 [0.71, 0.85] |
| OOD-KL | 0.264 [0.208, 0.318] | 0.0046 [0.0021, 0.0080] | 0.36 [0.25, 0.66] | 0.40 [0.30, 0.53] |
| ours, frozen round-5 model (old labels) | 0.881 [0.849, 0.912] | 0.0356 [0.0188, 0.0558] | 0.86 [0.72, 0.95] | 0.81 [0.72, 0.86] |

**0.75 warnings per driving minute, threshold from the validation pictures (the achieved rate on the test pictures is shown)**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 1.15 [0.63, 1.84] | 1.14 [0.63, 1.81] | 43 [0, 88] | 23 [6, 46] |
| ours, fixed rule | 1.44 [0.41, 3.29] | 1.44 [0.41, 3.29] | 0 [0, 0] | 9 [0, 27] |
| ours without action history (picture only) | 3.30 [1.13, 6.03] | 3.29 [1.12, 6.01] | 36 [0, 83] | 34 [11, 56] |
| ours without temporal information (single picture) | 1.86 [0.52, 3.80] | 1.85 [0.51, 3.78] | 14 [0, 21] | 16 [6, 24] |
| brightness rule | 2.43 [0.11, 5.22] | 2.43 [0.11, 5.21] | 7 [0, 43] | 6 [0, 18] |
| blur rule | 2.53 [0.76, 4.89] | 2.51 [0.76, 4.87] | 50 [0, 92] | 27 [2, 56] |
| wall-share rule | 0.58 [0.40, 0.78] | 0.58 [0.40, 0.78] | 0 [0, 0] | 0 [0, 0] |
| wall-share-rise rule | 1.11 [0.40, 1.87] | 1.11 [0.40, 1.87] | 0 [0, 0] | 0 [0, 0] |
| logistic regression (signals) | 0.66 [0.48, 0.84] | 0.65 [0.48, 0.83] | 0 [0, 0] | 2 [0, 4] |
| OOD-KL | 2.28 [0.93, 3.78] | 2.28 [0.93, 3.78] | 0 [0, 0] | 3 [0, 7] |
| ours, frozen round-5 model (old labels) | 2.92 [0.71, 5.95] | 2.91 [0.71, 5.95] | 7 [0, 17] | 17 [9, 29] |

**1.5 warnings per driving minute, threshold from the validation pictures (the achieved rate on the test pictures is shown)**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 1.89 [1.14, 2.88] | 1.88 [1.14, 2.86] | 43 [0, 88] | 28 [9, 53] |
| ours, fixed rule | 2.33 [0.64, 4.71] | 2.33 [0.64, 4.71] | 0 [0, 0] | 14 [4, 32] |
| ours without action history (picture only) | 4.11 [1.65, 7.12] | 4.09 [1.64, 7.10] | 57 [0, 89] | 41 [12, 63] |
| ours without temporal information (single picture) | 3.46 [1.35, 5.98] | 3.44 [1.35, 5.96] | 50 [0, 83] | 38 [7, 60] |
| brightness rule | 2.91 [0.46, 5.88] | 2.91 [0.46, 5.87] | 7 [0, 43] | 8 [0, 23] |
| blur rule | 3.52 [1.33, 6.45] | 3.50 [1.33, 6.40] | 57 [0, 92] | 36 [11, 60] |
| wall-share rule | 1.52 [1.14, 1.95] | 1.51 [1.14, 1.95] | 7 [0, 17] | 8 [2, 16] |
| wall-share-rise rule | 1.78 [0.80, 2.82] | 1.78 [0.80, 2.82] | 0 [0, 0] | 0 [0, 0] |
| logistic regression (signals) | 1.49 [1.16, 1.84] | 1.48 [1.16, 1.82] | 14 [0, 21] | 9 [0, 14] |
| OOD-KL | 2.90 [1.30, 4.59] | 2.90 [1.30, 4.59] | 0 [0, 0] | 3 [0, 7] |
| ours, frozen round-5 model (old labels) | 3.80 [1.34, 6.92] | 3.78 [1.34, 6.90] | 43 [0, 89] | 33 [13, 55] |

**3.0 warnings per driving minute, threshold from the validation pictures (the achieved rate on the test pictures is shown)**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 3.41 [2.31, 4.74] | 3.40 [2.31, 4.70] | 50 [0, 88] | 30 [9, 53] |
| ours, fixed rule | 3.90 [1.61, 6.77] | 3.88 [1.60, 6.74] | 50 [0, 83] | 38 [16, 52] |
| ours without action history (picture only) | 5.12 [2.34, 8.39] | 5.10 [2.34, 8.36] | 71 [0, 100] | 48 [17, 69] |
| ours without temporal information (single picture) | 4.99 [2.36, 8.07] | 4.97 [2.34, 8.03] | 57 [0, 89] | 44 [11, 65] |
| brightness rule | 6.25 [2.67, 10.21] | 6.24 [2.66, 10.19] | 43 [0, 100] | 34 [6, 63] |
| blur rule | 4.50 [1.99, 7.69] | 4.48 [1.97, 7.67] | 71 [0, 92] | 44 [11, 63] |
| wall-share rule | 3.37 [2.44, 4.61] | 3.36 [2.43, 4.59] | 36 [0, 69] | 17 [6, 30] |
| wall-share-rise rule | 3.00 [1.73, 4.28] | 3.00 [1.73, 4.28] | 0 [0, 0] | 5 [0, 9] |
| logistic regression (signals) | 3.38 [2.71, 4.23] | 3.36 [2.70, 4.20] | 29 [0, 45] | 19 [3, 27] |
| OOD-KL | 3.43 [1.59, 5.33] | 3.43 [1.59, 5.33] | 0 [0, 0] | 3 [0, 7] |
| ours, frozen round-5 model (old labels) | 5.23 [2.40, 8.61] | 5.22 [2.38, 8.60] | 50 [0, 91] | 44 [21, 67] |

**0.75 warnings per driving minute, DIAGNOSTIC: threshold set on the test pictures themselves, so every method has the same rate**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 0.74 [0.48, 1.03] | 0.73 [0.48, 1.01] | 36 [0, 73] | 17 [4, 32] |
| ours, fixed rule | 0.75 [0.39, 1.14] | 0.75 [0.39, 1.14] | 0 [0, 0] | 6 [0, 13] |
| ours without action history (picture only) | 0.75 [0.33, 1.22] | 0.75 [0.33, 1.21] | 7 [0, 17] | 9 [2, 20] |
| ours without temporal information (single picture) | 0.75 [0.37, 1.18] | 0.75 [0.36, 1.18] | 0 [0, 0] | 3 [0, 10] |
| brightness rule | 0.74 [0.23, 1.38] | 0.74 [0.23, 1.38] | 0 [0, 0] | 6 [1, 16] |
| blur rule | 0.75 [0.26, 1.37] | 0.75 [0.26, 1.37] | 7 [0, 20] | 12 [0, 23] |
| wall-share rule | 0.75 [0.57, 0.96] | 0.75 [0.57, 0.96] | 0 [0, 0] | 0 [0, 0] |
| wall-share-rise rule | 0.75 [0.51, 0.96] | 0.75 [0.51, 0.96] | 0 [0, 0] | 2 [0, 5] |
| logistic regression (signals) | 0.75 [0.62, 0.89] | 0.74 [0.62, 0.88] | 0 [0, 0] | 0 [0, 0] |
| OOD-KL | 0.76 [0.41, 1.21] | 0.76 [0.41, 1.21] | 0 [0, 0] | 2 [0, 6] |
| ours, frozen round-5 model (old labels) | 0.75 [0.37, 1.16] | 0.75 [0.37, 1.16] | 7 [0, 17] | 9 [2, 17] |

**1.5 warnings per driving minute, DIAGNOSTIC: threshold set on the test pictures themselves, so every method has the same rate**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 1.48 [1.00, 2.01] | 1.47 [1.00, 1.99] | 43 [0, 88] | 22 [6, 38] |
| ours, fixed rule | 1.51 [0.93, 2.12] | 1.51 [0.93, 2.11] | 14 [0, 45] | 12 [6, 20] |
| ours without action history (picture only) | 1.49 [0.66, 2.41] | 1.48 [0.65, 2.40] | 29 [0, 58] | 19 [3, 41] |
| ours without temporal information (single picture) | 1.48 [0.70, 2.38] | 1.48 [0.70, 2.37] | 29 [0, 58] | 14 [2, 29] |
| brightness rule | 1.50 [0.49, 2.77] | 1.50 [0.49, 2.77] | 0 [0, 0] | 9 [2, 24] |
| blur rule | 1.49 [0.53, 2.68] | 1.48 [0.53, 2.65] | 36 [0, 80] | 23 [0, 39] |
| wall-share rule | 1.50 [1.18, 1.88] | 1.50 [1.18, 1.88] | 0 [0, 0] | 2 [0, 7] |
| wall-share-rise rule | 1.50 [1.07, 1.88] | 1.50 [1.07, 1.88] | 0 [0, 0] | 3 [0, 6] |
| logistic regression (signals) | 1.50 [1.25, 1.79] | 1.49 [1.24, 1.77] | 7 [0, 17] | 8 [0, 12] |
| OOD-KL | 1.52 [0.90, 2.27] | 1.52 [0.90, 2.27] | 0 [0, 0] | 2 [0, 6] |
| ours, frozen round-5 model (old labels) | 1.49 [0.71, 2.34] | 1.48 [0.70, 2.33] | 14 [0, 33] | 16 [4, 29] |

**3.0 warnings per driving minute, DIAGNOSTIC: threshold set on the test pictures themselves, so every method has the same rate**

| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |
|---|---|---|---|---|
| ours (relative rule; chosen) | 3.00 [2.14, 3.92] | 2.99 [2.12, 3.90] | 50 [0, 88] | 30 [12, 50] |
| ours, fixed rule | 2.95 [1.75, 4.29] | 2.94 [1.74, 4.26] | 43 [0, 88] | 31 [13, 52] |
| ours without action history (picture only) | 2.99 [1.39, 4.78] | 2.97 [1.38, 4.76] | 43 [0, 88] | 25 [7, 51] |
| ours without temporal information (single picture) | 3.00 [1.46, 4.75] | 3.00 [1.46, 4.74] | 43 [0, 88] | 22 [6, 44] |
| brightness rule | 2.97 [1.01, 5.48] | 2.97 [1.01, 5.48] | 0 [0, 0] | 17 [5, 42] |
| blur rule | 3.02 [1.18, 5.26] | 3.00 [1.18, 5.21] | 64 [0, 92] | 38 [0, 61] |
| wall-share rule | 2.98 [2.42, 3.61] | 2.97 [2.41, 3.60] | 7 [0, 17] | 14 [6, 22] |
| wall-share-rise rule | 2.99 [2.25, 3.63] | 2.98 [2.24, 3.63] | 0 [0, 0] | 8 [2, 13] |
| logistic regression (signals) | 2.98 [2.54, 3.49] | 2.97 [2.54, 3.47] | 29 [0, 45] | 14 [6, 18] |
| OOD-KL | 3.00 [1.91, 4.36] | 3.00 [1.91, 4.36] | 0 [0, 0] | 6 [0, 18] |
| ours, frozen round-5 model (old labels) | 2.99 [1.49, 4.60] | 2.98 [1.48, 4.58] | 36 [0, 83] | 28 [10, 49] |

**Ours (relative rule) minus each other method** (paired over the same mazes): mean over the three rates of the % of all events warned >= 1 s early, validation thresholds / same-rate thresholds, and AUROC:

| other method | early, points (validation thresholds) | early, points (same rate) | AUROC |
|---|---|---|---|
| ours, fixed rule | +10.7 [-17.4, +36.8] | +9.4 [-8.9, +23.6] | -0.160 [-0.239, -0.083] |
| ours without action history (picture only) | -13.2 [-27.8, +4.0] | +7.3 [-1.7, +11.9] | -0.090 [-0.193, +0.016] |
| ours without temporal information (single picture) | -3.4 [-19.4, +13.8] | +11.5 [-1.8, +20.5] | -0.075 [-0.175, +0.023] |
| brightness rule | +13.7 [-12.1, +48.9] | +17.5 [-10.6, +40.8] | -0.076 [-0.178, +0.026] |
| blur rule | -9.4 [-27.6, +9.8] | +0.0 [-21.6, +21.8] | +0.060 [-0.034, +0.156] |
| wall-share rule | +20.9 [-2.2, +43.8] | +21.8 [+3.9, +41.8] | -0.158 [-0.258, -0.044] |
| wall-share-rise rule | +29.1 [+6.6, +56.8] | +23.1 [+3.4, +44.9] | +0.183 [+0.096, +0.273] |
| logistic regression (signals) | +19.7 [-1.8, +47.9] | +18.4 [+0.9, +40.2] | -0.178 [-0.271, -0.080] |
| OOD-KL | +27.8 [+4.8, +56.1] | +23.9 [+1.9, +46.3] | +0.427 [+0.320, +0.547] |
| ours, frozen round-5 model (old labels) | -1.3 [-23.3, +13.8] | +8.5 [-7.8, +19.2] | -0.190 [-0.282, -0.096] |

Events in this set: 64 close calls (of which 14 collisions counted again as collisions), 440 driving minutes.

