"""Compare the step logs of runs made with two settings: same run name in two result folders.
Compares true_x, true_y, state, left_cmd, right_cmd (and odometry) of every step.
Run:  python eval/corner_starts/compare_steps.py eval/results/<folder A> eval/results/<folder B>
"""
import os
import sys

import pandas as pd

COLUMNS = ['sim_time_s', 'state', 'left_cmd', 'right_cmd', 'true_x', 'true_y', 'true_heading', 'odo_x', 'odo_y']

a_dir, b_dir = sys.argv[1], sys.argv[2]
all_same = True
for run in sorted(os.listdir(os.path.join(a_dir, 'steps'))):
    a = pd.read_csv(os.path.join(a_dir, 'steps', run, 'steps.csv.gz'), usecols=COLUMNS)
    b = pd.read_csv(os.path.join(b_dir, 'steps', run, 'steps.csv.gz'), usecols=COLUMNS)
    same = len(a) == len(b) and a.equals(b)
    all_same &= same
    pictures = [len([f for f in os.listdir(os.path.join(d, 'steps', run, 'images')) if f.endswith('_walls.png')]) for d in (a_dir, b_dir)]
    if same:
        print(f'{run}: IDENTICAL ({len(a)} steps; wall pictures saved {pictures[0]} vs {pictures[1]})')
    else:
        n = min(len(a), len(b))
        differs = (a.iloc[:n] != b.iloc[:n]).any(axis=1)
        first = int(differs.idxmax()) if differs.any() else None
        print(f'{run}: DIFFERENT (steps {len(a)} vs {len(b)}; first differing step {first})')
        if first is not None:
            print(a.iloc[first:first + 2].to_string()); print(b.iloc[first:first + 2].to_string())
print('ALL IDENTICAL' if all_same else 'NOT IDENTICAL')
