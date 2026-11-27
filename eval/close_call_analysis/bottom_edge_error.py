"""TASK 1: how wrong is the network's wall bottom edge?

For every saved picture pair (network mask vs true mask, 64 x 48) and every column where BOTH masks show wall:
    row error = (lowest wall row in the TRUE mask) - (lowest wall row in the NETWORK mask)
    positive = the network's edge is too high = the wall looks FARTHER than it is.
The rows are turned into distances with the robot's own geometry (controllers/new_main/wall_scan.py).

Step 1 (slow, once): read every picture pair and save the lowest wall row of every column in
cache/<run>.npz  (the other scripts reuse this cache).
Step 2 (fast): statistics per corruption x severity x split group  ->  bottom_edge_error.csv + plot.

Run:   python bottom_edge_error.py            (all runs; resumes if the cache is partly built)
       python bottom_edge_error.py --limit 50 (quick test on the first 50 runs; not for the report)
Needs ground truth (the _true.png masks): fine here, this is diagnosis of finished runs.
"""

import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
import pandas as pd

import common


def cache_path(run):
    return os.path.join(common.CACHE, run + '.npz')


def read_run(args):
    """Read all picture pairs of one run (skipping step 0) and save the lowest wall row per column."""
    run, steps_dir = args
    out = cache_path(run)
    if os.path.exists(out):
        return run, 'cached'
    image_dir = os.path.join(steps_dir, 'images')
    steps, rows_net, rows_true = [], [], []
    for name in sorted(os.listdir(image_dir)):
        if not name.endswith('_walls.png'):
            continue
        step = int(name[:6])
        if step == 0:                      # the true mask of step 0 is empty
            continue
        net = cv2.imread(os.path.join(image_dir, name), cv2.IMREAD_GRAYSCALE) > 0
        true = cv2.imread(os.path.join(image_dir, name.replace('_walls', '_true')), cv2.IMREAD_GRAYSCALE) > 0
        steps.append(step)
        rows_net.append(common.bottom_rows(net))
        rows_true.append(common.bottom_rows(true))
    width = rows_net[0].shape[0] if steps else 0
    np.savez_compressed(out + '.tmp.npz', steps=np.array(steps, dtype=np.int32),
                        rows_net=np.array(rows_net, dtype=np.int8).reshape(len(steps), width),
                        rows_true=np.array(rows_true, dtype=np.int8).reshape(len(steps), width))
    os.replace(out + '.tmp.npz', out)       # (so a stopped run never leaves a half-written file)
    return run, 'built'


def build_cache(runs):
    os.makedirs(common.CACHE, exist_ok=True)
    jobs = list(zip(runs.run, runs.steps_dir))
    with Pool(16) as pool:
        for i, (run, what) in enumerate(pool.imap_unordered(read_run, jobs, chunksize=4)):
            if i % 200 == 0:
                print(f'cache: {i}/{len(jobs)} runs', flush=True)


def load_cache(run):
    z = np.load(cache_path(run))
    return z['steps'], z['rows_net'].astype(int), z['rows_true'].astype(int)


def column_errors(rows_net, rows_true):
    """Per column where both masks show wall (all pictures of a run stacked).
    Returns row_error, true distance (m), distance error (cm; NaN if the network edge is above the horizon)."""
    width = rows_net.shape[1]
    both = (rows_net >= 0) & (rows_true >= 0)
    row_error = (rows_true - rows_net)[both]
    cols = np.where(both)[1]
    table = common.distance_table(width).dist
    d_true = table[rows_true[both], cols]
    d_net = table[rows_net[both], cols]
    return row_error, d_true, (d_net - d_true) * 100


def summarise(row_error, d_true, d_err_cm):
    """One row of statistics for a set of columns."""
    near20 = (d_true < 0.20) & np.isfinite(d_err_cm)
    near50 = (d_true < 0.50) & np.isfinite(d_err_cm)
    return dict(columns=len(row_error),
                median_row_error=np.median(row_error),
                share_ge1_row_too_high=np.mean(row_error >= 1),
                share_ge1_row_too_low=np.mean(row_error <= -1),
                share_ge5_rows_too_low=np.mean(row_error <= -5),
                median_dist_err_cm_under20=np.median(d_err_cm[near20]) if near20.any() else np.nan,
                columns_under20=int(near20.sum()),
                median_dist_err_cm_under50=np.median(d_err_cm[near50]) if near50.any() else np.nan,
                columns_under50=int(near50.sum()))


def main():
    runs = common.load_runs()
    if '--limit' in sys.argv:
        runs = runs.iloc[:int(sys.argv[sys.argv.index('--limit') + 1])]
    build_cache(runs)

    # collect columns per (corruption, severity, split)
    pieces = {}
    by_world = {}
    for run, corruption, severity, split, world in zip(runs.run, runs.corruption, runs.severity, runs.split, runs.world):
        steps, rows_net, rows_true = load_cache(run)
        if len(steps) == 0:
            continue
        errors = column_errors(rows_net, rows_true)
        pieces.setdefault((corruption, severity, split), []).append(errors)
        by_world.setdefault((corruption, severity, world), []).append(errors)

    def stats_for(keys):
        parts = [p for k in keys for p in pieces.get(k, [])]
        if not parts:
            return None
        return summarise(*[np.concatenate([p[i] for p in parts]) for i in range(3)])

    table = []
    for corruption, severity in sorted({(c, s) for c, s, _ in pieces}, key=lambda k: (k[0] != 'clean', k[0], k[1])):
        for group, splits in (('train', ['train']), ('val', ['val']), ('train+val', ['train', 'val']), ('test', ['test'])):
            stats = stats_for([(corruption, severity, s) for s in splits])
            if stats:
                table.append(dict(corruption=corruption, severity=severity, split_group=group, **stats))
    table = pd.DataFrame(table)
    table.to_csv(os.path.join(common.HERE, 'bottom_edge_error.csv'), index=False, float_format='%.4f')
    print(table[table.split_group.isin(['train+val', 'test'])].round(3).to_string(index=False))

    # same statistics per maze (to check single-maze observations, e.g. motion blur 5 in train_maze_02)
    per_maze = []
    for (corruption, severity, world), parts in sorted(by_world.items()):
        stats = summarise(*[np.concatenate([p[i] for p in parts]) for i in range(3)])
        per_maze.append(dict(corruption=corruption, severity=severity, world=world, **stats))
    per_maze = pd.DataFrame(per_maze)
    per_maze.to_csv(os.path.join(common.HERE, 'bottom_edge_error_by_maze.csv'), index=False, float_format='%.4f')
    print('\nmotion blur 5, per maze:')
    print(per_maze[(per_maze.corruption == 'motion_blur') & (per_maze.severity == 5)].round(3).to_string(index=False))
    make_plot(table)


def make_plot(table):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharex=True)
    panels = [('share_ge1_row_too_high', 'share of columns >= 1 row too high'),
              ('median_dist_err_cm_under20', 'median distance error, walls < 20 cm (cm)')]
    for ax, (column, title) in zip(axes, panels):
        for corruption in common.CORRUPTIONS:
            t = table[(table.corruption == corruption) & (table.split_group == 'train+val')].sort_values('severity')
            ax.plot(t.severity, t[column], marker='o', label=corruption)
        clean = table[(table.corruption == 'clean') & (table.split_group == 'train+val')]
        if len(clean):
            ax.axhline(clean[column].iloc[0], color='k', linestyle='--', label='clean')
        ax.set_title(title, fontsize=10)
        ax.set_xlabel('severity')
        ax.set_xticks([1, 2, 3, 4, 5])
        ax.grid(alpha=0.3)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', ncol=8, fontsize=8)       # (below the plots, not over the lines)
    fig.suptitle('Wall bottom-edge error of the network (train + val mazes)')
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(common.HERE, 'bottom_edge_error.png'), dpi=130)


if __name__ == '__main__':
    main()
