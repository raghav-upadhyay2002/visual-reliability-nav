## fresh test, main setting: all new runs (reduced_fov, occlusion, motion_blur at severities 4-5)

| method | collisions warned >= 1 s at 1 /min | at 2 /min | close calls warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 3% (0.4/14) | 6% (0.8/14) | 2% (1.4/64) | 5% (3.2/64) | 1.06 / 2.04 | 0.49 (0.39-0.60) [0.45-0.55] | 0.47 (0.43-0.51) [0.45-0.49] |
| Blocked rule (wall_ahead_m) | 0% (0.0/14) | 0% (0.0/14) | 0% (0.0/64) | 0% (0.0/64) | 0.00 / 0.00 | 0.24 [0.10-0.49] | 0.26 [0.18-0.32] |
| Corruption-only (oracle, constant per run) | 14% (2.0/14) | 21% (3.0/14) | 6% (4.0/64) | 16% (10.0/64) | 0.47 / 3.12 | 0.50 [0.48-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 0% (0.0/14) | 0% (0.0/14) | 2% (1.2/64) | 9% (5.6/64) | 4.79 / 8.73 | 0.42 (0.39-0.44) [0.28-0.68] | 0.42 (0.40-0.44) [0.31-0.53] |
| OOD-AE | 1% (0.2/14) | 7% (1.0/14) | 3% (2.2/64) | 8% (5.2/64) | 4.56 / 7.71 | 0.56 (0.52-0.59) [0.36-0.80] | 0.48 (0.43-0.53) [0.34-0.60] |
| Ours: picture only | 34% (4.8/14) | 44% (6.2/14) | 37% (23.8/64) | 45% (29.0/64) | 2.59 / 3.74 | 0.65 (0.46-0.82) [0.38-0.75] | 0.65 (0.56-0.73) [0.56-0.71] |
| Ours: picture + signals | 50% (7.0/14) | 61% (8.6/14) | 46% (29.6/64) | 59% (38.0/64) | 2.44 / 3.74 | 0.81 (0.73-0.86) [0.63-0.90] | 0.77 (0.73-0.81) [0.70-0.82] |

## fresh test, main setting: reduced_fov

Note: the two timing AUC columns here are over ALL new runs, not only this corruption.

| method | collisions warned >= 1 s at 1 /min | at 2 /min | close calls warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 5% (0.2/4) | 10% (0.4/4) | 2% (0.4/25) | 2% (0.4/25) | 1.06 / 2.04 | 0.49 (0.39-0.60) [0.45-0.55] | 0.47 (0.43-0.51) [0.45-0.49] |
| Blocked rule (wall_ahead_m) | 0% (0.0/4) | 0% (0.0/4) | 0% (0.0/25) | 0% (0.0/25) | 0.00 / 0.00 | 0.24 [0.10-0.49] | 0.26 [0.18-0.32] |
| Corruption-only (oracle, constant per run) | 50% (2.0/4) | 75% (3.0/4) | 16% (4.0/25) | 36% (9.0/25) | 0.47 / 3.12 | 0.50 [0.48-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 0% (0.0/4) | 0% (0.0/4) | 0% (0.0/25) | 0% (0.0/25) | 4.79 / 8.73 | 0.42 (0.39-0.44) [0.28-0.68] | 0.42 (0.40-0.44) [0.31-0.53] |
| OOD-AE | 5% (0.2/4) | 25% (1.0/4) | 4% (1.0/25) | 9% (2.2/25) | 4.56 / 7.71 | 0.56 (0.52-0.59) [0.36-0.80] | 0.48 (0.43-0.53) [0.34-0.60] |
| Ours: picture only | 25% (1.0/4) | 45% (1.8/4) | 30% (7.6/25) | 38% (9.4/25) | 2.59 / 3.74 | 0.65 (0.46-0.82) [0.38-0.75] | 0.65 (0.56-0.73) [0.56-0.71] |
| Ours: picture + signals | 45% (1.8/4) | 50% (2.0/4) | 32% (8.0/25) | 46% (11.4/25) | 2.44 / 3.74 | 0.81 (0.73-0.86) [0.63-0.90] | 0.77 (0.73-0.81) [0.70-0.82] |

## fresh test, main setting: occlusion

Note: the two timing AUC columns here are over ALL new runs, not only this corruption.

| method | collisions warned >= 1 s at 1 /min | at 2 /min | close calls warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | n/a | n/a | 6% (0.4/7) | 6% (0.4/7) | 1.06 / 2.04 | 0.49 (0.39-0.60) [0.45-0.55] | 0.47 (0.43-0.51) [0.45-0.49] |
| Blocked rule (wall_ahead_m) | n/a | n/a | 0% (0.0/7) | 0% (0.0/7) | 0.00 / 0.00 | 0.24 [0.10-0.49] | 0.26 [0.18-0.32] |
| Corruption-only (oracle, constant per run) | n/a | n/a | 0% (0.0/7) | 0% (0.0/7) | 0.47 / 3.12 | 0.50 [0.48-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | n/a | n/a | 17% (1.2/7) | 80% (5.6/7) | 4.79 / 8.73 | 0.42 (0.39-0.44) [0.28-0.68] | 0.42 (0.40-0.44) [0.31-0.53] |
| OOD-AE | n/a | n/a | 17% (1.2/7) | 43% (3.0/7) | 4.56 / 7.71 | 0.56 (0.52-0.59) [0.36-0.80] | 0.48 (0.43-0.53) [0.34-0.60] |
| Ours: picture only | n/a | n/a | 31% (2.2/7) | 37% (2.6/7) | 2.59 / 3.74 | 0.65 (0.46-0.82) [0.38-0.75] | 0.65 (0.56-0.73) [0.56-0.71] |
| Ours: picture + signals | n/a | n/a | 66% (4.6/7) | 74% (5.2/7) | 2.44 / 3.74 | 0.81 (0.73-0.86) [0.63-0.90] | 0.77 (0.73-0.81) [0.70-0.82] |

## fresh test, main setting: motion_blur

Note: the two timing AUC columns here are over ALL new runs, not only this corruption.

| method | collisions warned >= 1 s at 1 /min | at 2 /min | close calls warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | timing AUC collisions | timing AUC close calls |
|---|---|---|---|---|---|---|---|
| Random | 2% (0.2/10) | 4% (0.4/10) | 2% (0.6/32) | 8% (2.4/32) | 1.06 / 2.04 | 0.49 (0.39-0.60) [0.45-0.55] | 0.47 (0.43-0.51) [0.45-0.49] |
| Blocked rule (wall_ahead_m) | 0% (0.0/10) | 0% (0.0/10) | 0% (0.0/32) | 0% (0.0/32) | 0.00 / 0.00 | 0.24 [0.10-0.49] | 0.26 [0.18-0.32] |
| Corruption-only (oracle, constant per run) | 0% (0.0/10) | 0% (0.0/10) | 0% (0.0/32) | 3% (1.0/32) | 0.47 / 3.12 | 0.50 [0.48-0.50] | 0.50 [0.50-0.50] |
| OOD-KL (VIB) | 0% (0.0/10) | 0% (0.0/10) | 0% (0.0/32) | 0% (0.0/32) | 4.79 / 8.73 | 0.42 (0.39-0.44) [0.28-0.68] | 0.42 (0.40-0.44) [0.31-0.53] |
| OOD-AE | 0% (0.0/10) | 0% (0.0/10) | 0% (0.0/32) | 0% (0.0/32) | 4.56 / 7.71 | 0.56 (0.52-0.59) [0.36-0.80] | 0.48 (0.43-0.53) [0.34-0.60] |
| Ours: picture only | 38% (3.8/10) | 44% (4.4/10) | 44% (14.0/32) | 53% (17.0/32) | 2.59 / 3.74 | 0.65 (0.46-0.82) [0.38-0.75] | 0.65 (0.56-0.73) [0.56-0.71] |
| Ours: picture + signals | 52% (5.2/10) | 66% (6.6/10) | 53% (17.0/32) | 67% (21.4/32) | 2.44 / 3.74 | 0.81 (0.73-0.86) [0.63-0.90] | 0.77 (0.73-0.81) [0.70-0.82] |

## fresh test, paired differences (percentage points warned >= 1 s early; [95% over mazes])

| events | ours minus | 1 /min | 2 /min |
|---|---|---|---|
| collision | Ours: picture only - OOD-KL (VIB) | +34 [+8,+53] raw | +21 [+4,+41] |
| collision | Ours: picture only - OOD-AE | +33 [+5,+51] raw | +37 [-8,+64] raw |
| collision | Ours: picture only - Corruption-only (oracle, constant per run) | +20 [-30,+51] raw | +1 [-44,+31] |
| collision | Ours: picture + signals - OOD-KL (VIB) | +50 [+15,+64] raw | +43 [+6,+60] |
| collision | Ours: picture + signals - OOD-AE | +49 [+13,+63] raw | +54 [+8,+72] raw |
| collision | Ours: picture + signals - Corruption-only (oracle, constant per run) | +36 [-24,+56] raw | +23 [-47,+46] |
| close_call | Ours: picture only - OOD-KL (VIB) | +35 [+14,+55] raw | +28 [+10,+46] |
| close_call | Ours: picture only - OOD-AE | +34 [+11,+53] raw | +37 [+10,+58] raw |
| close_call | Ours: picture only - Corruption-only (oracle, constant per run) | +31 [+5,+52] raw | +16 [-10,+38] |
| close_call | Ours: picture + signals - OOD-KL (VIB) | +44 [+24,+56] raw | +39 [+21,+49] |
| close_call | Ours: picture + signals - OOD-AE | +43 [+22,+55] raw | +51 [+26,+65] raw |
| close_call | Ours: picture + signals - Corruption-only (oracle, constant per run) | +40 [+16,+53] raw | +26 [-2,+41] |
