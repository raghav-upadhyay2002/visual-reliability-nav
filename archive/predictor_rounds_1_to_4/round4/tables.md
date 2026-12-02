## reduced_fov, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 1% (0.2/14) | 6% (0.8/14) | 1.13 / 2.11 | 3% (1.6/61) | 5% (3.0/61) | 0.55 (0.47-0.63) [0.51-0.62] | 0.51 (0.47-0.57) [0.49-0.54] |
| Blocked rule (wall_ahead_m) | 0% (0.0/14) | 0% (0.0/14) | 0.00 / 0.00 | 0% (0.0/61) | 0% (0.0/61) | 0.29 [0.21-0.41] | 0.30 [0.22-0.37] |
| Corruption-only (oracle, constant per run) | 36% (5.0/14) | 36% (5.0/14) | 5.46 / 7.61 | 31% (19.0/61) | 38% (23.0/61) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 0% (0.0/14) | 0% (0.0/14) | 0.04 / 0.07 | 0% (0.0/61) | 0% (0.0/61) | 0.43 (0.33-0.47) [0.32-0.52] | 0.44 (0.39-0.49) [0.34-0.52] |
| OOD-AE | 0% (0.0/14) | 0% (0.0/14) | 0.39 / 1.57 | 2% (1.0/61) | 6% (3.4/61) | 0.52 (0.48-0.57) [0.44-0.67] | 0.54 (0.50-0.59) [0.44-0.63] |
| Ours: picture only | 19% (2.6/14) | 24% (3.4/14) | 3.29 / 5.59 | 12% (7.4/61) | 20% (12.2/61) | 0.57 (0.51-0.63) [0.50-0.67] | 0.57 (0.52-0.60) [0.50-0.63] |
| Ours: picture + signals | 16% (2.2/14) | 34% (4.8/14) | 4.85 / 7.37 | 12% (7.6/61) | 27% (16.4/61) | 0.65 (0.64-0.67) [0.55-0.75] | 0.66 (0.65-0.68) [0.58-0.72] |

## occlusion, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.2/4) | 5% (0.2/4) | 0.92 / 1.91 | 3% (0.6/21) | 9% (1.8/21) | 0.50 (0.43-0.58) [0.38-0.76] | 0.54 (0.48-0.62) [0.47-0.60] |
| Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0% (0.0/4) | 0.00 / 0.00 | 0% (0.0/21) | 0% (0.0/21) | 0.58 [0.18-0.89] | 0.47 [0.34-0.56] |
| Corruption-only (oracle, constant per run) | 0% (0.0/4) | 0% (0.0/4) | 0.00 / 3.96 | 0% (0.0/21) | 14% (3.0/21) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 90% (3.6/4) | 90% (3.6/4) | 19.60 / 20.99 | 78% (16.4/21) | 79% (16.6/21) | 0.51 (0.48-0.57) [0.11-0.92] | 0.58 (0.56-0.62) [0.46-0.72] |
| OOD-AE | 95% (3.8/4) | 95% (3.8/4) | 18.61 / 19.78 | 81% (17.0/21) | 83% (17.4/21) | 0.33 (0.28-0.38) [0.08-0.56] | 0.59 (0.55-0.62) [0.47-0.72] |
| Ours: picture only | 0% (0.0/4) | 5% (0.2/4) | 1.73 / 2.58 | 6% (1.2/21) | 8% (1.6/21) | 0.54 (0.41-0.64) [0.41-0.75] | 0.56 (0.53-0.58) [0.43-0.72] |
| Ours: picture + signals | 5% (0.2/4) | 5% (0.2/4) | 1.07 / 1.97 | 12% (2.6/21) | 15% (3.2/21) | 0.54 (0.23-0.72) [0.33-0.74] | 0.64 (0.59-0.70) [0.52-0.78] |

## motion_blur, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.4/8) | 8% (0.6/8) | 0.98 / 1.95 | 4% (0.8/21) | 8% (1.6/21) | 0.45 (0.29-0.57) [0.35-0.53] | 0.53 (0.38-0.61) [0.47-0.58] |
| Blocked rule (wall_ahead_m) | 0% (0.0/8) | 0% (0.0/8) | 0.00 / 0.00 | 0% (0.0/21) | 0% (0.0/21) | 0.33 [0.18-0.58] | 0.29 [0.20-0.39] |
| Corruption-only (oracle, constant per run) | 12% (1.0/8) | 25% (2.0/8) | 1.30 / 6.94 | 5% (1.0/21) | 24% (5.0/21) | 0.50 [0.50-0.50] | 0.49 [0.45-0.51] |
| OOD-KL (VIB) | 0% (0.0/8) | 0% (0.0/8) | 0.03 / 0.05 | 0% (0.0/21) | 0% (0.0/21) | 0.37 (0.27-0.48) [0.13-0.63] | 0.39 (0.35-0.43) [0.26-0.57] |
| OOD-AE | 0% (0.0/8) | 0% (0.0/8) | 0.10 / 0.30 | 0% (0.0/21) | 0% (0.0/21) | 0.61 (0.56-0.71) [0.38-0.80] | 0.52 (0.50-0.61) [0.39-0.72] |
| Ours: picture only | 28% (2.2/8) | 42% (3.4/8) | 3.01 / 4.88 | 24% (5.0/21) | 35% (7.4/21) | 0.73 (0.69-0.75) [0.54-0.87] | 0.67 (0.63-0.70) [0.56-0.75] |
| Ours: picture + signals | 52% (4.2/8) | 68% (5.4/8) | 2.65 / 4.38 | 44% (9.2/21) | 50% (10.6/21) | 0.76 (0.70-0.83) [0.52-0.90] | 0.79 (0.74-0.83) [0.68-0.88] |

## defocus_blur, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.2/4) | 5% (0.2/4) | 0.92 / 1.91 | 2% (0.2/10) | 2% (0.2/10) | 0.45 (0.32-0.55) [0.45-0.45] | 0.51 (0.46-0.60) [0.47-0.65] |
| Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0% (0.0/4) | 0.00 / 0.00 | 0% (0.0/10) | 0% (0.0/10) | 0.23 [0.23-0.23] | 0.35 [0.07-0.72] |
| Corruption-only (oracle, constant per run) | 0% (0.0/4) | 0% (0.0/4) | 0.00 / 3.12 | 0% (0.0/10) | 10% (1.0/10) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 0% (0.0/4) | 0% (0.0/4) | 0.00 / 0.01 | 0% (0.0/10) | 0% (0.0/10) | 0.51 (0.38-0.61) [0.51-0.51] | 0.47 (0.42-0.54) [0.27-0.93] |
| OOD-AE | 0% (0.0/4) | 0% (0.0/4) | 0.11 / 0.38 | 0% (0.0/10) | 0% (0.0/10) | 0.54 (0.44-0.69) [0.54-0.54] | 0.66 (0.62-0.73) [0.35-0.97] |
| Ours: picture only | 0% (0.0/4) | 0% (0.0/4) | 2.75 / 3.79 | 4% (0.4/10) | 4% (0.4/10) | 0.75 (0.58-0.87) [0.75-0.75] | 0.68 (0.64-0.75) [0.30-0.79] |
| Ours: picture + signals | 5% (0.2/4) | 10% (0.4/4) | 1.67 / 2.79 | 4% (0.4/10) | 10% (1.0/10) | 0.77 (0.62-0.87) [0.77-0.77] | 0.71 (0.63-0.79) [0.51-0.83] |

## pooled over the four, calibration A (threshold without the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 3% (1.0/30) | 6% (1.8/30) | 0.96 / 1.94 | 3% (3.2/113) | 6% (6.6/113) | 0.50 (0.48-0.54) [0.46-0.55] | 0.52 (0.49-0.54) [0.50-0.54] |
| Blocked rule (wall_ahead_m) | 0% (0.0/30) | 0% (0.0/30) | 0.00 / 0.00 | 0% (0.0/113) | 0% (0.0/113) | 0.33 [0.26-0.43] | 0.33 [0.29-0.37] |
| Corruption-only (oracle, constant per run) | 20% (6.0/30) | 23% (7.0/30) | 0.94 / 4.83 | 18% (20.0/113) | 28% (32.0/113) | 0.50 [0.50-0.50] | 0.50 [0.49-0.50] |
| OOD-KL (VIB) | 12% (3.6/30) | 12% (3.6/30) | 6.77 / 7.27 | 15% (16.4/113) | 15% (16.6/113) | 0.44 (0.41-0.46) [0.36-0.53] | 0.46 (0.44-0.48) [0.39-0.53] |
| OOD-AE | 13% (3.8/30) | 13% (3.8/30) | 6.52 / 7.19 | 16% (18.0/113) | 18% (20.8/113) | 0.52 (0.48-0.54) [0.44-0.62] | 0.56 (0.54-0.58) [0.48-0.63] |
| Ours: picture only | 16% (4.8/30) | 23% (7.0/30) | 2.52 / 3.84 | 12% (14.0/113) | 19% (21.6/113) | 0.63 (0.61-0.66) [0.55-0.72] | 0.60 (0.58-0.61) [0.54-0.65] |
| Ours: picture + signals | 23% (6.8/30) | 36% (10.8/30) | 2.06 / 3.41 | 18% (19.8/113) | 28% (31.2/113) | 0.68 (0.66-0.69) [0.59-0.77] | 0.69 (0.67-0.70) [0.64-0.73] |

## reduced_fov, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 1% (0.2/14) | 6% (0.8/14) | 0.90 / 1.82 | 2% (1.0/61) | 4% (2.6/61) | 0.55 (0.47-0.63) [0.51-0.62] | 0.51 (0.47-0.57) [0.49-0.54] |
| Blocked rule (wall_ahead_m) | 0% (0.0/14) | 0% (0.0/14) | 1.01 / 2.05 | 2% (1.0/61) | 7% (4.0/61) | 0.29 [0.21-0.41] | 0.30 [0.22-0.37] |
| Corruption-only (oracle, constant per run) | 50% (7.0/14) | 50% (7.0/14) | 4.93 / 4.93 | 31% (19.0/61) | 31% (19.0/61) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 7% (1.0/14) | 7% (1.0/14) | 4.17 / 4.94 | 10% (6.0/61) | 12% (7.2/61) | 0.43 (0.33-0.47) [0.32-0.52] | 0.44 (0.39-0.49) [0.34-0.52] |
| OOD-AE | 29% (4.0/14) | 33% (4.6/14) | 6.72 / 7.91 | 27% (16.2/61) | 31% (18.8/61) | 0.52 (0.48-0.57) [0.44-0.67] | 0.54 (0.50-0.59) [0.44-0.63] |
| Ours: picture only | 16% (2.2/14) | 17% (2.4/14) | 3.10 / 4.21 | 11% (6.8/61) | 14% (8.6/61) | 0.57 (0.51-0.63) [0.50-0.67] | 0.57 (0.52-0.60) [0.50-0.63] |
| Ours: picture + signals | 10% (1.4/14) | 17% (2.4/14) | 2.92 / 4.07 | 9% (5.2/61) | 12% (7.2/61) | 0.65 (0.64-0.67) [0.55-0.75] | 0.66 (0.65-0.68) [0.58-0.72] |

## occlusion, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.2/4) | 5% (0.2/4) | 0.95 / 1.95 | 3% (0.6/21) | 8% (1.6/21) | 0.50 (0.43-0.58) [0.38-0.76] | 0.54 (0.48-0.62) [0.47-0.60] |
| Blocked rule (wall_ahead_m) | 0% (0.0/4) | 25% (1.0/4) | 1.17 / 1.96 | 0% (0.0/21) | 19% (4.0/21) | 0.58 [0.18-0.89] | 0.47 [0.34-0.56] |
| Corruption-only (oracle, constant per run) | 0% (0.0/4) | 0% (0.0/4) | 3.87 / 3.98 | 0% (0.0/21) | 0% (0.0/21) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 25% (1.0/4) | 25% (1.0/4) | 2.00 / 2.89 | 14% (3.0/21) | 14% (3.0/21) | 0.51 (0.48-0.57) [0.11-0.92] | 0.58 (0.56-0.62) [0.46-0.72] |
| OOD-AE | 25% (1.0/4) | 25% (1.0/4) | 4.64 / 5.48 | 17% (3.6/21) | 18% (3.8/21) | 0.33 (0.28-0.38) [0.08-0.56] | 0.59 (0.55-0.62) [0.47-0.72] |
| Ours: picture only | 0% (0.0/4) | 5% (0.2/4) | 1.18 / 2.29 | 4% (0.8/21) | 7% (1.4/21) | 0.54 (0.41-0.64) [0.41-0.75] | 0.56 (0.53-0.58) [0.43-0.72] |
| Ours: picture + signals | 5% (0.2/4) | 5% (0.2/4) | 1.63 / 2.85 | 13% (2.8/21) | 17% (3.6/21) | 0.54 (0.23-0.72) [0.33-0.74] | 0.64 (0.59-0.70) [0.52-0.78] |

## motion_blur, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.4/8) | 8% (0.6/8) | 0.92 / 1.90 | 4% (0.8/21) | 7% (1.4/21) | 0.45 (0.29-0.57) [0.35-0.53] | 0.53 (0.38-0.61) [0.47-0.58] |
| Blocked rule (wall_ahead_m) | 12% (1.0/8) | 12% (1.0/8) | 9.23 / 10.02 | 5% (1.0/21) | 5% (1.0/21) | 0.33 [0.18-0.58] | 0.29 [0.20-0.39] |
| Corruption-only (oracle, constant per run) | 25% (2.0/8) | 25% (2.0/8) | 5.05 / 5.05 | 24% (5.0/21) | 24% (5.0/21) | 0.50 [0.50-0.50] | 0.49 [0.45-0.51] |
| OOD-KL (VIB) | 0% (0.0/8) | 0% (0.0/8) | 5.63 / 7.86 | 0% (0.0/21) | 7% (1.4/21) | 0.37 (0.27-0.48) [0.13-0.63] | 0.39 (0.35-0.43) [0.26-0.57] |
| OOD-AE | 0% (0.0/8) | 2% (0.2/8) | 7.38 / 9.35 | 5% (1.0/21) | 5% (1.0/21) | 0.61 (0.56-0.71) [0.38-0.80] | 0.52 (0.50-0.61) [0.39-0.72] |
| Ours: picture only | 20% (1.6/8) | 25% (2.0/8) | 2.21 / 3.10 | 16% (3.4/21) | 19% (4.0/21) | 0.73 (0.69-0.75) [0.54-0.87] | 0.67 (0.63-0.70) [0.56-0.75] |
| Ours: picture + signals | 42% (3.4/8) | 52% (4.2/8) | 1.98 / 2.63 | 33% (7.0/21) | 39% (8.2/21) | 0.76 (0.70-0.83) [0.52-0.90] | 0.79 (0.74-0.83) [0.68-0.88] |

## defocus_blur, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.2/4) | 5% (0.2/4) | 0.91 / 1.88 | 2% (0.2/10) | 2% (0.2/10) | 0.45 (0.32-0.55) [0.45-0.45] | 0.51 (0.46-0.60) [0.47-0.65] |
| Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0% (0.0/4) | 13.11 / 13.11 | 30% (3.0/10) | 30% (3.0/10) | 0.23 [0.23-0.23] | 0.35 [0.07-0.72] |
| Corruption-only (oracle, constant per run) | 100% (4.0/4) | 100% (4.0/4) | 15.88 / 15.88 | 100% (10.0/10) | 100% (10.0/10) | 0.50 [0.50-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 25% (1.0/4) | 25% (1.0/4) | 7.31 / 8.99 | 26% (2.6/10) | 32% (3.2/10) | 0.51 (0.38-0.61) [0.51-0.51] | 0.47 (0.42-0.54) [0.27-0.93] |
| OOD-AE | 0% (0.0/4) | 0% (0.0/4) | 7.89 / 10.24 | 20% (2.0/10) | 20% (2.0/10) | 0.54 (0.44-0.69) [0.54-0.54] | 0.66 (0.62-0.73) [0.35-0.97] |
| Ours: picture only | 0% (0.0/4) | 0% (0.0/4) | 2.67 / 3.07 | 4% (0.4/10) | 4% (0.4/10) | 0.75 (0.58-0.87) [0.75-0.75] | 0.68 (0.64-0.75) [0.30-0.79] |
| Ours: picture + signals | 5% (0.2/4) | 15% (0.6/4) | 2.01 / 3.22 | 6% (0.6/10) | 10% (1.0/10) | 0.77 (0.62-0.87) [0.77-0.77] | 0.71 (0.63-0.79) [0.51-0.83] |

## pooled over the four, calibration B (threshold from the held-out corruption)
| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 3% (1.0/30) | 6% (1.8/30) | 0.93 / 1.90 | 2% (2.6/113) | 5% (5.8/113) | 0.50 (0.48-0.54) [0.46-0.55] | 0.52 (0.49-0.54) [0.50-0.54] |
| Blocked rule (wall_ahead_m) | 3% (1.0/30) | 7% (2.0/30) | 6.67 / 7.25 | 4% (5.0/113) | 11% (12.0/113) | 0.33 [0.26-0.43] | 0.33 [0.29-0.37] |
| Corruption-only (oracle, constant per run) | 43% (13.0/30) | 43% (13.0/30) | 7.91 / 7.95 | 30% (34.0/113) | 30% (34.0/113) | 0.50 [0.50-0.50] | 0.50 [0.49-0.50] |
| OOD-KL (VIB) | 10% (3.0/30) | 10% (3.0/30) | 4.72 / 6.15 | 10% (11.6/113) | 13% (14.8/113) | 0.44 (0.41-0.46) [0.36-0.53] | 0.46 (0.44-0.48) [0.39-0.53] |
| OOD-AE | 17% (5.0/30) | 19% (5.8/30) | 6.51 / 8.11 | 20% (22.8/113) | 23% (25.6/113) | 0.52 (0.48-0.54) [0.44-0.62] | 0.56 (0.54-0.58) [0.48-0.63] |
| Ours: picture only | 13% (3.8/30) | 15% (4.6/30) | 2.10 / 2.94 | 10% (11.4/113) | 13% (14.4/113) | 0.63 (0.61-0.66) [0.55-0.72] | 0.60 (0.58-0.61) [0.54-0.65] |
| Ours: picture + signals | 17% (5.2/30) | 25% (7.4/30) | 1.98 / 3.05 | 14% (15.6/113) | 18% (20.0/113) | 0.68 (0.66-0.69) [0.59-0.77] | 0.69 (0.67-0.70) [0.64-0.73] |

## paired differences (percentage points warned >= 1 s early; [95% over mazes]; raw = compared at the thresholds chosen for the target)
| held-out | calibration | events | ours minus | 1 /min | 2 /min |
|---|---|---|---|---|---|
| reduced_fov | exclude | collision | Ours: picture only - OOD-KL (VIB) | +19 [+5,+32] raw | +24 [+7,+39] raw |
| reduced_fov | exclude | collision | Ours: picture only - OOD-AE | +19 [+5,+32] raw | +3 [+0,+8] |
| reduced_fov | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -17 [-68,+6] raw | -11 [-63,+13] raw |
| reduced_fov | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +16 [+2,+34] raw | +34 [+18,+56] raw |
| reduced_fov | exclude | collision | Ours: picture + signals - OOD-AE | +16 [+2,+34] raw | +2 [-3,+11] |
| reduced_fov | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | -20 [-60,-1] raw | -1 [-44,+19] raw |
| reduced_fov | exclude | close_call | Ours: picture only - OOD-KL (VIB) | +12 [+3,+21] raw | +20 [+7,+34] raw |
| reduced_fov | exclude | close_call | Ours: picture only - OOD-AE | +10 [-0,+21] raw | -0 [-16,+10] |
| reduced_fov | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -19 [-42,-2] raw | -18 [-49,+6] raw |
| reduced_fov | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | +12 [+4,+26] raw | +27 [+16,+43] raw |
| reduced_fov | exclude | close_call | Ours: picture + signals - OOD-AE | +11 [+1,+25] raw | -2 [-17,+8] |
| reduced_fov | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -19 [-37,-5] raw | -11 [-38,+9] raw |
| occlusion | exclude | collision | Ours: picture only - OOD-KL (VIB) | -90 [-100,-60] raw | -85 [-100,-60] raw |
| occlusion | exclude | collision | Ours: picture only - OOD-AE | -95 [-100,-80] raw | -90 [-100,-80] raw |
| occlusion | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +0 [+0,+0] | +0 [+0,+0] |
| occlusion | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | -85 [-100,-60] raw | -85 [-100,-60] raw |
| occlusion | exclude | collision | Ours: picture + signals - OOD-AE | -90 [-100,-80] raw | -90 [-100,-80] raw |
| occlusion | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +5 [+0,+16] | +5 [+0,+16] |
| occlusion | exclude | close_call | Ours: picture only - OOD-KL (VIB) | -72 [-92,-41] raw | -71 [-92,-40] raw |
| occlusion | exclude | close_call | Ours: picture only - OOD-AE | -75 [-90,-54] raw | -75 [-89,-54] raw |
| occlusion | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -6 [-31,+15] | -7 [-36,+17] |
| occlusion | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | -66 [-90,-27] raw | -64 [-90,-25] raw |
| occlusion | exclude | close_call | Ours: picture + signals - OOD-AE | -69 [-86,-44] raw | -68 [-86,-40] raw |
| occlusion | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +1 [-28,+30] | +2 [-32,+33] |
| motion_blur | exclude | collision | Ours: picture only - OOD-KL (VIB) | +28 [+7,+60] raw | +42 [+16,+67] raw |
| motion_blur | exclude | collision | Ours: picture only - OOD-AE | +13 [+0,+50] | +42 [+16,+67] raw |
| motion_blur | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +15 [-33,+53] raw | +8 [-40,+49] |
| motion_blur | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +52 [+13,+85] raw | +68 [+30,+93] raw |
| motion_blur | exclude | collision | Ours: picture + signals - OOD-AE | +52 [+13,+85] raw | +68 [+30,+93] raw |
| motion_blur | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +40 [-25,+85] raw | +32 [-31,+78] |
| motion_blur | exclude | close_call | Ours: picture only - OOD-KL (VIB) | +24 [+5,+45] raw | +35 [+11,+55] raw |
| motion_blur | exclude | close_call | Ours: picture only - OOD-AE | +9 [-5,+36] | +35 [+11,+55] raw |
| motion_blur | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +19 [-6,+43] raw | +10 [-19,+40] |
| motion_blur | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | +44 [+5,+70] raw | +50 [+13,+75] raw |
| motion_blur | exclude | close_call | Ours: picture + signals - OOD-AE | +44 [+5,+70] raw | +50 [+13,+75] raw |
| motion_blur | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +39 [-2,+69] raw | +29 [-14,+62] |
| defocus_blur | exclude | collision | Ours: picture only - OOD-KL (VIB) | +0 [+0,+0] raw | +0 [+0,+0] raw |
| defocus_blur | exclude | collision | Ours: picture only - OOD-AE | +0 [+0,+0] raw | +0 [+0,+0] |
| defocus_blur | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +0 [+0,+0] raw | +0 [+0,+0] |
| defocus_blur | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +5 [+5,+5] raw | +10 [+10,+10] raw |
| defocus_blur | exclude | collision | Ours: picture + signals - OOD-AE | +5 [+5,+5] | +9 [+9,+9] |
| defocus_blur | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +5 [+5,+5] | +9 [+9,+9] |
| defocus_blur | exclude | close_call | Ours: picture only - OOD-KL (VIB) | +4 [+0,+40] raw | +4 [+0,+40] raw |
| defocus_blur | exclude | close_call | Ours: picture only - OOD-AE | +4 [+0,+40] raw | -3 [-59,+20] |
| defocus_blur | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +4 [+0,+40] raw | -7 [-72,+1] |
| defocus_blur | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | +4 [+0,+20] raw | +10 [+0,+20] raw |
| defocus_blur | exclude | close_call | Ours: picture + signals - OOD-AE | +2 [+0,+3] | +3 [-39,+10] |
| defocus_blur | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -3 [-80,+25] | -0 [-92,+20] |
| pooled over the four | exclude | collision | Ours: picture only - OOD-KL (VIB) | +4 [-13,+23] raw | +11 [-8,+32] raw |
| pooled over the four | exclude | collision | Ours: picture only - OOD-AE | +3 [-15,+22] raw | +11 [-9,+32] raw |
| pooled over the four | exclude | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -4 [-24,+14] raw | -9 [-28,+10] |
| pooled over the four | exclude | collision | Ours: picture + signals - OOD-KL (VIB) | +11 [-9,+37] raw | +24 [+2,+51] raw |
| pooled over the four | exclude | collision | Ours: picture + signals - OOD-AE | +10 [-10,+36] raw | +23 [+1,+50] raw |
| pooled over the four | exclude | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | -6 [-27,+15] | +1 [-20,+25] |
| pooled over the four | exclude | close_call | Ours: picture only - OOD-KL (VIB) | -2 [-14,+10] raw | +4 [-10,+18] raw |
| pooled over the four | exclude | close_call | Ours: picture only - OOD-AE | -4 [-14,+7] raw | +1 [-14,+14] raw |
| pooled over the four | exclude | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -5 [-19,+7] raw | -13 [-27,+1] |
| pooled over the four | exclude | close_call | Ours: picture + signals - OOD-KL (VIB) | +3 [-10,+18] raw | +13 [-1,+28] raw |
| pooled over the four | exclude | close_call | Ours: picture + signals - OOD-AE | +2 [-10,+15] raw | +9 [-5,+24] raw |
| pooled over the four | exclude | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -6 [-18,+6] | -5 [-20,+12] |
| reduced_fov | same | collision | Ours: picture only - OOD-KL (VIB) | +9 [-27,+31] raw | +10 [-27,+35] raw |
| reduced_fov | same | collision | Ours: picture only - OOD-AE | -13 [-40,+5] raw | -16 [-45,+4] raw |
| reduced_fov | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -34 [-74,+10] raw | -33 [-74,+15] raw |
| reduced_fov | same | collision | Ours: picture + signals - OOD-KL (VIB) | +3 [-27,+22] raw | +10 [-24,+38] raw |
| reduced_fov | same | collision | Ours: picture + signals - OOD-AE | -19 [-55,+10] raw | -16 [-44,+6] raw |
| reduced_fov | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | -40 [-70,+0] raw | -33 [-65,+14] raw |
| reduced_fov | same | close_call | Ours: picture only - OOD-KL (VIB) | +1 [-20,+16] raw | +2 [-20,+19] raw |
| reduced_fov | same | close_call | Ours: picture only - OOD-AE | -15 [-40,+3] raw | -17 [-44,+4] raw |
| reduced_fov | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -20 [-38,+0] raw | -17 [-35,+4] raw |
| reduced_fov | same | close_call | Ours: picture + signals - OOD-KL (VIB) | -1 [-21,+13] raw | +0 [-21,+18] raw |
| reduced_fov | same | close_call | Ours: picture + signals - OOD-AE | -18 [-42,+0] raw | -19 [-44,+0] raw |
| reduced_fov | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -23 [-39,-2] raw | -19 [-37,+4] raw |
| occlusion | same | collision | Ours: picture only - OOD-KL (VIB) | -25 [-80,+0] raw | -21 [-66,+0] |
| occlusion | same | collision | Ours: picture only - OOD-AE | -25 [-80,+0] raw | -20 [-64,+0] raw |
| occlusion | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | +0 [+0,+0] raw | +5 [+0,+16] raw |
| occlusion | same | collision | Ours: picture + signals - OOD-KL (VIB) | -20 [-64,+0] raw | -20 [-64,+0] |
| occlusion | same | collision | Ours: picture + signals - OOD-AE | -20 [-64,+0] raw | -20 [-64,+0] raw |
| occlusion | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +5 [+0,+16] raw | +5 [+0,+16] raw |
| occlusion | same | close_call | Ours: picture only - OOD-KL (VIB) | -10 [-43,+12] raw | -9 [-40,+14] |
| occlusion | same | close_call | Ours: picture only - OOD-AE | -13 [-43,+3] raw | -11 [-40,+5] raw |
| occlusion | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +4 [+0,+13] raw | +7 [+0,+19] raw |
| occlusion | same | close_call | Ours: picture + signals - OOD-KL (VIB) | -1 [-35,+30] raw | -0 [-34,+31] |
| occlusion | same | close_call | Ours: picture + signals - OOD-AE | -4 [-37,+22] raw | -1 [-31,+25] raw |
| occlusion | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +13 [+1,+34] raw | +17 [+3,+39] raw |
| motion_blur | same | collision | Ours: picture only - OOD-KL (VIB) | +20 [+0,+52] raw | +25 [+5,+57] raw |
| motion_blur | same | collision | Ours: picture only - OOD-AE | +20 [+0,+52] raw | +22 [+5,+48] raw |
| motion_blur | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -5 [-67,+43] raw | +0 [-60,+46] raw |
| motion_blur | same | collision | Ours: picture + signals - OOD-KL (VIB) | +42 [+7,+78] raw | +52 [+20,+85] raw |
| motion_blur | same | collision | Ours: picture + signals - OOD-AE | +42 [+7,+78] raw | +50 [+20,+80] raw |
| motion_blur | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +18 [-55,+70] raw | +28 [-44,+78] raw |
| motion_blur | same | close_call | Ours: picture only - OOD-KL (VIB) | +16 [+0,+41] raw | +12 [-9,+39] raw |
| motion_blur | same | close_call | Ours: picture only - OOD-AE | +11 [-13,+37] raw | +14 [-10,+38] raw |
| motion_blur | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -8 [-48,+31] raw | -5 [-42,+33] raw |
| motion_blur | same | close_call | Ours: picture + signals - OOD-KL (VIB) | +33 [+5,+67] raw | +32 [-6,+68] raw |
| motion_blur | same | close_call | Ours: picture + signals - OOD-AE | +29 [-7,+63] raw | +34 [-4,+67] raw |
| motion_blur | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +10 [-40,+59] raw | +15 [-38,+63] raw |
| defocus_blur | same | collision | Ours: picture only - OOD-KL (VIB) | -25 [-25,-25] raw | -25 [-25,-25] raw |
| defocus_blur | same | collision | Ours: picture only - OOD-AE | +0 [+0,+0] raw | +0 [+0,+0] raw |
| defocus_blur | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -100 [-100,-100] raw | -100 [-100,-100] raw |
| defocus_blur | same | collision | Ours: picture + signals - OOD-KL (VIB) | -20 [-20,-20] raw | -10 [-10,-10] raw |
| defocus_blur | same | collision | Ours: picture + signals - OOD-AE | +5 [+5,+5] raw | +15 [+15,+15] raw |
| defocus_blur | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | -95 [-95,-95] raw | -85 [-85,-85] raw |
| defocus_blur | same | close_call | Ours: picture only - OOD-KL (VIB) | -22 [-80,+40] raw | -28 [-100,+40] raw |
| defocus_blur | same | close_call | Ours: picture only - OOD-AE | -16 [-100,+40] raw | -16 [-100,+40] raw |
| defocus_blur | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -96 [-100,-60] raw | -96 [-100,-60] raw |
| defocus_blur | same | close_call | Ours: picture + signals - OOD-KL (VIB) | -20 [-80,+20] raw | -22 [-100,+20] raw |
| defocus_blur | same | close_call | Ours: picture + signals - OOD-AE | -14 [-100,+6] raw | -10 [-100,+11] raw |
| defocus_blur | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -94 [-100,-80] raw | -90 [-100,-80] raw |
| pooled over the four | same | collision | Ours: picture only - OOD-KL (VIB) | +3 [-18,+24] raw | +5 [-13,+26] raw |
| pooled over the four | same | collision | Ours: picture only - OOD-AE | -4 [-21,+12] raw | -4 [-22,+11] raw |
| pooled over the four | same | collision | Ours: picture only - Corruption-only (oracle, constant per run) | -31 [-59,+5] raw | -28 [-57,+8] raw |
| pooled over the four | same | collision | Ours: picture + signals - OOD-KL (VIB) | +7 [-12,+31] raw | +15 [-6,+41] raw |
| pooled over the four | same | collision | Ours: picture + signals - OOD-AE | +1 [-23,+25] raw | +5 [-17,+30] raw |
| pooled over the four | same | collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | -26 [-56,+14] raw | -19 [-48,+23] raw |
| pooled over the four | same | close_call | Ours: picture only - OOD-KL (VIB) | -0 [-17,+12] raw | -0 [-17,+14] raw |
| pooled over the four | same | close_call | Ours: picture only - OOD-AE | -10 [-29,+5] raw | -10 [-31,+7] raw |
| pooled over the four | same | close_call | Ours: picture only - Corruption-only (oracle, constant per run) | -20 [-42,-0] raw | -17 [-39,+3] raw |
| pooled over the four | same | close_call | Ours: picture + signals - OOD-KL (VIB) | +4 [-13,+20] raw | +5 [-14,+23] raw |
| pooled over the four | same | close_call | Ours: picture + signals - OOD-AE | -6 [-26,+11] raw | -5 [-27,+15] raw |
| pooled over the four | same | close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | -16 [-39,+8] raw | -12 [-36,+13] raw |
