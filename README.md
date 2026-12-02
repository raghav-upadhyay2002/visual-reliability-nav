# visual-reliability-nav

Can a camera-only robot tell when its picture is too bad to drive safely, and act before it hits something?
An E-puck in [Webots](https://cyberbotics.com) searches mazes for a red ball while we damage its camera.
Target venue: IEEE RA-L.

**So far** ([details](docs/RESULTS.md)):

- Clean camera: 100/100 success, 0 collisions, 0 timeouts.
- Damaged camera (3,600 runs, including clean): failures are mostly timeouts; 31 collisions.
- Predicting danger: ahead of out-of-distribution detectors on new runs, but with only 14 collisions.
- Stopping on a warning: **no clear safety gain, and some loss of success.** What to do instead is the open question.

## Run it

Windows, Webots **R2025a**, Python **3.10**.

1. `pip install -r requirements.txt`
2. In Webots, set *Tools > Preferences > Python command* to that Python.
3. Open `worlds/train_maze_01.wbt` and press play (the first load needs internet).

Headless, from the project folder (results in `eval/results/`):

```powershell
python eval/nav_eval.py --mazes train_maze_04 --starts canonical --walls network --corruptions motion_blur --severities 5
```

## Layout

| Path | Content |
| --- | --- |
| `controllers/maze_robot/` | The robot; start at `navigator.py` ([how it works](docs/ROBOT.md)) |
| `network/` | Wall-finding network |
| `worlds/`, `protos/` | 15 `train_maze_*`, 5 held-out `test_maze_*`, and their models |
| `eval/` | Batch runs and the failure predictor ([how to run](eval/README.md)) |
| `docs/` | Robot guide and results |
| `archive/` | Old reports |

Recorded runs (`eval/results/`, about 8.5 GB) are not in git: ask for a copy to rerun analyses. Driving and new
runs work without them.

## Rules

- Never train, tune or pick thresholds on `test_maze_*`.
- Simulator truth is for scoring and labels only.
- The [predictor setup is frozen](eval/predictor/FROZEN_SETUP.md): report problems, don't silently change it.
- Report success, collision and timeout separately, with counts, progress and distance.
