## table 1 (main; share (min-max over seeds); timing AUC mean (min-max) [95% bootstrap over mazes])
| method | collisions warned >= 1 s early at 1 false alarm/min | at 2 false alarms/min | timing AUC, collisions (31) | timing AUC, close calls |
|---|---|---|---|---|
| Random | 3% (0-6) | 6% (3-10) | 0.50 (0.48-0.53) [0.45-0.55] | 0.52 (0.50-0.54) [0.50-0.54] |
| Blocked rule (wall_ahead_m) | not reached | not reached | 0.34 [0.26-0.44] | 0.33 [0.29-0.36] |
| Corruption-only (oracle, constant per run) | 30% | 35% | 0.50 [0.50-0.50] | 0.50 [0.49-0.50] |
| OOD-KL (VIB) | 6% (3-9) | 10% (10-10) | 0.45 (0.43-0.48) [0.37-0.55] | 0.45 (0.43-0.47) [0.39-0.51] |
| OOD-AE | not reached | 3% (3-4) | 0.52 (0.48-0.54) [0.44-0.62] | 0.55 (0.53-0.58) [0.47-0.62] |
| Ours: picture only | 20% (16-25) | 28% (23-33) | 0.64 (0.59-0.70) [0.59-0.71] | 0.61 (0.56-0.66) [0.55-0.67] |
| Ours: picture + signals | 18% (13-25) | 30% (20-38) | 0.70 (0.68-0.73) [0.65-0.75] | 0.66 (0.64-0.69) [0.62-0.71] |

## table 1b (share with 95% interval over mazes)
| method | at 1 /min | at 2 /min | events used for timing (collisions / close calls) |
|---|---|---|---|
| Random | 3% (0-6) [1-6] | 6% (3-10) [4-9] | 31 / 127 |
| Blocked rule (wall_ahead_m) | not reached | not reached | 31 / 127 |
| Corruption-only (oracle, constant per run) | 30% [14-46] | 35% [21-49] | 31 / 127 |
| OOD-KL (VIB) | 6% (3-9) [0-14] | 10% (10-10) [0-20] | 31 / 127 |
| OOD-AE | not reached | 3% (3-4) [0-12] | 31 / 127 |
| Ours: picture only | 20% (16-25) [10-36] | 28% (23-33) [14-47] | 31 / 127 |
| Ours: picture + signals | 18% (13-25) [6-37] | 30% (20-38) [16-49] | 31 / 127 |

## table 2: thresholds chosen for 1 false alarms/min (raw, not interpolated); false alarms per minute per corruption
| method | collisions warned >= 1 s (count) | FA/min reached | clean | low_ill | mot_blur | defocus | occl | noise | bri_con | red_fov |
|---|---|---|---|---|---|---|---|---|---|---|
| Random | 3% (0-6) (1.0/31) | 0.96 (0.94-0.98) | 1.09 | 0.92 | 0.98 | 0.93 | 0.94 | 0.97 | 1.02 | 1.12 |
| Blocked rule (wall_ahead_m) | 13% (4.0/31) | 6.12 (6.12-6.12) | 0.00 | 0.00 | 5.85 | 18.41 | 2.26 | 13.18 | 0.00 | 0.00 |
| Corruption-only (oracle, constant per run) | 26% (8.0/31) | 0.77 (0.77-0.77) | 0.00 | 0.00 | 0.00 | 0.89 | 1.35 | 0.00 | 0.00 | 6.09 |
| OOD-KL (VIB) | 6% (3-10) (2.0/31) | 1.11 (1.00-1.28) | 0.01 | 0.00 | 0.03 | 0.00 | 5.95 | 0.00 | 0.05 | 0.05 |
| OOD-AE | 3% (1.0/31) | 1.75 (1.59-2.01) | 1.29 | 0.00 | 0.12 | 0.15 | 7.13 | 1.36 | 1.61 | 0.45 |
| Ours: picture only | 24% (23-26) (7.4/31) | 1.55 (1.15-2.01) | 2.74 | 0.27 | 2.72 | 2.32 | 0.95 | 1.09 | 1.48 | 4.34 |
| Ours: picture + signals | 19% (16-23) (6.0/31) | 1.29 (0.50-1.82) | 2.72 | 0.41 | 2.09 | 1.35 | 0.95 | 1.15 | 0.82 | 4.21 |

## table 2: thresholds chosen for 2 false alarms/min (raw, not interpolated); false alarms per minute per corruption
| method | collisions warned >= 1 s (count) | FA/min reached | clean | low_ill | mot_blur | defocus | occl | noise | bri_con | red_fov |
|---|---|---|---|---|---|---|---|---|---|---|
| Random | 6% (3-10) (1.8/31) | 1.96 (1.93-2.00) | 2.01 | 1.91 | 1.96 | 1.91 | 1.95 | 1.97 | 2.02 | 2.11 |
| Blocked rule (wall_ahead_m) | 13% (4.0/31) | 6.12 (6.12-6.12) | 0.00 | 0.00 | 5.85 | 18.41 | 2.26 | 13.18 | 0.00 | 0.00 |
| Corruption-only (oracle, constant per run) | 32% (10.0/31) | 1.20 (1.20-1.20) | 0.00 | 0.00 | 3.44 | 0.89 | 1.35 | 0.00 | 0.00 | 6.09 |
| OOD-KL (VIB) | 10% (3.0/31) | 1.97 (1.88-2.08) | 0.08 | 0.00 | 0.07 | 0.01 | 10.35 | 0.01 | 0.49 | 0.08 |
| OOD-AE | 5% (3-6) (1.4/31) | 2.86 (2.66-3.05) | 1.83 | 0.01 | 0.39 | 0.67 | 11.06 | 2.14 | 2.29 | 1.78 |
| Ours: picture only | 33% (26-42) (10.2/31) | 2.40 (1.81-2.99) | 4.27 | 0.44 | 4.18 | 3.56 | 1.38 | 2.06 | 2.14 | 6.36 |
| Ours: picture + signals | 32% (26-39) (9.8/31) | 2.09 (1.21-2.60) | 4.18 | 0.78 | 3.28 | 2.32 | 1.49 | 1.89 | 1.61 | 6.25 |

## timing differences (mean AUC difference [95% interval over mazes])
| timing AUC, ours minus ... | collisions | close calls |
|---|---|---|
| Ours: picture only - OOD-KL (VIB) | +0.19 [+0.08 to +0.29] | +0.16 [+0.08 to +0.24] |
| Ours: picture only - OOD-AE | +0.12 [+0.04 to +0.19] | +0.06 [+0.00 to +0.12] |
| Ours: picture only - Corruption-only (oracle, constant per run) | +0.14 [+0.09 to +0.21] | +0.12 [+0.06 to +0.17] |
| Ours: picture + signals - OOD-KL (VIB) | +0.25 [+0.13 to +0.35] | +0.21 [+0.12 to +0.30] |
| Ours: picture + signals - OOD-AE | +0.18 [+0.07 to +0.27] | +0.11 [+0.04 to +0.21] |
| Ours: picture + signals - Corruption-only (oracle, constant per run) | +0.20 [+0.15 to +0.25] | +0.17 [+0.12 to +0.21] |

## close calls (127), matched false alarms
| method | close calls warned >= 1 s early at 1 /min | at 2 /min |
|---|---|---|
| Random | 3% (2-5) | 6% (3-8) |
| Blocked rule (wall_ahead_m) | not reached | not reached |
| Corruption-only (oracle, constant per run) | 20% | 27% |
| OOD-KL (VIB) | 5% (3-7) | 9% (9-10) |
| OOD-AE | not reached | 5% (5-6) |
| Ours: picture only | 13% (9-17) | 19% (14-22) |
| Ours: picture + signals | 14% (11-23) | 23% (15-35) |

## held-out corruptions pooled (30 collisions), A: threshold from validation runs WITHOUT the held-out corruption, target 1/min
| method | collisions warned >= 1 s (count) | FA/min reached | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|
| Random | 3% (0-7) (1.0/30) | 0.96 (0.93-0.98) | 0.50 (0.48-0.54) [0.46-0.55] | 0.52 (0.49-0.54) [0.50-0.54] |
| Blocked rule (wall_ahead_m) | 0% (0.0/30) | 0.00 (0.00-0.00) | 0.33 [0.26-0.43] | 0.33 [0.29-0.37] |
| Corruption-only (oracle, constant per run) | 20% (6.0/30) | 0.94 (0.94-0.94) | 0.50 [0.50-0.50] | 0.50 [0.49-0.50] |
| OOD-KL (VIB) | 12% (10-13) (3.6/30) | 6.77 (6.30-7.06) | 0.44 (0.41-0.46) [0.36-0.53] | 0.46 (0.44-0.48) [0.39-0.53] |
| OOD-AE | 13% (10-13) (3.8/30) | 6.52 (6.23-6.71) | 0.52 (0.48-0.54) [0.44-0.62] | 0.56 (0.54-0.58) [0.48-0.63] |
| Ours: picture only | 18% (3-27) (5.4/30) | 2.23 (1.68-2.78) | 0.60 (0.57-0.64) [0.53-0.69] | 0.59 (0.57-0.64) [0.53-0.66] |
| Ours: picture + signals | 22% (17-27) (6.6/30) | 1.96 (1.35-2.42) | 0.66 (0.64-0.70) [0.59-0.74] | 0.66 (0.63-0.69) [0.61-0.70] |

## held-out corruptions pooled (30 collisions), A: threshold from validation runs WITHOUT the held-out corruption, target 2/min
| method | collisions warned >= 1 s (count) | FA/min reached | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|
| Random | 6% (3-10) (1.8/30) | 1.94 (1.92-1.97) | 0.50 (0.48-0.54) [0.46-0.55] | 0.52 (0.49-0.54) [0.50-0.54] |
| Blocked rule (wall_ahead_m) | 0% (0.0/30) | 0.00 (0.00-0.00) | 0.33 [0.26-0.43] | 0.33 [0.29-0.37] |
| Corruption-only (oracle, constant per run) | 23% (7.0/30) | 4.83 (4.83-4.83) | 0.50 [0.50-0.50] | 0.50 [0.49-0.50] |
| OOD-KL (VIB) | 12% (10-13) (3.6/30) | 7.27 (6.77-7.59) | 0.44 (0.41-0.46) [0.36-0.53] | 0.46 (0.44-0.48) [0.39-0.53] |
| OOD-AE | 13% (10-13) (3.8/30) | 7.19 (7.13-7.24) | 0.52 (0.48-0.54) [0.44-0.62] | 0.56 (0.54-0.58) [0.48-0.63] |
| Ours: picture only | 21% (10-27) (6.2/30) | 3.29 (2.82-3.82) | 0.60 (0.57-0.64) [0.53-0.69] | 0.59 (0.57-0.64) [0.53-0.66] |
| Ours: picture + signals | 30% (27-40) (9.0/30) | 3.12 (2.60-3.43) | 0.66 (0.64-0.70) [0.59-0.74] | 0.66 (0.63-0.69) [0.61-0.70] |

## held-out corruptions pooled (30 collisions), B: threshold from validation runs OF the held-out corruption, target 1/min
| method | collisions warned >= 1 s (count) | FA/min reached | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|
| Random | 3% (0-7) (1.0/30) | 0.93 (0.89-0.96) | 0.50 (0.48-0.54) [0.46-0.55] | 0.52 (0.49-0.54) [0.50-0.54] |
| Blocked rule (wall_ahead_m) | 3% (1.0/30) | 6.67 (6.67-6.67) | 0.33 [0.26-0.43] | 0.33 [0.29-0.37] |
| Corruption-only (oracle, constant per run) | 43% (13.0/30) | 7.91 (7.91-7.91) | 0.50 [0.50-0.50] | 0.50 [0.49-0.50] |
| OOD-KL (VIB) | 10% (3.0/30) | 4.72 (4.22-5.17) | 0.44 (0.41-0.46) [0.36-0.53] | 0.46 (0.44-0.48) [0.39-0.53] |
| OOD-AE | 17% (5.0/30) | 6.51 (6.29-6.82) | 0.52 (0.48-0.54) [0.44-0.62] | 0.56 (0.54-0.58) [0.48-0.63] |
| Ours: picture only | 12% (3-20) (3.6/30) | 1.96 (1.65-2.51) | 0.60 (0.57-0.64) [0.53-0.69] | 0.59 (0.57-0.64) [0.53-0.66] |
| Ours: picture + signals | 13% (10-17) (4.0/30) | 1.83 (1.17-2.68) | 0.66 (0.64-0.70) [0.59-0.74] | 0.66 (0.63-0.69) [0.61-0.70] |

## held-out corruptions pooled (30 collisions), B: threshold from validation runs OF the held-out corruption, target 2/min
| method | collisions warned >= 1 s (count) | FA/min reached | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|
| Random | 6% (3-10) (1.8/30) | 1.90 (1.85-1.95) | 0.50 (0.48-0.54) [0.46-0.55] | 0.52 (0.49-0.54) [0.50-0.54] |
| Blocked rule (wall_ahead_m) | 7% (2.0/30) | 7.25 (7.25-7.25) | 0.33 [0.26-0.43] | 0.33 [0.29-0.37] |
| Corruption-only (oracle, constant per run) | 43% (13.0/30) | 7.95 (7.95-7.95) | 0.50 [0.50-0.50] | 0.50 [0.49-0.50] |
| OOD-KL (VIB) | 10% (3.0/30) | 6.15 (5.37-6.79) | 0.44 (0.41-0.46) [0.36-0.53] | 0.46 (0.44-0.48) [0.39-0.53] |
| OOD-AE | 19% (17-23) (5.8/30) | 8.11 (7.69-8.67) | 0.52 (0.48-0.54) [0.44-0.62] | 0.56 (0.54-0.58) [0.48-0.63] |
| Ours: picture only | 20% (7-30) (6.0/30) | 2.77 (2.46-3.43) | 0.60 (0.57-0.64) [0.53-0.69] | 0.59 (0.57-0.64) [0.53-0.66] |
| Ours: picture + signals | 19% (17-23) (5.6/30) | 2.77 (1.96-3.75) | 0.66 (0.64-0.70) [0.59-0.74] | 0.66 (0.63-0.69) [0.61-0.70] |

## per held-out corruption, A, target 1/min
| held-out | method | collisions warned (count) | FA/min on it | timing AUC collisions |
|---|---|---|---|---|
| reduced_fov | Random | 1% (0-7) (0.2/14) | 1.13 | 0.55 (0.47-0.63) [0.51-0.62] |
| reduced_fov | Blocked rule (wall_ahead_m) | 0% (0.0/14) | 0.00 | 0.29 [0.21-0.41] |
| reduced_fov | Corruption-only (oracle, constant per run) | 36% (5.0/14) | 5.46 | 0.50 [0.50-0.50] |
| reduced_fov | OOD-KL (VIB) | 0% (0.0/14) | 0.04 | 0.43 (0.33-0.47) [0.32-0.52] |
| reduced_fov | OOD-AE | 0% (0.0/14) | 0.39 | 0.52 (0.48-0.57) [0.44-0.67] |
| reduced_fov | Ours: picture only | 24% (7-43) (3.4/14) | 4.46 | 0.60 (0.51-0.63) [0.52-0.72] |
| reduced_fov | Ours: picture + signals | 17% (7-29) (2.4/14) | 5.09 | 0.64 (0.62-0.66) [0.59-0.77] |
| occlusion | Random | 5% (0-25) (0.2/4) | 0.92 | 0.50 (0.43-0.58) [0.38-0.76] |
| occlusion | Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0.00 | 0.58 [0.18-0.89] |
| occlusion | Corruption-only (oracle, constant per run) | 0% (0.0/4) | 0.00 | 0.50 [0.50-0.50] |
| occlusion | OOD-KL (VIB) | 90% (75-100) (3.6/4) | 19.60 | 0.51 (0.48-0.57) [0.11-0.92] |
| occlusion | OOD-AE | 95% (75-100) (3.8/4) | 18.61 | 0.33 (0.28-0.38) [0.08-0.56] |
| occlusion | Ours: picture only | 5% (0-25) (0.2/4) | 0.97 | 0.45 (0.32-0.60) [0.38-0.57] |
| occlusion | Ours: picture + signals | 10% (0-25) (0.4/4) | 1.36 | 0.50 (0.33-0.59) [0.31-0.72] |
| motion_blur | Random | 5% (0-12) (0.4/8) | 0.98 | 0.45 (0.29-0.57) [0.35-0.53] |
| motion_blur | Blocked rule (wall_ahead_m) | 0% (0.0/8) | 0.00 | 0.33 [0.18-0.58] |
| motion_blur | Corruption-only (oracle, constant per run) | 12% (1.0/8) | 1.30 | 0.50 [0.50-0.50] |
| motion_blur | OOD-KL (VIB) | 0% (0.0/8) | 0.03 | 0.37 (0.27-0.48) [0.13-0.63] |
| motion_blur | OOD-AE | 0% (0.0/8) | 0.10 | 0.61 (0.56-0.71) [0.38-0.80] |
| motion_blur | Ours: picture only | 22% (0-38) (1.8/8) | 2.59 | 0.67 (0.55-0.85) [0.51-0.84] |
| motion_blur | Ours: picture + signals | 40% (12-62) (3.2/8) | 1.68 | 0.73 (0.69-0.79) [0.50-0.91] |
| defocus_blur | Random | 5% (0-25) (0.2/4) | 0.92 | 0.45 (0.32-0.55) [0.45-0.45] |
| defocus_blur | Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0.00 | 0.23 [0.23-0.23] |
| defocus_blur | Corruption-only (oracle, constant per run) | 0% (0.0/4) | 0.00 | 0.50 [0.50-0.50] |
| defocus_blur | OOD-KL (VIB) | 0% (0.0/4) | 0.00 | 0.51 (0.38-0.61) [0.51-0.51] |
| defocus_blur | OOD-AE | 0% (0.0/4) | 0.11 | 0.54 (0.44-0.69) [0.54-0.54] |
| defocus_blur | Ours: picture only | 0% (0.0/4) | 2.54 | 0.63 (0.48-0.90) [0.63-0.63] |
| defocus_blur | Ours: picture + signals | 15% (0-75) (0.6/4) | 1.65 | 0.76 (0.66-0.86) [0.76-0.76] |

## held-out corruptions pooled, A, matched false-alarm rates
| method | collisions warned >= 1 s at 2 /min | at 4 /min |
|---|---|---|
| Random | 6% (3-10) | not reached |
| Blocked rule (wall_ahead_m) | not reached | not reached |
| Corruption-only (oracle, constant per run) | 22% | 23% |
| OOD-KL (VIB) | not reached | not reached |
| OOD-AE | not reached | not reached |
| Ours: picture only | 15% (3-23) | 23% (12-29) |
| Ours: picture + signals | 23% (17-32) | 38% (29-54) |

## held-out corruptions pooled, B, matched false-alarm rates
| method | collisions warned >= 1 s at 2 /min | at 4 /min |
|---|---|---|
| Random | 6% (4-10) | not reached |
| Blocked rule (wall_ahead_m) | not reached | not reached |
| Corruption-only (oracle, constant per run) | not reached | not reached |
| OOD-KL (VIB) | not reached | 8% (6-10) |
| OOD-AE | not reached | not reached |
| Ours: picture only | 13% (3-20) | 24% (19-30) |
| Ours: picture + signals | 14% (8-17) | 25% (18-29) |

## collisions warned >= 1 s early by group (thresholds for 2 /min)
| method | reduced_fov collisions warned (of 14) | other collisions warned (of 17) |
|---|---|---|
| Random | 0.8 | 1.0 |
| Blocked rule (wall_ahead_m) | 0.0 | 4.0 |
| Corruption-only (oracle, constant per run) | 8.0 | 2.0 |
| OOD-KL (VIB) | 0.0 | 3.0 |
| OOD-AE | 0.2 | 1.2 |
| Ours: picture only | 4.6 | 5.6 |
| Ours: picture + signals | 4.0 | 5.8 |

## sanity: AUC of the OOD score, corrupted pictures (severity 4-5) vs pictures of clean runs (0.5 = blind, 1 = perfect)
| OOD model | low_ill | mot_blur | defocus | occl | noise | bri_con | red_fov |
|---|---|---|---|---|---|---|---|
| OOD-KL (VIB) | 0.73 | 0.48 | 0.48 | 1.00 | 0.47 | 0.84 | 0.46 |
| OOD-AE | 0.13 | 0.34 | 0.34 | 0.95 | 0.57 | 0.74 | 0.41 |
