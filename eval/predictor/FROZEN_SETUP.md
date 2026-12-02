# Frozen setup (2026-11-28)

> Added 2026-12-02: the code has since been reorganised without changing any method or value. The file and folder names
> below are the old ones; see "A note on the frozen setup" in [eval/README.md](../README.md). The text below is unchanged.

Frozen **before any new data is used**. Code state: commit `f7e4c4f` on branch `corner-starts` (`eval/predictor_vs_ood/`, `eval/close_call_analysis/`). From now on nothing below is tuned; if something turns out to be wrong it is reported, not silently changed.

## Data
- **Old data** = the main sweep (its old reduced_fov rows dropped) + the reduced-FOV crop sweep: 3,600 runs, 700,535 pictures (every 0.512 s), 31 collisions, 127 close calls. Training, validation, thresholds and the Corruption-only rates use ONLY this.
- **New data** = the top-up sweep (`eval/results/nav_topup_*`, see `eval/corner_starts/TOPUP_PLAN.md`). Used only for the fresh test. Its pictures are saved every 0.25 s; only steps divisible by 8 are used, so the picture spacing (0.512 s) is the same as in the old data.
- The 108-run corner-start pilot is used for neither training nor the fresh test.
- Pictures: the robot's `_seen.jpg` at 64 x 48; reduced_fov strips are stretched (no black borders). Robot signals: wheel commands, `wall_ahead_m`, `wall_share` over the last 0.9 s. Simulator truth only for labels and evaluation.
- Close call = robot centre < 6 cm from a wall; collision = < 4 cm; always report collisions next to close calls.

## Models
- **Ours** (two versions: picture only; picture + robot signals): `models.PictureNet`, `train_lib.train_predictor` as in the commit. Label = **close call within H = 3 s** (a collision within 3 s also counts as positive). 5 seeds (0-4).
- **OOD-KL** (VIB) and **OOD-AE**: as in round 2 (`train_lib.train_ood`, 12 epochs, about 50,000 clean pictures of the training mazes: the `_clean.jpg` frames + clean runs), 5 seeds.
- Baselines: Random; Blocked rule (score from `wall_ahead_m`); Corruption-only (oracle: every picture of a run gets the collision rate of the run's corruption and severity among the training runs).
- Maze folds: 5 groups (`pvo_common.make_folds`); model for test group k trains on 3 groups, validates on group k+1. Unseen corruptions: leave-one-corruption-out for reduced_fov, occlusion, motion_blur, defocus_blur (both predictors; the corruption is removed from training and validation; OOD never sees any corruption).

## Warnings and metrics (as in round 2, `alarms.py`)
- Score = 4-picture moving average. Alarm ON while score >= threshold (one-picture dips ignored); one warning when it starts and then every 2 s while it stays on. **False alarm** = a warning not followed by a collision within 2 s. False alarms per minute over ALL pictures of the runs looked at.
- Threshold chosen on the VALIDATION fold (old data) for 0.25 / 0.5 / 1 / 2 / 4 false alarms per minute; the numbers at 1 and 2 per minute are interpolated (straight line against log false-alarm rate) from the curve of the reached rates.
- A collision (or close call) is **warned >= 1 s early** if the alarm was ON in the 2 s before it and had been ON for >= 1 s (lookback at most 10 s).
- **Main metrics:** % of collisions warned >= 1 s early at 1 and at 2 false alarms/min; within-run timing AUC (last 2 s before the event vs earlier pictures of the run). Close calls reported with the same definitions.
- Unseen corruptions: **A** (threshold from validation runs without the held-out corruption) is the primary setting; **B** (threshold from validation runs of the held-out corruption; training still blind) is reported next to it.
- Error bars: 95% bootstrap over mazes, 2,000 draws, the same draw for both methods in paired differences; seeds: mean and min-max.

## Fresh test
- Models trained only on the OLD data. A new run on a maze of group k is scored by the models of test fold k (so the maze is also unseen by the model), with the thresholds chosen on the OLD validation fold of that model. For the unseen-corruption test: the leave-one-corruption-out models of fold k scoring the new runs of the held-out corruption.
- Report the main table (all corruptions) and the held-out corruptions pooled, collisions and close calls.

## Top-up sweep rule
At least 40 close-call events per danger corruption (reduced_fov, occlusion, motion_blur, defocus_blur) over ALL 20 mazes, old + new, severities 4-5. Start type per corruption (old-style or corner) = whichever gave more close calls per simulated hour in the existing data. Time limit 120 s for defocus_blur, 60 s otherwise. Runs spread equally over the 20 mazes. Launch only if the wall-clock estimate is <= 12 h.
