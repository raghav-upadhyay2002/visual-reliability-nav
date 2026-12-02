# visual-reliability-nav

**Question:** can a robot that navigates only by camera tell when its picture is no longer good enough to drive
safely, and act before it hits something? (Target venue: IEEE RA-L.)

A small E-puck robot in the [Webots](https://cyberbotics.com) simulator has to find a red ball in an unknown maze.
We damage its camera picture (blur, noise, darkness, covered lens, ...) and study when it fails, whether the failure
can be predicted, and whether acting on the prediction helps.

## Where the project stands

| Step | State |
| --- | --- |
| Robot drives with a clean camera | 100/100 success, 0 collisions, 0 timeouts |
| 7 camera corruptions x 5 severities (3,600 runs) | Done: mostly timeouts, 31 collisions |
| Predict danger from the robot's camera and signals | On new runs, ahead of out-of-distribution detectors (only 14 collisions) |
| Closed loop: robot stops for 1 s when the predictor warns | Pilot done: **no clear safety gain, some loss of success** |

Numbers and caveats: [docs/RESULTS.md](docs/RESULTS.md).

## Setup

Tested on Windows 11 with Webots **R2025a** and Python **3.10**. The batch runner is Windows-only. Driving works on a
CPU, slowly; training the predictors needs a CUDA GPU.

1. Install [Webots R2025a](https://cyberbotics.com).
2. `pip install -r requirements.txt` (GPU build of torch: see the comment in that file).
3. In Webots, *Tools > Preferences > Python command*: choose the same Python you installed into.
4. The first time a world loads, Webots downloads a few textures and protos, so be online.

## Try it

Open `worlds/train_maze_01.wbt` in Webots and press play. The robot turns once to look around, explores, and drives
to the ball. One window shows its camera (walls tinted red), one its map.

Headless, from the project folder (a few minutes), clean and with a damaged camera:

```powershell
python eval/nav_eval.py --mazes train_maze_04 --starts canonical swapped --walls network
python eval/nav_eval.py --mazes train_maze_04 --starts canonical --walls network --corruptions motion_blur --severities 5
```

Each batch writes its tables to `eval/results/nav_<date_time>/summary.md`.

## What is where

```text
worlds/                 20 mazes: train_maze_* (15) and test_maze_* (5, held out)
protos/                 Robot, wall, floor and ball models used by the worlds
controllers/maze_robot/ The robot. Start reading at navigator.py (the control loop)
network/                The wall-finding network: wallnet.py, train.py, evaluate.py, trained weights
eval/                   nav_eval.py (batch runs and scoring) and the failure predictor (eval/predictor/)
docs/ROBOT.md           How the robot works, settings, retraining the wall network
docs/RESULTS.md         All results
eval/README.md          How to run the experiments
archive/                Reports of finished analyses and of the first controller (history, not maintained)
```

## Data that is not in git

| What | Size | Needed for | How to get it |
| --- | --- | --- | --- |
| `eval/results/` (recorded runs with pictures) | about 8.5 GB | Any predictor analysis | Ask for a copy |
| `eval/predictor/cache/` (prepared pictures and scores) | about 9 GB | Skips building and training | Ask for a copy, or rebuild |
| `eval/predictor/weights/` (seeds 1-4 and held-out models) | about 150 MB | The 5-seed fresh test | Ask for a copy, or retrain |
| `data/`, `test_data/` (wall-network pictures) | | Retraining the wall network | Collect again ([docs/ROBOT.md](docs/ROBOT.md)) |

In git: the wall network and the seed-0 predictor weights. Without extra data you can drive the robot, run new
batches and read every result.

## Open questions

1. **What should the robot do on a warning?** Stopping for 1 s did not help. Backing off, turning or slowing down
   are untested.
2. **defocus_blur** is in neither the fresh test nor the closed loop (collecting enough events was estimated at 31
   hours of computer time).
3. **More collisions are needed** for firm claims: the fresh test has 14.

## Rules we follow

- **Test mazes stay held out.** Never train the wall network, tune the navigator or pick thresholds on `test_maze_*`.
- **Simulator truth is for scoring and labels only**, never an input to the robot or to a predictor.
- **The predictor setup is frozen** ([FROZEN_SETUP.md](eval/predictor/FROZEN_SETUP.md)). If something turns out wrong,
  report it; don't silently change it.
- **Report success, collision and timeout separately, with counts.** "No collision" is not success: a robot that never
  moves never collides. Show progress and distance next to it.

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
