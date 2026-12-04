"""Round 6 check of the "stop and look" response on single runs: how far the robot really turned and moved during each look,
what the navigator's map gained, and how fast it drove with a warning on. (Simulator truth is used for checking only.)

  python eval/predictor_vs_ood/round6/check_look.py <run folder with steps.csv.gz, monitor.csv, looks.csv> ...
"""

import math
import os
import sys

import numpy as np
import pandas as pd

for folder in sys.argv[1:]:
    steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'))
    looks = pd.read_csv(os.path.join(folder, 'looks.csv'))
    monitor = pd.read_csv(os.path.join(folder, 'monitor.csv'))
    t = steps.sim_time_s.values
    heading = np.unwrap(steps.true_heading.values)
    x, y = steps.true_x.values, steps.true_y.values
    print(os.path.basename(folder.rstrip('/\\')), f'- {len(looks)} looks')
    in_look = np.zeros(len(steps), bool)
    for r in looks.itertuples():
        part = np.where((t >= r.start_s - 1e-6) & (t <= r.end_s + 1e-6))[0]
        in_look[part] = True
        turn = r.side * np.degrees(heading[part] - heading[part[0]])
        moved = 100 * math.hypot(x[part[-1]] - x[part[0]], y[part[-1]] - y[part[0]])
        print(f'  {r.start_s:6.1f} s, {"left " if r.side > 0 else "right"}: lasted {r.end_s - r.start_s:.1f} s, true turn out {turn.max():.0f} deg, '
              f'left over at the end {turn[-1]:+.0f} deg, moved {moved:.1f} cm | map: walls before {r.walls_before}, new {r.walls_new}, '
              f'lost {r.walls_lost}, newly seen squares {r.seen_new}')
    # true speed while a warning is on and the robot is not looking, against warning off
    on = np.zeros(len(steps), bool)
    for r in monitor.itertuples():
        on[int(r.step):int(r.step) + 8] = bool(r.alarm)
    speed = 100 * np.hypot(np.diff(x), np.diff(y)) / np.diff(t)
    for name, mask in (('warning on ', on), ('warning off', ~on)):
        m = (mask & ~in_look)[1:] & ~in_look[:-1] & mask[:-1] & (speed > 0.5)
        if m.sum():
            print(f'  driving, {name}: {int(m.sum())} steps, median {np.median(speed[m]):.1f} cm/s, 99th percentile {np.percentile(speed[m], 99):.1f} cm/s')
    if len(looks):
        print(f'  looks in which the map gained wall squares: {int((looks.walls_new > 0).sum())} of {len(looks)}, '
              f'median new wall squares {looks.walls_new.median():.0f}')
