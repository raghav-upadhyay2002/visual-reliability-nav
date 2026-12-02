## reduced_fov, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.2/4) | 10% (0.4/4) | 1.09 / 2.08 | 2% (0.4/25) | 2% (0.4/25) | 0.51 (0.27-0.88) [0.38-0.58] | 0.46 (0.41-0.54) [0.41-0.49] |
| Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0% (0.0/4) | 0.00 / 0.00 | 0% (0.0/25) | 0% (0.0/25) | 0.25 [0.09-0.54] | 0.22 [0.18-0.28] |
| Corruption-only (oracle, constant per run) | 75% (3.0/4) | 100% (4.0/4) | 8.67 / 14.95 | 24% (6.0/25) | 44% (11.0/25) | 0.49 [0.45-0.50] | 0.50 [0.49-0.51] |
| OOD-KL (VIB) | 0% (0.0/4) | 0% (0.0/4) | 0.06 / 0.14 | 0% (0.0/25) | 0% (0.0/25) | 0.57 (0.51-0.63) [0.24-0.90] | 0.47 (0.44-0.52) [0.37-0.57] |
| OOD-AE | 5% (0.2/4) | 20% (0.8/4) | 0.60 / 1.54 | 4% (1.0/25) | 7% (1.8/25) | 0.57 (0.53-0.59) [0.30-0.89] | 0.52 (0.49-0.56) [0.44-0.62] |
| Ours: picture only | 0% (0.0/4) | 10% (0.4/4) | 3.17 / 5.30 | 11% (2.8/25) | 19% (4.8/25) | 0.38 (0.20-0.65) [0.20-0.68] | 0.47 (0.41-0.61) [0.40-0.53] |
| Ours: picture + signals | 20% (0.8/4) | 20% (0.8/4) | 4.58 / 6.67 | 16% (4.0/25) | 26% (6.6/25) | 0.51 (0.42-0.65) [0.24-0.72] | 0.60 (0.58-0.62) [0.51-0.68] |

## occlusion, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | nan% (nan/0) | nan% (nan/0) | 1.03 / 1.98 | 6% (0.4/7) | 6% (0.4/7) | - | 0.46 (0.36-0.62) [0.43-0.52] |
| Blocked rule (wall_ahead_m) | nan% (nan/0) | nan% (nan/0) | 0.00 / 0.00 | 0% (0.0/7) | 0% (0.0/7) | - | 0.41 [0.23-0.57] |
| Corruption-only (oracle, constant per run) | nan% (nan/0) | nan% (nan/0) | 0.00 / 6.79 | 0% (0.0/7) | 14% (1.0/7) | - | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | nan% (nan/0) | nan% (nan/0) | 25.17 / 26.32 | 100% (7.0/7) | 100% (7.0/7) | - | 0.73 (0.66-0.79) [0.57-0.80] |
| OOD-AE | nan% (nan/0) | nan% (nan/0) | 21.09 / 22.29 | 94% (6.6/7) | 100% (7.0/7) | - | 0.62 (0.57-0.64) [0.33-0.82] |
| Ours: picture only | nan% (nan/0) | nan% (nan/0) | 2.10 / 2.90 | 9% (0.6/7) | 9% (0.6/7) | - | 0.65 (0.55-0.79) [0.56-0.79] |
| Ours: picture + signals | nan% (nan/0) | nan% (nan/0) | 1.04 / 1.77 | 9% (0.6/7) | 14% (1.0/7) | - | 0.68 (0.60-0.75) [0.56-0.87] |

## motion_blur, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 2% (0.2/10) | 4% (0.4/10) | 1.08 / 2.06 | 2% (0.6/32) | 8% (2.4/32) | 0.49 (0.34-0.65) [0.44-0.54] | 0.48 (0.46-0.52) [0.46-0.51] |
| Blocked rule (wall_ahead_m) | 0% (0.0/10) | 0% (0.0/10) | 0.00 / 0.00 | 0% (0.0/32) | 0% (0.0/32) | 0.23 [0.07-0.59] | 0.25 [0.14-0.41] |
| Corruption-only (oracle, constant per run) | 0% (0.0/10) | 0% (0.0/10) | 2.91 / 8.47 | 3% (1.0/32) | 6% (2.0/32) | 0.50 [0.50-0.50] | 0.51 [0.50-0.54] |
| OOD-KL (VIB) | 0% (0.0/10) | 0% (0.0/10) | 0.00 / 0.00 | 0% (0.0/32) | 0% (0.0/32) | 0.35 (0.30-0.40) [0.23-0.48] | 0.32 (0.27-0.39) [0.15-0.56] |
| OOD-AE | 0% (0.0/10) | 0% (0.0/10) | 0.00 / 0.04 | 0% (0.0/32) | 0% (0.0/32) | 0.55 (0.51-0.59) [0.31-0.82] | 0.41 (0.34-0.48) [0.19-0.61] |
| Ours: picture only | 12% (1.2/10) | 40% (4.0/10) | 3.79 / 5.62 | 28% (8.8/32) | 42% (13.6/32) | 0.68 (0.60-0.80) [0.61-0.72] | 0.74 (0.71-0.80) [0.72-0.83] |
| Ours: picture + signals | 54% (5.4/10) | 62% (6.2/10) | 3.78 / 5.67 | 58% (18.6/32) | 68% (21.6/32) | 0.79 (0.75-0.84) [0.63-0.91] | 0.79 (0.76-0.83) [0.73-0.88] |

## pooled over the three, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 3% (0.4/14) | 6% (0.8/14) | 1.05 / 2.02 | 2% (1.4/64) | 5% (3.2/64) | 0.49 (0.39-0.60) [0.45-0.55] | 0.47 (0.43-0.51) [0.45-0.49] |
| Blocked rule (wall_ahead_m) | 0% (0.0/14) | 0% (0.0/14) | 0.00 / 0.00 | 0% (0.0/64) | 0% (0.0/64) | 0.24 [0.10-0.49] | 0.26 [0.18-0.32] |
| Corruption-only (oracle, constant per run) | 21% (3.0/14) | 29% (4.0/14) | 1.77 / 8.06 | 11% (7.0/64) | 22% (14.0/64) | 0.50 [0.48-0.50] | 0.50 [0.50-0.51] |
| OOD-KL (VIB) | 0% (0.0/14) | 0% (0.0/14) | 13.81 / 14.45 | 11% (7.0/64) | 11% (7.0/64) | 0.42 (0.39-0.44) [0.28-0.68] | 0.42 (0.40-0.44) [0.31-0.53] |
| OOD-AE | 1% (0.2/14) | 6% (0.8/14) | 11.62 / 12.37 | 12% (7.6/64) | 14% (8.8/64) | 0.56 (0.52-0.59) [0.36-0.80] | 0.48 (0.43-0.53) [0.34-0.60] |
| Ours: picture only | 9% (1.2/14) | 31% (4.4/14) | 2.81 / 4.10 | 19% (12.2/64) | 30% (19.0/64) | 0.59 (0.49-0.76) [0.36-0.67] | 0.62 (0.58-0.70) [0.54-0.67] |
| Ours: picture + signals | 44% (6.2/14) | 50% (7.0/14) | 2.34 / 3.61 | 36% (23.2/64) | 46% (29.2/64) | 0.71 (0.66-0.76) [0.42-0.82] | 0.70 (0.69-0.72) [0.62-0.76] |

## reduced_fov, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.2/4) | 5% (0.2/4) | 0.86 / 1.85 | 2% (0.4/25) | 2% (0.4/25) | 0.51 (0.27-0.88) [0.38-0.58] | 0.46 (0.41-0.54) [0.41-0.49] |
| Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0% (0.0/4) | 1.85 / 3.23 | 0% (0.0/25) | 0% (0.0/25) | 0.25 [0.09-0.54] | 0.22 [0.18-0.28] |
| Corruption-only (oracle, constant per run) | 0% (0.0/4) | 0% (0.0/4) | 2.57 / 3.63 | 4% (1.0/25) | 8% (2.0/25) | 0.49 [0.45-0.50] | 0.50 [0.49-0.51] |
| OOD-KL (VIB) | 25% (1.0/4) | 25% (1.0/4) | 5.49 / 6.37 | 20% (5.0/25) | 21% (5.2/25) | 0.57 (0.51-0.63) [0.24-0.90] | 0.47 (0.44-0.52) [0.37-0.57] |
| OOD-AE | 25% (1.0/4) | 25% (1.0/4) | 5.87 / 7.08 | 22% (5.4/25) | 24% (6.0/25) | 0.57 (0.53-0.59) [0.30-0.89] | 0.52 (0.49-0.56) [0.44-0.62] |
| Ours: picture only | 0% (0.0/4) | 0% (0.0/4) | 2.94 / 3.85 | 10% (2.4/25) | 14% (3.6/25) | 0.38 (0.20-0.65) [0.20-0.68] | 0.47 (0.41-0.61) [0.40-0.53] |
| Ours: picture + signals | 10% (0.4/4) | 10% (0.4/4) | 2.69 / 3.61 | 10% (2.4/25) | 11% (2.8/25) | 0.51 (0.42-0.65) [0.24-0.72] | 0.60 (0.58-0.62) [0.51-0.68] |

## occlusion, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | nan% (nan/0) | nan% (nan/0) | 1.05 / 2.02 | 6% (0.4/7) | 6% (0.4/7) | - | 0.46 (0.36-0.62) [0.43-0.52] |
| Blocked rule (wall_ahead_m) | nan% (nan/0) | nan% (nan/0) | 2.12 / 2.98 | 0% (0.0/7) | 0% (0.0/7) | - | 0.41 [0.23-0.57] |
| Corruption-only (oracle, constant per run) | nan% (nan/0) | nan% (nan/0) | 5.99 / 5.99 | 29% (2.0/7) | 29% (2.0/7) | - | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | nan% (nan/0) | nan% (nan/0) | 2.82 / 4.06 | 11% (0.8/7) | 14% (1.0/7) | - | 0.73 (0.66-0.79) [0.57-0.80] |
| OOD-AE | nan% (nan/0) | nan% (nan/0) | 5.32 / 6.18 | 14% (1.0/7) | 14% (1.0/7) | - | 0.62 (0.57-0.64) [0.33-0.82] |
| Ours: picture only | nan% (nan/0) | nan% (nan/0) | 1.45 / 2.40 | 6% (0.4/7) | 6% (0.4/7) | - | 0.65 (0.55-0.79) [0.56-0.79] |
| Ours: picture + signals | nan% (nan/0) | nan% (nan/0) | 1.32 / 2.17 | 11% (0.8/7) | 17% (1.2/7) | - | 0.68 (0.60-0.75) [0.56-0.87] |

## motion_blur, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 2% (0.2/10) | 6% (0.6/10) | 1.01 / 2.00 | 2% (0.6/32) | 8% (2.4/32) | 0.49 (0.34-0.65) [0.44-0.54] | 0.48 (0.46-0.52) [0.46-0.51] |
| Blocked rule (wall_ahead_m) | 0% (0.0/10) | 0% (0.0/10) | 7.20 / 7.68 | 0% (0.0/32) | 0% (0.0/32) | 0.23 [0.07-0.59] | 0.25 [0.14-0.41] |
| Corruption-only (oracle, constant per run) | 40% (4.0/10) | 40% (4.0/10) | 8.26 / 8.26 | 28% (9.0/32) | 28% (9.0/32) | 0.50 [0.50-0.50] | 0.51 [0.50-0.54] |
| OOD-KL (VIB) | 0% (0.0/10) | 0% (0.0/10) | 5.41 / 6.88 | 6% (2.0/32) | 6% (2.0/32) | 0.35 (0.30-0.40) [0.23-0.48] | 0.32 (0.27-0.39) [0.15-0.56] |
| OOD-AE | 0% (0.0/10) | 0% (0.0/10) | 4.97 / 6.04 | 0% (0.0/32) | 1% (0.4/32) | 0.55 (0.51-0.59) [0.31-0.82] | 0.41 (0.34-0.48) [0.19-0.61] |
| Ours: picture only | 8% (0.8/10) | 8% (0.8/10) | 2.75 / 3.72 | 19% (6.0/32) | 22% (7.0/32) | 0.68 (0.60-0.80) [0.61-0.72] | 0.74 (0.71-0.80) [0.72-0.83] |
| Ours: picture + signals | 40% (4.0/10) | 48% (4.8/10) | 2.88 / 3.64 | 45% (14.4/32) | 52% (16.6/32) | 0.79 (0.75-0.84) [0.63-0.91] | 0.79 (0.76-0.83) [0.73-0.88] |

## pooled over the three, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 3% (0.4/14) | 6% (0.8/14) | 1.02 / 2.00 | 2% (1.4/64) | 5% (3.2/64) | 0.49 (0.39-0.60) [0.45-0.55] | 0.47 (0.43-0.51) [0.45-0.49] |
| Blocked rule (wall_ahead_m) | 0% (0.0/14) | 0% (0.0/14) | 3.99 / 4.75 | 0% (0.0/64) | 0% (0.0/64) | 0.24 [0.10-0.49] | 0.26 [0.18-0.32] |
| Corruption-only (oracle, constant per run) | 29% (4.0/14) | 29% (4.0/14) | 6.56 / 6.64 | 19% (12.0/64) | 20% (13.0/64) | 0.50 [0.48-0.50] | 0.50 [0.50-0.51] |
| OOD-KL (VIB) | 7% (1.0/14) | 7% (1.0/14) | 4.00 / 5.29 | 12% (7.8/64) | 13% (8.2/64) | 0.42 (0.39-0.44) [0.28-0.68] | 0.42 (0.40-0.44) [0.31-0.53] |
| OOD-AE | 7% (1.0/14) | 7% (1.0/14) | 5.24 / 6.20 | 10% (6.4/64) | 12% (7.4/64) | 0.56 (0.52-0.59) [0.36-0.80] | 0.48 (0.43-0.53) [0.34-0.60] |
| Ours: picture only | 6% (0.8/14) | 6% (0.8/14) | 2.05 / 3.01 | 14% (8.8/64) | 17% (11.0/64) | 0.59 (0.49-0.76) [0.36-0.67] | 0.62 (0.58-0.70) [0.54-0.67] |
| Ours: picture + signals | 31% (4.4/14) | 37% (5.2/14) | 2.01 / 2.83 | 28% (17.6/64) | 32% (20.6/64) | 0.71 (0.66-0.76) [0.42-0.82] | 0.70 (0.69-0.72) [0.62-0.76] |

## paired differences (percentage points warned >= 1 s early; [95% over mazes]; raw = compared at the thresholds chosen for the target)
| held-out | calibration | events | ours minus | 1 /min | 2 /min |
|---|---|---|---|---|---|
| reduced_fov | exclude | collision | Ours: picture only - OOD-KL (VIB) | +0 [+0,+0] raw | +10 [+0,+40] raw |
| reduced_fov | exclude | collision | Ours: picture only - OOD-AE | -5 [-20,+0] raw | -22 [-89,+0] |
| reduced_fov | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -75 [-100,-4] raw | -90 [-100,-60] raw |
| reduced_fov | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +20 [+0,+80] raw | +20 [+0,+80] raw |
| reduced_fov | exclude | collision | Ours: picture + signals - OOD-AE | +15 [-20,+80] raw | -20 [-89,+10] |
| reduced_fov | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | -55 [-100,-1] raw | -80 [-100,-20] raw |
| reduced_fov | exclude | close_call | Ours: picture only - OOD-KL (VIB) | +11 [+5,+20] raw | +19 [+9,+31] raw |
| reduced_fov | exclude | close_call | Ours: picture only - OOD-AE | +7 [-5,+19] raw | -2 [-19,+11] |
| reduced_fov | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -13 [-33,+8] raw | -25 [-50,+1] raw |
| reduced_fov | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | +16 [+5,+31] raw | +26 [+10,+47] raw |
| reduced_fov | exclude | close_call | Ours: picture + signals - OOD-AE | +12 [-3,+30] raw | -4 [-21,+9] |
| reduced_fov | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -8 [-29,+11] raw | -18 [-45,+10] raw |
| occlusion | exclude | collision | Ours: picture only - OOD-KL (VIB) | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | exclude | collision | Ours: picture only - OOD-AE | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +nan [+nan,+nan] raw | +nan [+nan,+nan] |
| occlusion | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | exclude | collision | Ours: picture + signals - OOD-AE | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +nan [+nan,+nan] | +nan [+nan,+nan] |
| occlusion | exclude | close_call | Ours: picture only - OOD-KL (VIB) | -91 [-100,-70] raw | -91 [-100,-70] raw |
| occlusion | exclude | close_call | Ours: picture only - OOD-AE | -86 [-100,-70] raw | -91 [-100,-70] raw |
| occlusion | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +9 [+0,+30] raw | -4 [-21,+0] |
| occlusion | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | -91 [-100,-60] raw | -86 [-100,-57] raw |
| occlusion | exclude | close_call | Ours: picture + signals - OOD-AE | -86 [-100,-60] raw | -86 [-100,-57] raw |
| occlusion | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -1 [-3,+0] | +5 [-3,+20] |
| motion_blur | exclude | collision | Ours: picture only - OOD-KL (VIB) | +12 [+0,+25] raw | +40 [+20,+45] raw |
| motion_blur | exclude | collision | Ours: picture only - OOD-AE | +12 [+0,+25] raw | +40 [+20,+45] raw |
| motion_blur | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +12 [+0,+25] raw | +40 [+20,+45] raw |
| motion_blur | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +54 [+0,+100] raw | +62 [+20,+100] raw |
| motion_blur | exclude | collision | Ours: picture + signals - OOD-AE | +54 [+0,+100] raw | +62 [+20,+100] raw |
| motion_blur | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +54 [+0,+100] raw | +62 [+20,+100] raw |
| motion_blur | exclude | close_call | Ours: picture only - OOD-KL (VIB) | +28 [+8,+60] raw | +42 [+18,+71] raw |
| motion_blur | exclude | close_call | Ours: picture only - OOD-AE | +28 [+8,+60] raw | +42 [+18,+71] raw |
| motion_blur | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +24 [-5,+57] raw | +36 [-11,+65] raw |
| motion_blur | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | +58 [+8,+94] raw | +68 [+29,+97] raw |
| motion_blur | exclude | close_call | Ours: picture + signals - OOD-AE | +58 [+8,+94] raw | +68 [+29,+97] raw |
| motion_blur | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +55 [-4,+92] raw | +61 [+0,+97] raw |
| pooled over the three | exclude | collision | Ours: picture only - OOD-KL (VIB) | +9 [+0,+17] raw | +31 [+0,+42] raw |
| pooled over the three | exclude | collision | Ours: picture only - OOD-AE | +7 [-7,+17] raw | +26 [-27,+41] raw |
| pooled over the three | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -13 [-67,+3] raw | -21 [-69,-1] |
| pooled over the three | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +44 [+0,+80] raw | +50 [+0,+81] raw |
| pooled over the three | exclude | collision | Ours: picture + signals - OOD-AE | +43 [-7,+80] raw | +44 [-27,+80] raw |
| pooled over the three | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +23 [-67,+60] raw | +17 [-69,+52] |
| pooled over the three | exclude | close_call | Ours: picture only - OOD-KL (VIB) | +8 [-13,+26] raw | +19 [-9,+38] raw |
| pooled over the three | exclude | close_call | Ours: picture only - OOD-AE | +7 [-14,+25] raw | +16 [-13,+36] raw |
| pooled over the three | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +8 [-10,+24] raw | +1 [-15,+18] |
| pooled over the three | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | +25 [-12,+55] raw | +35 [-2,+61] raw |
| pooled over the three | exclude | close_call | Ours: picture + signals - OOD-AE | +24 [-14,+54] raw | +32 [-9,+59] raw |
| pooled over the three | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +25 [-9,+50] raw | +20 [-11,+41] |
| reduced_fov | same | collision | Ours: picture only - OOD-KL (VIB) | -25 [-100,+0] raw | -25 [-100,+0] raw |
| reduced_fov | same | collision | Ours: picture only - OOD-AE | -25 [-100,+0] raw | -25 [-100,+0] raw |
| reduced_fov | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +0 [+0,+0] raw | +0 [+0,+0] raw |
| reduced_fov | same | collision | Ours: picture + signals - OOD-KL (VIB) | -15 [-100,+40] raw | -15 [-100,+40] raw |
| reduced_fov | same | collision | Ours: picture + signals - OOD-AE | -15 [-100,+40] raw | -15 [-100,+40] raw |
| reduced_fov | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +10 [+0,+40] raw | +10 [+0,+40] raw |
| reduced_fov | same | close_call | Ours: picture only - OOD-KL (VIB) | -10 [-35,+13] raw | -6 [-32,+18] raw |
| reduced_fov | same | close_call | Ours: picture only - OOD-AE | -12 [-33,+5] raw | -10 [-32,+10] raw |
| reduced_fov | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +6 [-7,+18] raw | +6 [-6,+20] raw |
| reduced_fov | same | close_call | Ours: picture + signals - OOD-KL (VIB) | -10 [-36,+12] raw | -10 [-37,+15] raw |
| reduced_fov | same | close_call | Ours: picture + signals - OOD-AE | -12 [-34,+6] raw | -13 [-36,+8] raw |
| reduced_fov | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +6 [-7,+17] raw | +3 [-9,+14] raw |
| occlusion | same | collision | Ours: picture only - OOD-KL (VIB) | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | same | collision | Ours: picture only - OOD-AE | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | same | collision | Ours: picture + signals - OOD-KL (VIB) | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | same | collision | Ours: picture + signals - OOD-AE | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +nan [+nan,+nan] raw | +nan [+nan,+nan] raw |
| occlusion | same | close_call | Ours: picture only - OOD-KL (VIB) | -6 [-40,+24] raw | -9 [-51,+24] raw |
| occlusion | same | close_call | Ours: picture only - OOD-AE | -9 [-51,+24] raw | -9 [-51,+24] raw |
| occlusion | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -23 [-80,+0] raw | -23 [-80,+0] raw |
| occlusion | same | close_call | Ours: picture + signals - OOD-KL (VIB) | +0 [-30,+36] raw | +3 [-40,+60] raw |
| occlusion | same | close_call | Ours: picture + signals - OOD-AE | -3 [-40,+36] raw | +3 [-40,+60] raw |
| occlusion | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -17 [-70,+8] raw | -11 [-60,+10] raw |
| motion_blur | same | collision | Ours: picture only - OOD-KL (VIB) | +8 [+0,+20] raw | +8 [+0,+20] raw |
| motion_blur | same | collision | Ours: picture only - OOD-AE | +8 [+0,+20] raw | +8 [+0,+20] raw |
| motion_blur | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -32 [-100,+20] raw | -32 [-100,+20] raw |
| motion_blur | same | collision | Ours: picture + signals - OOD-KL (VIB) | +40 [+0,+100] raw | +48 [+0,+100] raw |
| motion_blur | same | collision | Ours: picture + signals - OOD-AE | +40 [+0,+100] raw | +48 [+0,+100] raw |
| motion_blur | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +0 [-100,+100] raw | +8 [-80,+100] raw |
| motion_blur | same | close_call | Ours: picture only - OOD-KL (VIB) | +12 [-24,+51] raw | +16 [-22,+52] raw |
| motion_blur | same | close_call | Ours: picture only - OOD-AE | +19 [+3,+58] raw | +21 [+0,+57] raw |
| motion_blur | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -9 [-46,+53] raw | -6 [-40,+55] raw |
| motion_blur | same | close_call | Ours: picture + signals - OOD-KL (VIB) | +39 [-20,+90] raw | +46 [-20,+94] raw |
| motion_blur | same | close_call | Ours: picture + signals - OOD-AE | +45 [+8,+91] raw | +51 [+5,+94] raw |
| motion_blur | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +17 [-37,+90] raw | +24 [-28,+94] raw |
| pooled over the three | same | collision | Ours: picture only - OOD-KL (VIB) | -1 [-38,+12] raw | -1 [-38,+12] raw |
| pooled over the three | same | collision | Ours: picture only - OOD-AE | -1 [-38,+12] raw | -1 [-38,+12] raw |
| pooled over the three | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -23 [-80,+13] raw | -23 [-80,+13] raw |
| pooled over the three | same | collision | Ours: picture + signals - OOD-KL (VIB) | +24 [-38,+72] raw | +30 [-33,+72] raw |
| pooled over the three | same | collision | Ours: picture + signals - OOD-AE | +24 [-38,+72] raw | +30 [-33,+72] raw |
| pooled over the three | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +3 [-80,+73] raw | +9 [-64,+73] raw |
| pooled over the three | same | close_call | Ours: picture only - OOD-KL (VIB) | +2 [-22,+20] raw | +4 [-21,+23] raw |
| pooled over the three | same | close_call | Ours: picture only - OOD-AE | +4 [-16,+19] raw | +6 [-16,+22] raw |
| pooled over the three | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -5 [-25,+22] raw | -3 [-24,+25] raw |
| pooled over the three | same | close_call | Ours: picture + signals - OOD-KL (VIB) | +15 [-22,+44] raw | +19 [-23,+49] raw |
| pooled over the three | same | close_call | Ours: picture + signals - OOD-AE | +18 [-16,+43] raw | +21 [-18,+48] raw |
| pooled over the three | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +9 [-19,+45] raw | +12 [-15,+49] raw |
