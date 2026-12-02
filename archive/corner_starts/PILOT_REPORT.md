# Corner starts: pilot report

Branch `corner-starts`, one commit per step. The navigator, planner, grid map, wall scan, camera corruption and network are untouched (their files do not appear in the diff). Simulator truth was used only to place starts, label close calls and evaluate. Close call = robot centre < 6 cm from a wall; collision < 4 cm.

## Short answer
- **Go/no-go (0.1 close calls per run): reduced_fov passes, motion_blur does not.** reduced_fov 10 in 49 runs = 0.20 per run (80% interval 0.13 to 0.31). motion_blur 1 in 49 = 0.02 (0.002 to 0.08). The plan said to stop and rethink below 0.05: that applies to motion_blur.
- **Corner starts did not raise the per-run rate.** On the same 7 mazes at severity 5 the old starts gave 0.23 (reduced_fov) and 0.06 (motion_blur) per run. They make runs shorter (reduced_fov 32 s against 52 s), so reduced_fov gives 22.7 close calls per simulated hour against 15.9 with the old starts. For motion_blur it is 1.5 against 1.3.
- The main sweep, sized as you asked, is large because of defocus_blur: **4,913 runs, about 117 simulated hours (about 49 wall-clock hours)**. Without defocus_blur: 2,510 runs, 37 simulated hours (about 15 wall-clock hours).

## 1. Inside corners and the hotspots (`maze_corners.py`)
An inside corner is the wall tip on the inside of a bend (the diagonal cell is walled off from both open neighbours; read from `valid_cells` and the wall boxes in each .wbt). 66 inside corners in 20 mazes (test mazes 2, 5, 2, 2, 2). **20 of the 29 hotspots lie within 25 cm of an inside corner** (0 of 29 near an outside corner; median distance 8 cm); 81 of the 127 events do. Chance: 20% of the open floor is within 25 cm of an inside corner. So the hotspots really are at corners.

## 2. Corner starts (`make_corner_starts.py`, `spawn.py`, 20 world files, `nav_eval.py`)
- A start is 0.30, 0.55 or 0.80 m before the corner in the corridor (shortened if the straight corridor is shorter; none if under 0.30 m), for both approach directions, with heading straight or 0.3 rad towards or away from the bend, and a 3 cm sideways shift. The ball is 1 to 2 cells beyond the corner. Each start is one customData entry `cornerNN=x,y,heading,ball_x,ball_y`; only that line changes in each .wbt. SPL is left empty for these runs.
- **884 starts: test mazes 201 (36, 90, 27, 18, 30), train+val mazes 683.** Some train mazes have only 18 (short corridors). Picture: `corner_starts_example.png`.
- Use: `python eval/nav_eval.py --starts corner --corner-count 7 ...` (the word `corner` means each maze's own starts). A smoke test (two clean runs) started and ended where expected.

## 3. Pictures every 0.25 s (`run_logger.py`: `SAVE_EVERY_S = 0.25`, in practice every 4th step = 0.256 s)
Three old runs (train_maze_01 start3 motion_blur 5 and reduced_fov 5, test_maze_01 canonical occlusion 5; 60 s limit) were run with 0.5 s and with 0.25 s. **All 938 / 938 / 333 steps are identical** in true_x, true_y, heading, state, both wheel commands and odometry. Only the pictures doubled (118 to 235, 42 to 84).

## 4. The pilot (`run_pilot.sh`; folder `eval/results/nav_corner_pilot_2026-11-27`)
108 runs, 60 s limit, 5 Webots at a time, no crashes: 5 test mazes and 2 train mazes (train_maze_11 and 20, drawn with `random.Random(0)`), 7 starts spread evenly over each maze's list, motion_blur 5 and reduced_fov 5 (98 runs); noise 5: 2 starts in each test maze (10 runs). Outcomes: 57 success, 47 timeout, 4 collided.

| corruption | mazes | runs | close calls (collisions) | per run | 80% interval | old, same mazes, sev 5 | old, all mazes, sev 4-5 |
|---|---|---|---|---|---|---|---|
| reduced_fov | all | 49 | 10 (4) | **0.20** | 0.13-0.31 | 0.23 | 0.22 |
| reduced_fov | test / train | 35 / 14 | 6 (2) / 4 (2) | 0.17 / 0.29 | | (old test, sev 5: 0.28) | |
| motion_blur | all | 49 | 1 (0) | **0.02** | 0.002-0.08 | 0.06 | 0.095 |
| motion_blur | test / train | 35 / 14 | 1 / 0 | 0.03 / 0.00 | | (old test, sev 5: 0.04) | |
| noise | test | 10 | 0 | 0.00 | 0-0.23 | | |

- motion_blur: 31 of 49 runs timed out at 60 s. The old rate on these 7 mazes is also low (2 in 35), so one event against about 3 expected does not show that corner starts are worse, only that they are not better.
- noise 5: 0 close calls, 9 of 10 timed out (these are slow: 100 to 235 s wall-clock per run). Usable as no-danger material.
- 7 of the 11 close calls are within 25 cm of an inside corner (median 10 cm); the minimum comes at a median of 15.6 s into the run, never later than 42 s.
- Early warning, 11 events: the bottom-edge error warned before 1, "blocked" before 7. Same picture as the old sweep, too few to say more.
- Start variants (too few events to choose): 5 of 11 events came from the 20 runs starting 0.8 m before the corner.
- Cost: 1.28 simulated hours in 0.53 wall-clock hours (2.4 simulated hours per hour, including the slow noise runs); 85 MB per simulated hour with 0.25 s pictures.

## 5. Main sweep size (`sweep_size.py`)
Rule: runs needed = (target - close calls we already have) x 1.25 / rate. Targets: 30 per danger corruption on the test mazes (as decided), and **60 on train+val mazes (my assumption for "enough training events"; the run counts scale with it)**. Rate = old and pilot runs pooled, severity 4 and 5 (only the old rate for occlusion and defocus_blur, which were not piloted; defocus_blur has 0 events in 50 old test runs, so its all-mazes rate 0.035 is used). Severities 4 and 5 give 402 runs per corruption on test mazes and 1,366 on train+val.

| corruption | test: have / need | test rate | test runs | train+val: need | rate | runs | simulated hours |
|---|---|---|---|---|---|---|---|
| reduced_fov | 24 / 6 | 0.27 | 28 | 23 | 0.19 | 153 | 1.7 |
| occlusion | 9 / 21 | 0.14 | 188 | 48 | 0.06 | 1,000 | 19.8 |
| motion_blur | 4 / 26 | 0.06 | 553 (only 402 exist) | 43 | 0.09 | 588 | 15.6 |
| defocus_blur | 1 / 29 | 0.035 | 1,036 (only 402 exist) | 51 | 0.047 | 1,367 | 80.1 |
| **total** | | | **1,805** | | | **3,108** | **117.2** |

4,913 runs, 117 simulated hours = 49 wall-clock hours at the pilot speed (31 to 62 at the speeds of the old sweeps), about 10 GB. Time per run: 32 s and 49 s measured (reduced_fov, motion_blur); 60 s (occlusion) and 120 s (defocus_blur) are limits, not measurements (71% of the old defocus_blur close calls came after 60 s).
- motion_blur and defocus_blur need more distinct test starts than exist (x1.4 and x2.6). More start variants add runs but not independent corners, so I would not trust them for 30 independent events.
- The size is driven by defocus_blur (80 of 117 hours) and by rates that the pilot did not improve. These are estimates from 98 pilot runs plus the old sweeps, not a measurement of the new design.
- Decision for you: motion_blur (below the threshold) and defocus_blur (not piloted, 0 old test events) before the big sweep. A cheap next test would be motion_blur and defocus_blur on the hotspot-rich mazes with a 120 s limit.

## Re-run
```
python eval/corner_starts/maze_corners.py                 # step 1
python eval/corner_starts/make_corner_starts.py           # step 2 (idempotent; --dry-run to only print)
python eval/corner_starts/plot_corner_starts.py
bash eval/corner_starts/cadence_check.sh <folder>         # step 3, once with 0.5 and once with 0.25; then
python eval/corner_starts/compare_steps.py eval/results/<old folder> eval/results/<new folder>
bash eval/corner_starts/run_pilot.sh                      # step 4 (about 35 minutes)
export CC_SWEEP_DIRS=$PWD/eval/results/nav_corner_pilot_2026-11-27 CC_OUT_DIR=$PWD/eval/corner_starts/pilot_analysis
python eval/close_call_analysis/close_calls.py; python eval/close_call_analysis/bottom_edge_error.py; python eval/close_call_analysis/before_close_calls.py
python eval/corner_starts/pilot_analysis.py; python eval/corner_starts/sweep_size.py
```
