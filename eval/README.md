# Experiments

Results are in [docs/RESULTS.md](../docs/RESULTS.md). This page is about running them.

| File | What it does |
| --- | --- |
| `nav_eval.py` | Runs batches of Webots runs and scores them (options: [docs/ROBOT.md](../docs/ROBOT.md)) |
| `routes.py` | Shortest route in a maze, for SPL and progress |
| `corner_starts.py` | Writes the "corner start" positions into the worlds (already done) |
| `predictor/` | The failure predictor |

## The recorded runs

Everything below reads these folders in `eval/results/` (not in git, fixed names):

| Folder | Runs | Made with `python eval/nav_eval.py --walls network` plus |
| --- | --- | --- |
| `nav_corruption_sweep_frozen_2026-10-29_1114` | 3,600 | `--corruptions clean all --severities 1 2 3 4 5` |
| `nav_reduced_fov_crop_2026-11-01_1258` | 500 | `--corruptions reduced_fov --severities 1 2 3 4 5` (replaces the reduced_fov runs above) |
| `nav_topup_2026-11-29` | 1,040 | `--max-time 60 --severities 4 5`: reduced_fov `--starts corner --corner-count 3`; motion_blur `--starts 1001 ... 1010`; occlusion `--starts 1001 ... 1013` |
| `nav_closed_loop_2026-11-29` | 875 | `python eval/predictor/closed_loop.py stage1`, then `stage2` |

Copy these folders rather than re-running them. The logger now saves pictures every 0.256 s (0.512 s in the first two);
the data builder only uses every 0.512 s, so both work, but folder names are fixed in `predictor/common.py`.

## The failure predictor (`predictor/`)

**Task:** from the robot's own picture (and optionally its wheel commands and wall distance), warn before a close call.

Run in this order. Each step skips or overwrites only its own output.

```powershell
python eval/predictor/build_data.py old            # old sweeps -> cache/old     (25 min)
python eval/predictor/build_data.py fresh          # top-up sweep -> cache/fresh
python eval/predictor/train.py main                # GPU, about 1 hour
python eval/predictor/train.py heldout             # GPU, about 45 min
python eval/predictor/evaluate.py thresholds
python eval/predictor/evaluate.py score            # GPU
python eval/predictor/evaluate.py alarms
python eval/predictor/tables.py                    # results/tables_fresh*.md
python eval/predictor/closed_loop.py analyze       # results/closed_loop_tables.md
python eval/predictor/test_alarms.py               # checks, no data needed
```

| File | Content |
| --- | --- |
| `FROZEN_SETUP.md` | What was fixed before any new data was used |
| `common.py` | Folders, constants, runs, close-call events, folds |
| `models.py` | The networks: ours, OOD autoencoder, OOD information bottleneck (OOD-KL) |
| `alarms.py` | Warnings, false alarms, lead times (the exact definitions) |
| `build_data.py`, `train.py`, `evaluate.py`, `tables.py`, `closed_loop.py` | The steps above |
| `results/` | Tables and the alarm thresholds the robot's monitor uses |
| `weights/` | Model weights; seed 0 of the main setting is in git |

### Words

- **Collision / close call:** robot centre closer than 4 cm / 6 cm to a wall.
- **Fold k:** test on maze group k, validate on k+1, train on the other three. A maze is never scored by a model that saw it.
- **Ours:** predicts "close call within 3 s" from the picture (`picture only`) or picture plus signals.
- **OOD-KL, OOD-AE:** learn only clean pictures and flag unusual ones.
- **Corruption-only:** an oracle that knows only which corruption is on. A bar to beat, not a usable method.
- **Warned >= 1 s early:** the alarm was on for at least 1 s, in the 2 s before the event.
- **Timing AUC:** does the score rise just before the event? 0.5 = no sense of timing.

### Reproducibility

Building the data, scoring, thresholds and tables repeat exactly. **GPU training does not:** the same seed run twice
gives different weights (in one fold, validation AUC 0.76 and 0.81). Setting `torch.backends.cudnn.deterministic = True`
and `benchmark = False` made two runs identical; the recorded models were trained without it, so keep their weights.

### A note on the frozen setup

The code was reorganised on 2026-12-02 without changing any method or value. `FROZEN_SETUP.md` still names the old
files; the frozen code itself is at commit `f7e4c4f`.

| Old name | Now |
| --- | --- |
| `train_lib.train_predictor` | `train.train_predictor` |
| `train_lib.train_ood` | `train.train_ood` |
| `pvo_common.make_folds` | `common.make_folds` |
| `alarms.py`, `models.py` | unchanged |
