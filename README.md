# visual-reliability-nav

**Question:** can a robot that navigates only by camera tell when its picture is no longer good enough
to drive safely, and act before it hits something? (Target venue: IEEE RA-L.)

A small E-puck robot in the [Webots](https://cyberbotics.com) simulator has to find a red ball in an
unknown maze. We damage its camera picture (blur, noise, darkness, covered lens, ...) and study when it
fails and whether the failure can be predicted.

## Where the project stands

| Step | State | Details |
| --- | --- | --- |
| Robot drives with a clean camera | Done: 100/100 success, 0 collisions, 0 timeouts (20 mazes x 5 starts) | [docs/RESULTS.md](docs/RESULTS.md) |
| Robot under 7 camera corruptions x 5 severities | Done: 3,600 runs, 31 collisions | [docs/RESULTS.md](docs/RESULTS.md) |
| Predict danger from the robot's own camera and signals, compared with out-of-distribution (OOD) detectors | Offline rounds 1-5 done; setup frozen before the last test | [eval/README.md](eval/README.md) |
| Closed loop: robot stops when the predictor warns | Pilot runs finished except 2 of 875; **analysis not done yet** | [Next steps](#next-steps) |

## Setup

Tested on Windows 11 with Webots **R2025a** and Python **3.10**. The batch runner (`eval/webots_launch.py`)
is Windows-only. A CUDA GPU is needed in practice for training the predictors; driving works on CPU, slower.

1. Install [Webots R2025a](https://cyberbotics.com).
2. `pip install -r requirements.txt` (for a GPU build of torch, see the comment in that file).
3. In Webots, *Tools > Preferences > Python command*, choose the same Python you installed into.
   Otherwise the controller stops with an import error.
4. The first time a world loads, Webots downloads a few textures and protos, so be online.

## Try it

Watch the robot: open `training_worlds/train_maze_01.wbt` in Webots and press play. It turns once to look
around, explores, and drives to the ball. One window shows the camera (walls tinted red), one its map.

Run it headless from the project folder (a few minutes):

```powershell
python eval/nav_eval.py --mazes train_maze_04 --starts canonical swapped --walls network
```

The same with a damaged camera:

```powershell
python eval/nav_eval.py --mazes train_maze_04 --starts canonical --walls network --corruptions motion_blur --severities 5
```

Each batch writes its tables to `eval/results/nav_<date_time>/summary.md`.

## What is where

```text
controllers/new_main/    The robot. Start reading at navigator.py (the control loop).
network/                 The wall-finding network: training code and the trained model.
training_worlds/         15 mazes: 12 to train the wall network, 3 to validate it.
testing_worlds/          5 held-out test mazes. Never train or tune on these.
protos/                  Robot, wall, floor and ball models used by the mazes.
eval/                    Batch runner and all experiments. Read eval/README.md.
docs/ROBOT.md            How the robot works, all settings, how to retrain the network.
docs/RESULTS.md          Driving results.
docs/old_controller/     Notes on the first controller, which this repo no longer contains.
```

## Data that is not in git

| What | Size | Needed for | How to get it |
| --- | --- | --- | --- |
| `eval/results/` (recorded runs with pictures) | about 8 GB | Re-running any analysis in `eval/` | Ask for a copy |
| `eval/*/cache/` (prepared datasets and scores) | about 15 GB | Saves hours of rebuilding | Optional: copy, or rebuild |
| `data/`, `test_data/` (wall-network pictures) | not measured | Retraining the wall network | Collect again ([docs/ROBOT.md](docs/ROBOT.md)) |
| Predictor weights: `round5/models/` seeds 1-4 and `round4/models/` | about 60 + 90 MB | The 5-seed fresh test and its held-out version | Ask for a copy, or retrain (`round5/train_main.py`, `round4/frozen_loco.py`) |

In git: the wall network (`network/wall_net_full.pt`) and the seed-0 predictor weights that the closed-loop
monitor loads. Without any extra data you can drive the robot, run new batches and read every report.

## Next steps

1. **Finish the closed-loop pilot.** 873 of 875 runs are recorded in `eval/results/nav_closed_loop_2026-11-29/`.
   Two ended at the wall-clock limit (`ood__occlusion`: test_maze_03 start3; `ours__noise`: test_maze_02 start2),
   and `closed_loop_analysis.py` stops on their empty step logs. To retry them, remove their row from that
   folder's `crashed.csv` and rerun that condition with the settings in `round5/closed_loop_run.py`; or teach the
   analysis to skip crashed runs.
2. **Write up round 5.** Its tables exist (`eval/predictor_vs_ood/round5/tables_fresh*.md`), but it has no
   written report yet.
3. **Decide on defocus_blur.** It is in neither the fresh test nor the closed loop: collecting enough events was
   estimated at 31 wall-clock hours (`eval/corner_starts/TOPUP_PLAN.md`).

## Rules we follow

- **Test mazes stay held out.** Never train the wall network, tune the navigator or pick thresholds on `testing_worlds/`.
- **Ground truth is for scoring and labels only.** Nothing from the simulator's truth is an input to the robot or
  to a predictor.
- **The predictor setup is frozen** ([FROZEN_SETUP.md](eval/predictor_vs_ood/FROZEN_SETUP.md)). If something turns out
  wrong, report it; don't silently change it.
- **Report success, collision and timeout separately, with counts.** "No collision" is not success: a robot that
  never moves never collides. Show progress and distance next to it.

## Citation for Webots

```bibtex
@MISC{Webots,
  AUTHOR = {Webots},
  TITLE  = {http://www.cyberbotics.com},
  NOTE   = {Commercial Mobile Robot Simulation Software},
  EDITOR = {Cyberbotics Ltd.},
  URL    = {http://www.cyberbotics.com}
}
```
