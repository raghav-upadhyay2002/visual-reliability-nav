# Experiments

## Tools used by everything

| File | What it does |
| --- | --- |
| `nav_eval.py` | Runs batches of Webots runs and scores them ([docs/ROBOT.md](../docs/ROBOT.md)). |
| `webots_launch.py` | Starts one Webots and kills it if it hangs. |
| `route_geometry.py`, `maze_graph.py` | Shortest route in a maze, for SPL and progress. |

## The story, in order

Each step has its own report. Later code imports earlier code, so don't move or delete the folders.

| # | Folder | Question | Report |
| --- | --- | --- | --- |
| 1 | `close_call_analysis/` | When and where does the robot get closer than 6 cm to a wall? | [REPORT.md](close_call_analysis/REPORT.md) |
| 2 | `corner_starts/` | Do starts just before inside corners give more such events? | [PILOT_REPORT.md](corner_starts/PILOT_REPORT.md), [TOPUP_PLAN.md](corner_starts/TOPUP_PLAN.md) |
| 3 | `predictor_vs_ood/` (round 1) | Can our predictor beat OOD detectors? | [RESULTS.md](predictor_vs_ood/RESULTS.md) |
| 4 | `.../round2/` | Same, after fixing an unfair artefact (black bars in reduced_fov). | [RESULTS.md](predictor_vs_ood/round2/RESULTS.md) |
| 5 | `.../round3/` | Is the timing signal real? Which label and horizon? | [RESULTS.md](predictor_vs_ood/round3/RESULTS.md) |
| 6 | freeze | Setup fixed before any new data. | [FROZEN_SETUP.md](predictor_vs_ood/FROZEN_SETUP.md) |
| 7 | `.../round4/` | Corruptions the predictor never saw (existing data). | [RESULTS.md](predictor_vs_ood/round4/RESULTS.md) |
| 8 | `.../round5/` | Fresh test on new runs; closed loop (robot stops on a warning). | tables only: [fresh](predictor_vs_ood/round5/tables_fresh.md), [held-out](predictor_vs_ood/round5/tables_fresh_heldout.md) |

Reports are dated snapshots. Where an older one says something was not run yet, a later step may have run it:
the top-up sweep (`corner_starts/run_topup.sh`, without defocus_blur) ran after round 4 and is round 5's fresh data.
Reports also mention `.log` files; those are no longer in git.

## Words

- **Collision / close call:** robot centre closer than 4 cm / 6 cm to a wall.
- **Ours:** a small network that predicts "close call within 3 s" from the picture (`picture only`) or picture plus
  the robot's own signals (`picture + signals`).
- **OOD-KL, OOD-AE:** detectors that only learn clean pictures and flag unusual ones.
- **Corruption-only:** an oracle that knows only which corruption is on. A bar to beat, not a usable method.
- **Warned >= 1 s early:** the alarm was on, for at least 1 s, in the 2 s before the event.
- **Timing AUC:** does the score rise just before the event? 0.5 = no sense of timing.

## Headline result: the fresh test

Frozen setup, models trained only on the old data, tested on 1,040 new runs (reduced_fov, occlusion, motion_blur at
severities 4-5: 308 success, 14 collided, 717 timeout, 1 crashed). Thresholds were chosen on old validation data for
1 false alarm per minute; the rate each method **really reached** is in the last column.

| method | collisions warned >= 1 s early (of 14) | close calls (of 64) | timing AUC, collisions | false alarms/min reached |
| --- | --- | --- | --- | --- |
| Random | 3% | 2% | 0.49 | 1.06 |
| Corruption-only (oracle) | 14% | 6% | 0.50 | 0.47 |
| OOD-KL | 0% | 2% | 0.42 | 4.79 |
| OOD-AE | 1% | 3% | 0.56 | 4.56 |
| Ours: picture only | 34% | 37% | 0.65 | 2.59 |
| Ours: picture + signals | 50% | 46% | 0.81 | 2.44 |

Read with care: only 14 collisions; no method hit its target rate; defocus_blur is not included. Intervals and paired
differences are in [tables_fresh.md](predictor_vs_ood/round5/tables_fresh.md). Against both OOD detectors,
picture + signals is ahead with 95% intervals above zero; against Corruption-only the collision intervals include zero.
On corruptions left out of training the picture is mixed: see the held-out tables.

## Running the analyses again

They read recorded runs in `eval/results/` (not in git) under these fixed folder names:

| Folder in `eval/results/` | Size | Used by |
| --- | --- | --- |
| `nav_corruption_sweep_frozen_2026-10-29_1114` | 5.3 GB | close calls, rounds 1-5 |
| `nav_reduced_fov_crop_2026-11-01_1258` | 0.2 GB | close calls, rounds 1-5 |
| `nav_corner_pilot_2026-11-27` | 0.1 GB | corner starts |
| `nav_topup_2026-11-29` | 1.1 GB | round 5 fresh test |
| `nav_closed_loop_2026-11-29` | 1.5 GB | round 5 closed loop |

Copy those folders rather than re-running the sweeps: the logger now saves pictures every 0.256 s (0.512 s for the
first two folders), and `build_dataset.py` uses every saved picture.

Order: `close_call_analysis/` scripts, then `predictor_vs_ood/build_dataset.py`, then each round. The exact commands are
at the end of each report. Round 5 has no report; its script headers give the commands, in this order:
`train_main.py`, `make_thresholds.py`, `build_fresh.py`, `fresh_test.py score`, `fresh_test.py evaluate`,
`make_fresh.py`; then `closed_loop_run.py stage1`, `closed_loop_run.py stage2`, `closed_loop_analysis.py`.
Training needs a GPU and takes hours in total.

`round5/closed_loop_runs.csv` currently holds only the 2-run smoke test, not the pilot.
