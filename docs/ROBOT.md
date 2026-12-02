# The robot

All code is in `controllers/maze_robot/`. Every maze world starts it.

## How it drives

One step is 64 ms:

```text
camera picture -> [corruption] -> wall network -> wall mask -> fake lidar scan -> map
                       |-> red-ball check
wheel encoders + gyro -> odometry (position relative to the start)
map + ball -> explore the nearest unexplored edge, or drive to the ball -> wheel speeds
```

The robot uses only its camera, wheel encoders and gyro. It is not told which corruption is on.

| File | What it does |
| --- | --- |
| `maze_robot.py` | Entry point: picks drive, collect, view or monitor mode. |
| `navigator.py` | The control loop. Its settings are at the top of the file. |
| `wall_scan.py` | Wall mask -> distances, like a lidar scan. |
| `odometry.py` | Where the robot is. |
| `grid_map.py`, `planner.py` | The map, and path planning on it. |
| `ball.py` | Finds the red ball in the picture. |
| `corruption.py` | Damages the picture on purpose. |
| `monitor.py` | Optional layer: a predictor watches and stops the robot for 1 s when it warns. |
| `run_judge.py` | **Scoring only:** decides success / collision / timeout from the simulator's truth. |
| `scene.py` | **Simulator truth:** world settings, true walls, start positions. |
| `run_logger.py` | Records every step of a run; this is the data the predictors learn from. |
| `collector.py`, `viewer.py` | Collect training pictures; watch the network live. |
| `splits.json` | Which mazes are train / val / test. |

## How a run ends

| Outcome | Meaning |
| --- | --- |
| `success` | Robot centre within 10 cm of the ball. |
| `collided` | Robot centre closer than 4 cm to a wall. |
| `timeout` | Time limit reached (simulated time). |
| `stopped` | The robot believed it was at the ball, but was not. |
| `crashed` | (batch runner) Webots ended without a result. |

A **close call** (used by the analyses) is closer than 6 cm.

## Settings

All optional environment variables. In PowerShell: `$env:NAV_MAX_TIME = "120"`. They stay set in that window until
you remove them (`Remove-Item Env:NAV_MAX_TIME`).

| Variable | Effect |
| --- | --- |
| `NAV_START` | `canonical`, `swapped`, `start1`..`start3`, `corner01`... (stored in the world), or a number (random, seeded). Unset: as saved in the world. |
| `NAV_MAX_TIME` | Time limit in simulated seconds (default 240). |
| `NAV_CORRUPTION`, `NAV_SEVERITY` | `low_illumination`, `motion_blur`, `defocus_blur`, `occlusion`, `noise`, `brightness_contrast`, `reduced_fov`; severity 1-5. |
| `NAV_WALLS=true` | Diagnostic only: perfect wall masks from the simulator instead of the network. |
| `NAV_LOG_DIR` | Record every step into this folder. |
| `NAV_RESULTS` | CSV file for the result line (default `controllers/maze_robot/runs/results.csv`). |
| `NAV_SHOW=0`, `NAV_BATCH=1` | No live windows; quit Webots when the run ends. |
| `NAV_MONITOR` | `ours`, `ours_pic`, `ood`, `random`, `slow` (see the top of `monitor.py`). The learned ones work on the 5 test mazes only. |
| `NAV_COLLECT`, `NAV_VIEW` | Collect pictures or watch the network instead of driving (below). |

## Batch runs: `eval/nav_eval.py`

```powershell
python eval/nav_eval.py                                  # clean camera, all mazes, network and true walls (200 runs)
python eval/nav_eval.py --walls network --corruptions clean all --severities 1 2 3 4 5 --jobs 4     # corruption sweep (3,600 runs)
python eval/nav_eval.py --starts corner --corner-count 3 --split train
python eval/nav_eval.py --resume eval/results/<batch>    # continue a stopped batch
python eval/nav_eval.py --summary-only eval/results/<batch>
```

A batch folder holds `runs.csv`, `runs_scored.csv` (adds shortest route, SPL and progress), `crashed.csv`,
`summary.md`, `logs/` and `steps/`. SPL is success x shortest route / max(shortest route, path driven). Each Webots
needs about 450 MB of RAM.

## The wall network

DeepLabV3 with a MobileNetV3 backbone, "wall or not wall" per pixel (`network/wallnet.py`). The robot loads
`network/wall_net_full.pt`. What it sees on the test mazes (camera | truth | network):
[example](images/wall_network_examples.png). To retrain it, run from the project folder in PowerShell:

**1. Collect pictures.** The robot is teleported around with random wall and floor colours; 470 picture / mask pairs
per maze, repeatable. Webots quits after each maze.

```powershell
$webots = "C:\Program Files\Webots\msys64\mingw64\bin\webots-bin.exe"
$env:NAV_COLLECT = "1"       # training and validation mazes -> data/
foreach ($m in "01","02","04","05","06","08","09","10","11","12","13","14","16","18","20") {
    Start-Process -Wait -FilePath $webots -ArgumentList "--mode=fast","--batch","--minimize","worlds\train_maze_$m.wbt"
}
$env:NAV_COLLECT = "test"    # test mazes -> test_data/, only for the final score
foreach ($m in "01","02","03","04","05") {
    Start-Process -Wait -FilePath $webots -ArgumentList "--mode=fast","--batch","--minimize","worlds\test_maze_$m.wbt"
}
Remove-Item Env:NAV_COLLECT
```

**2. Train:** `python network/train.py` (maze split in `controllers/maze_robot/splits.json`; it overwrites
`wall_net_full.pt` whenever the validation score improves).

**3. Score on the test mazes:** `python network/evaluate.py` (wall IoU per maze).

**4. Look at it:** in a fresh PowerShell window set `$env:NAV_VIEW = "1"`, open a world and drive with the arrow keys.

## One oddity

`protos/E-puck.proto` is a patched copy: the original body-LED shell sat in front of the camera and drew a thin "V"
into every picture, so the shell mesh is removed. Keep the worlds pointing at this copy.

## Citing Webots

```bibtex
@MISC{Webots,
  AUTHOR = {Webots},
  TITLE  = {http://www.cyberbotics.com},
  NOTE   = {Commercial Mobile Robot Simulation Software},
  EDITOR = {Cyberbotics Ltd.},
  URL    = {http://www.cyberbotics.com}
}
```
