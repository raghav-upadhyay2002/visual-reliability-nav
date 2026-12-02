#!/bin/bash
# Step 3 check: do the picture-saving settings change how the robot drives?
# Runs 3 old-style runs (same maze, start, corruption, severity) and writes them into eval/results/<folder>.
# Usage:  bash eval/corner_starts/cadence_check.sh <folder name under eval/results>
OUT=eval/results/$1
python eval/nav_eval.py --resume $OUT --walls network --mazes train_maze_01 --starts start3 --corruptions motion_blur --severities 5 --max-time 60
python eval/nav_eval.py --resume $OUT --walls network --mazes train_maze_01 --starts start3 --corruptions reduced_fov --severities 5 --max-time 60
python eval/nav_eval.py --resume $OUT --walls network --mazes test_maze_01 --starts canonical --corruptions occlusion --severities 5 --max-time 60
