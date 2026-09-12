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
controllers/maze_nav/   The robot's own controller: vision-based wall/target
                         detection, navigation logic, visual corruption
                         (corruption.py), and per-trial CSV logging.
eval/                    Automated evaluation pipeline -- sweeps the
                         controller across many (world, corruption,
                         severity, seed) combinations, headless.
tools/                   generate_maze_world.py -- generates new maze .wbt
                         worlds (and matching .svg previews) from a seed.
training_worlds/         Maze worlds used for training/development (11).
testing_worlds/          Held-out maze worlds for evaluation (5).
RESULTS.md               Current baseline results table (success/collision/
                         timeout rates by corruption type, severity, maze).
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

## Viewing results

Open `eval/results_visualization.ipynb` and run all cells -- it reads every
`eval/results/*/summary.jsonl` and produces both the outcome charts and the
full data tables (grouped by corruption type, by severity, and by maze).
`RESULTS.md` is a hand-curated snapshot of that notebook's tables plus a
written narrative.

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
