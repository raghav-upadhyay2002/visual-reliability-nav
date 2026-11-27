# Next sweep: plan only (nothing here has been run)

All numbers come from `python sweep_numbers.py` (output in `sweep_numbers.log` / `sweep_numbers.csv`).
Target: at least 30 close-call events (robot centre < 6 cm from a wall) per held-out corruption on the **test mazes**.

## 1. How often do close calls happen now?

Close-call events per run, all 20 mazes, current 5 starts (severity 4 and 5 only, because lower severities give almost none):

| corruption | events per run now | runs needed for 30 events (current starts) |
|---|---|---|
| reduced_fov | 0.220 | 136 |
| motion_blur | 0.095 | 316 |
| occlusion | 0.080 | 375 |
| defocus_blur | 0.035 | 857 |
| noise | 0.020 | 1,500 |
| brightness_contrast | 0.005 | 6,000 |
| low_illumination | 0.000 | never (0 events in 200 runs) |

Close calls are not spread evenly. 29 "hotspots" (a place where 2 or more different runs came within 6 cm) hold
102 of the 127 events (80%); 7 hotspots show up under 3 or more different corruptions. The test mazes have 8 hotspots (27 events).

## 2. What start positions would give

Of the runs that drove within 25 cm of a hotspot (severity 4-5), this share had a close call there:

| corruption | events per hotspot pass | runs needed for 30 events |
|---|---|---|
| reduced_fov | 0.186 | 162 |
| occlusion | 0.143 | 210 |
| motion_blur | 0.117 | 257 |
| defocus_blur | 0.071 | 425 |
| noise | 0.017 | 1,815 |
| brightness_contrast | 0.004 | 7,650 |
| low_illumination | 0.000 | never |

Honest reading: these rates are **not much higher per run** than today's. The existing runs already pass the hotspots. Also, the hotspots
were picked because they had close calls, so these rates are optimistic. What corner starts do buy is **short runs**:
every run goes straight to a corner (about 30 s instead of the 99 s average), so a close call costs about a third of the simulated time.
They also let us add many different corners and approach angles instead of replaying the same 5 routes.

## 3. Proposed sweep (after a pilot)

**Pilot (about 80 runs).** 5 test mazes x 8 corner starts x {motion_blur 5, reduced_fov 5}. At 30 s per run that is 0.7 simulated hours,
roughly 0.2-0.4 wall-clock hours. Goal: confirm at least 0.1 close calls per run. If it is below 0.05, stop and rethink before the big sweep.

**Main sweep.** 220 corner starts on the test mazes (44 per maze), severities 4 and 5, for the 4 corruptions that can reach the target:

| corruption | runs | expected close calls (rate above) |
|---|---|---|
| reduced_fov | 440 | 82 |
| occlusion | 440 | 63 |
| motion_blur | 440 | 51 |
| defocus_blur | 440 | 31 |
| **total** | **1,760** | |

- If the real rate is half of the estimate (likely, because of the hotspot selection), only reduced_fov, occlusion and motion_blur still reach 30,
  and defocus_blur needs 2x the runs.
- **Simulation time:** 1,760 runs x 30 s = 14.7 simulated hours. The existing sweeps ran at 1.9 (main) and 3.8 (reduced_fov, 5 Webots at a time)
  simulated hours per wall-clock hour, so about **3.9 to 7.7 wall-clock hours**. If every run hit a 60 s limit it would be 29.3 simulated hours (7.7 to 15.4 wall-clock hours).
- **Disk:** one picture set (seen + clean + walls + true) is about 5.9 kB. At one set per 0.25 s (about 3.9 sets per simulated second) the sweep needs about 1.2 GB (2.4 GB worst case).

**Not reachable by starts alone:** noise (about 1,800 runs for 30, and only 3 events at severity 5 in 100 runs today),
brightness_contrast (about 7,650 runs) and low_illumination (no close calls at all: at severity 3 and above the network labels almost the whole picture
as wall and the robot times out instead: 76 of 100 runs at severity 3, 100 of 100 at severities 4 and 5). Decision for you: drop these three folds from the 30-per-fold target,
or relax it (for example count "close call OR stuck for more than 10 s").

## 4. Code changes the sweep would need (described only)

1. **New start type** in `controllers/maze_nav/spawn.py`. Today `start1..3` are grid-cell centres with a heading (`start1=1,3,3.14159`).
   Corner starts need a sub-cell offset: for example `corner1=col,row,heading,dx,dy`, with the ball staying at `canon_target` or a new `corner_target`.
   `controllers/new_main/run_judge.py` already accepts any key found in the world's customData as a start name.
2. **The start entries in the test worlds** (`testing_worlds/test_maze_0X.wbt`, customData): about 44 per maze, spread over each maze's inside corners
   (0.3 to 0.8 m before the corner, 2 approach directions, a few heading and sideways offsets). A small throw-away script can list the inside corners from
   `valid_cells` and print the customData text to paste in by hand.
3. **`eval/nav_eval.py`:** add the new start names to `STARTS` (line 53); make the route length / SPL scoring (it uses `route_geometry.py`, `maze_graph.py`) accept an off-centre start, or leave SPL empty for these runs.
4. **`controllers/new_main/run_logger.py`:** `SAVE_EVERY_S = 0.5` becomes `0.25` (line 26). One step is 64 ms, so pictures will come every 4 steps = 0.256 s.
5. **No code change:** `NAV_MAX_TIME=60` (environment variable) to cap runs at 60 s; `--split test --severities 4 5 --corruptions ...` on the command line.
6. The analysis scripts here run unchanged on the new folders (they only need `steps.csv.gz` and `images/`).

Not checked: whether the hotspots really are inside corners. That needs the wall layout, which these scripts do not read.
