# visual-reliability-nav

Vision-only maze navigation in Webots, evaluated under simulated camera
corruption (low light, blur, occlusion, noise, contrast/brightness shift,
reduced field of view). The goal is to measure not just *whether* the
baseline navigation controller succeeds, but *when its visual input becomes
unreliable*.

## Prerequisites

- **Webots** (R2025a or newer) -- install from
  <https://www.cyberbotics.com/>. This provides the `controller` Python
  module that `controllers/maze_nav/maze_nav.py` imports; it is not a pip
  package, so `pip install` alone will not get you a working simulation.
- **Python 3.11+**

## Setup

```bash
pip install -r requirements.txt
```

Then open this folder as a Webots project and load any world under
`training_worlds/` or `testing_worlds/` to run the E-puck controller
interactively.

## Project structure

```text
CODE
controllers/maze_nav/       The baseline robot controller that the paper evaluates: vision-based
                            wall/target detection, navigation logic, visual corruption
                            (corruption.py), and per-trial CSV logging.
controllers/new_main/       The camera-only exploration robot: floor/wall network -> wall scan ->
                            dead reckoning -> map -> explore -> drive to the red ball.
                            Its runs are logged under controllers/new_main/logs/ (not in git).
controllers/collect_labels/ Collects the camera pictures and labels for the perception experiments.
eval/                       Automated evaluation: sweeps a controller across (world, corruption,
                            severity, seed) headless; scoring, predictor and figures. Large
                            generated output goes to eval/results/ (not in git).
network/                    train_floor_wall.py: trains the floor/wall network (MobileNet) from
                            the pairs in learn_data/.
tools/                      Scripts that generate and check maze worlds (.wbt files and .svg previews).
protos/                     Patched E-puck.proto that every world loads (relative EXTERNPROTO).
                            Upstream's translucent body-LED shell sat ~5 mm from the front camera
                            and drew a thin "V" into every front frame; the shell mesh is removed.

WORLDS (Webots .wbt files)
worlds/train, worlds/val    Current maze sets (48 training, 20 validation), E-puck "V" fixed.
worlds/sealed_test          26 held-out test mazes. SEALED: never tune on them or run them to debug.
training_worlds/            15 older training mazes (train_maze_*).
testing_worlds/             5 held-out test mazes. SEALED.

DATA (large, not in git)
learn_data/                 Floor/wall training pairs and the trained networks
                            (floor_wall_mobilenet.pt is the one in use). Git does NOT hold the
                            models, so keep your own backup copy.
perception_data/            Collected perception data.
manual_runs/                Logs and pictures of runs driven by hand.

DOCS
docs/                       History: RESULTS.md (old baseline results), problem.md (old bug
                            analysis), a diagnosis report and the old sweep log. They describe the
                            retired 16-maze set and are kept for reference only.
docs/new_main_verification/ Run-by-run results (world, outcome, time) of the 9f, 9g and 9h tests.

REMOVED from the folder on 2026-10-03 (all still in git history)
hard_case_worlds/           held-out hard-case mazes (SEALED)
learn_worlds/               learn_01..learn_11, the floor/wall training worlds (learn_02 = unseen test)
perception_worlds/          worlds for the perception data (controllers/collect_labels/ needs them)
maze_registry.csv           table of the 20-maze set (tools/handspec_mazes.py patches it)
Restore any of them with:   git checkout archive-before-cleanup-2026-10-03 -- <name>
(the tag points at commit 764598d). The old new_main run logs and eval/results/ were
deleted for good; they were not in git.
```

## Running one trial manually (in the Webots IDE)

Open any world file in Webots and press play. A few environment variables
control the run, all optional:

| Variable | Effect |
| --- | --- |
| `MAZE_NAV_CORRUPTION` | One of `clean`, `low_illumination`, `motion_blur`, `defocus_blur`, `occlusion`, `noise`, `brightness_contrast`, `reduced_fov`. Default `clean`. |
| `MAZE_NAV_CORRUPTION_SEVERITY` | `1`-`5`. Default `1`. |
| `MAZE_NAV_SPAWN_SEED` | Randomizes the robot's start position and the target's position (for worlds that support it). Omit to use the world's baked-in positions. |
| `MAZE_NAV_AUTO_QUIT` | Set to `1` to make Webots quit automatically when the trial ends (used by the automated sweep; leave unset for interactive runs). |
| `MAZE_NAV_LOG_DIR` / `MAZE_NAV_LOG_NAME` | Where the per-trial CSV log is written. Defaults to `manual_runs/` with a timestamped filename. |

## Running the automated evaluation sweep

```bash
# Preview how many trials would run, without launching anything:
python eval/run_eval.py --dry-run --timeout 180

# A quick smoke test (2 seeds, clean condition only, capped at 6 trials):
python eval/run_eval.py --world-set train --corruptions clean --num-seeds 2 \
    --timeout 180 --max-trials 6 --run-name smoke_test

# A full sweep across every training world, corruption type, and severity:
python eval/run_eval.py --world-set train --timeout 300 --run-name full_run
```

Results land under `eval/results/<run-name>/`: a `summary.jsonl` (one row
per trial), the per-trial CSV logs, and Webots' stdout logs. The sweep is
resumable -- rerunning the same command skips trials already recorded, so a
crashed or interrupted run can just be restarted.

Run `python eval/run_eval.py --help` for the full list of options
(picking specific worlds/corruptions/severities/seeds, shuffling order,
etc).

## Outcome definitions

Each trial ends in exactly one outcome. They are reported separately, with
counts, and never merged:

| Outcome | Meaning |
| --- | --- |
| `success` (target reached) | Reached the target with no collision, within the sim-time cap. A collision on the same step as reaching the target is a `collided`. |
| `collided` | A collision ended the trial. |
| `timeout` | The sim-time cap was reached: no collision, target not reached. |
| `incomplete` | The eval driver's wall-clock kill fired *before* the sim cap. The trial never finished, so it says nothing about the controller and is **not** a timeout. (`no_data` and `crashed_or_unknown` are the other "never finished" cases.) |

The **no-collision rate** (`success` + `timeout`, over all trials) is its own
measure and is never called success: a robot that never moves has a perfect
one. It is always read next to distance and progress, recorded per trial in
`summary.jsonl` (and re-derivable from any trial CSV):

- `path_length_m`, `mean_speed_m_s` -- distance traveled.
- `route_progress` / `route_best_progress` -- share of the shortest maze route
  to the target covered at the end / at the closest point ever reached
  (`route_length_m`, `route_remaining_final_m`, `route_remaining_min_m` are the
  underlying distances). Routed through the real walls via `eval/maze_graph.py`.
- `progress_euclid` / `best_progress_euclid` -- the same, in straight-line
  distance (`initial_dist_to_target`, `min_dist_to_target`).
- `max_displacement_from_start_m` / `net_displacement_m` -- how far the robot
  ever got from its spawn / ended up. This is what exposes a "safe" robot that
  spins or jitters in place: it can log meters of path and never leave a 5 cm
  patch. A trial is called *stalled* if this stays under 1 m (`--stall-m`).

## Viewing results

```bash
# one table per run -- outcomes with counts, then distance and progress
python eval/report.py --run baseline1_full_corruption_sweep
python eval/report.py --run baseline1_full_corruption_sweep baseline2_full_corruption_sweep \
    --by overall corruption_severity maze --out eval/results/report.md --trials-csv eval/results/trials.csv
```

`eval/report.py` scores each run on its own (runs are never pooled) and
re-classifies every trial from its own CSV, so sweeps recorded before these
rules get the same treatment. Pass `--wall-clock-is-timeout` for a run made
without `--sim-timeout`, where the wall-clock kill was the time limit.

`eval/results_visualization.ipynb` still charts outcomes, but it pools every
`eval/results/*/summary.jsonl` -- including different baselines and
ablations -- into one table, so use `report.py` for any per-run number.
`docs/RESULTS.md` is a hand-curated snapshot plus a written narrative.

## Maze2 clean-baseline findings

Deep-dive on `train_maze_02.wbt` under the `clean` (no corruption) condition,
two spawn seeds:

- **seed 0 (`collided`, discarded)**: the robot spawned heading almost
  directly (`(-0.199, -0.980)` unit vector) into a wall only 0.225m away.
  The debounced wall detector didn't fire until 73% of that clearance was
  already used (t=3.04s), and the evasive in-place turn it triggered
  clipped a second, perpendicular wall in the corner -- `collided` at
  t=5.696s, having covered just 0.25m. This was a spawn-geometry hazard,
  not a controller defect; the CSV/log/images for this trial were deleted
  and it was rerun with a different seed.
- **seed 1 (`timeout`, current result)**: normal spawn, zero collisions,
  full 240s run, `path_length_m = 20.89`, ends at `dist_to_target = 3.11m`.
  Reproduces the same structural loop-trap seen on maze1 -- only 30/100
  grid cells explored in 240s, no long dead stall this time but still far
  too little coverage for a 100-cell maze at the controller's ~0.087 m/s
  effective speed. The red target was genuinely glimpsed twice (confirmed
  against the raw HSV mask and the saved camera frames -- a coherent red
  blob, not noise) but both sightings occur mid-turn on an already-set
  heading and don't visibly influence steering; the trial's closest
  approach to the target happens 10s before either sighting, from
  wall-following alone.

## Generating new maze worlds

```bash
python tools/generate_maze_world.py generate --size 8 --seed 42 \
    --out testing_worlds/test_maze_16 \
    --wall-material glossy_paint --floor-material carpet_wooly \
    --background dusk --luminosity 0.9 --shadows --clutter 2
```

Every maze can also get its own textured wall/floor material, skybox +
lighting preset, and a couple of purely decorative (non-collidable) clutter
props, so worlds vary in more than just layout and flat wall/floor hue. The
material PROTOs (`--wall-material`/`--floor-material`, see `WALL_MATERIALS`/
`FLOOR_MATERIALS` in the script) are still tinted by `--wall-color`/
`--floor-color`, so `ColorWallDetector`'s hue-matching keeps working the same
way -- only the fine surface texture changes. All of this defaults to the
original flat, untextured look if omitted.

See the script's own docstring (`python tools/generate_maze_world.py --help`)
for the `convert` mode (turning an existing `.svg` into a `.wbt`) and the
full set of layout/appearance options.




@MISC{Webots,
  AUTHOR = {Webots},
  TITLE  = {http://www.cyberbotics.com},
  NOTE   = {Commercial Mobile Robot Simulation Software},
  EDITOR = {Cyberbotics Ltd.},
  URL    = {http://www.cyberbotics.com}
}