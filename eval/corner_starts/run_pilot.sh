#!/bin/bash
# The corner-start pilot (108 runs, 60 s limit, 5 Webots at a time). Run from the repository root:
#   bash eval/corner_starts/run_pilot.sh
# Results: eval/results/nav_corner_pilot_2026-11-27/   (not committed: eval/results is git-ignored)
OUT=eval/results/nav_corner_pilot_2026-11-27
# 7 mazes (5 test + 2 train picked with random.Random(0).sample(train mazes, 2)) x 7 corner starts x 2 corruptions = 98 runs
python eval/nav_eval.py --resume $OUT --walls network --mazes test_maze_01 test_maze_02 test_maze_03 test_maze_04 test_maze_05 train_maze_11 train_maze_20 \
    --starts corner --corner-count 7 --corruptions motion_blur reduced_fov --severities 5 --max-time 60 --jobs 5
# 10 runs of noise 5 (no-danger condition): 2 corner starts in each test maze
python eval/nav_eval.py --resume $OUT --walls network --split test \
    --starts corner --corner-count 2 --corruptions noise --severities 5 --max-time 60 --jobs 5
