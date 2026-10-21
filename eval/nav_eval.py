"""Batch evaluation of the navigator (controllers/new_main): one command runs every maze x start,
headless, and writes the results table.

Run from the project folder:
    python eval/nav_eval.py                                  # everything (about 200 runs)
    python eval/nav_eval.py --split test --walls network     # only some of it
    python eval/nav_eval.py --resume eval/results/nav_2026-10-09_0930    # finish a stopped batch
    python eval/nav_eval.py --summary-only eval/results/nav_2026-10-09_0930  # just redo the tables

What one batch does:
    for each wall source (network = the real method, true = DIAGNOSTIC with perfect wall masks)
      for each maze of the chosen splits (controllers/new_main/splits.json)
        for each start (canonical, swapped, start1, start2, start3)
          start Webots headless; new_main drives; run_judge.py scores the run and adds a row to runs.csv

Then it scores every run (simulator truth, scoring only):
    SPL       success x shortest route / max(shortest route, path driven)   (0 for a failed run)
    progress  how much of the shortest route was covered: 1 - route left at the end / route at the start
              (1 for a success, 0 if the robot ended farther away than it started)
and writes, into the batch folder (eval/results/nav_<date_time>/, not committed to git):
    runs.csv          one row per run, written by run_judge.py
    runs_scored.csv   the same plus shortest route, SPL and progress
    crashed.csv       runs where Webots ended without a result (crash or wall-clock limit)
    summary.csv / summary.md   counts and averages per wall source and split, and per maze
    logs/             the Webots console output of every run

Shortest routes come from eval/route_geometry.py (the real wall shapes, robot centre kept 4 cm from
walls). It needs scipy:  pip install scipy
"""

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

EVAL = Path(__file__).resolve().parent
PROJECT = EVAL.parent
sys.path.insert(0, str(EVAL))
from maze_graph import compute_spl                   # noqa: E402
from route_geometry import route_remaining_m         # noqa: E402
from webots_launch import launch_trial, WEBOTS_BIN_DEFAULT   # noqa: E402

STARTS = ['canonical', 'swapped', 'start1', 'start2', 'start3']
SPLITS = json.loads((PROJECT / 'controllers' / 'new_main' / 'splits.json').read_text())
OUTCOMES = ['success', 'collided', 'timeout', 'stopped', 'crashed']


def world_file(maze):
    folder = 'testing_worlds' if maze.startswith('test_') else 'training_worlds'
    return PROJECT / folder / f'{maze}.wbt'


def split_of(maze):
    for split, mazes in SPLITS.items():
        if maze in mazes:
            return split
    return '?'


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    if not rows:
        return
    fields = []                                   # every column that appears in any row, in order
    for row in rows:
        fields += [key for key in row if key not in fields]
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


# ---------- running ----------
def run_batch(out, mazes, walls_list, starts, max_time, wall_clock_limit, webots_bin):
    runs_csv = out / 'runs.csv'
    crashed_csv = out / 'crashed.csv'
    done = {(r['world'], r['start'], r['walls']) for r in read_csv(runs_csv) + read_csv(crashed_csv)}
    todo = [(w, m, s) for w in walls_list for m in mazes for s in starts if (m, s, w) not in done]
    print(f'{len(done)} runs already done, {len(todo)} to run. Results: {out}')
    for i, (walls, maze, start) in enumerate(todo, 1):
        label = f'[{i}/{len(todo)}] {maze} {start} walls={walls}'
        env = os.environ.copy()
        for name in ('NAV_COLLECT', 'NAV_VIEW'):        # these would switch new_main to another mode
            env.pop(name, None)
        env.update(NAV_START=start, NAV_WALLS=walls, NAV_SHOW='0', NAV_BATCH='1',
                   NAV_MAX_TIME=str(max_time), NAV_RESULTS=str(runs_csv))
        rows_before = len(read_csv(runs_csv))
        result = launch_trial(world_path=world_file(maze), env=env, timeout_s=wall_clock_limit,
                              stdout_log_path=out / 'logs' / f'{maze}_{start}_{walls}.log',
                              webots_bin=webots_bin, repo_root=PROJECT)
        rows = read_csv(runs_csv)
        if len(rows) > rows_before:
            row = rows[-1]
            print(f'{label} -> {row["outcome"]} after {float(row["sim_time_s"]):.0f} s '
                  f'(took {result["wall_clock_s"]:.0f} s)', flush=True)
        else:                                           # Webots ended without a result line
            why = 'wall-clock limit' if result['timed_out'] else f'exit code {result["return_code"]}'
            crashed = read_csv(crashed_csv) + [dict(world=maze, start=start, walls=walls, outcome='crashed', note=why)]
            write_csv(crashed_csv, crashed)
            print(f'{label} -> CRASHED ({why}), see logs/{maze}_{start}_{walls}.log', flush=True)


# ---------- scoring ----------
def score_runs(out):
    """runs.csv + crashed.csv -> list of rows with split, shortest route, SPL and progress"""
    scored = []
    for row in read_csv(out / 'runs.csv'):
        maze = row['world']
        wbt = world_file(maze)
        ball = (float(row['ball_x']), float(row['ball_y']))
        route_at_start, route_at_end = route_remaining_m(
            wbt, ball, [float(row['start_x']), float(row['final_x'])], [float(row['start_y']), float(row['final_y'])])
        spl = compute_spl(row['outcome'], float(row['path_length_m']), route_at_start)
        if row['outcome'] == 'success' or route_at_start <= 0:
            progress = 1.0                             # (success = within 10 cm of the ball, counts as all the way)
        else:
            progress = max(0.0, 1.0 - route_at_end / route_at_start)
        scored.append(dict(row, split=split_of(maze), shortest_route_m=round(route_at_start, 3),
                           route_left_m=round(route_at_end, 3), spl=round(spl, 3), progress=round(progress, 3)))
    for row in read_csv(out / 'crashed.csv'):
        scored.append(dict(world=row['world'], start=row['start'], walls=row['walls'], outcome='crashed',
                           split=split_of(row['world']), spl=0.0, progress=0.0, note=row['note']))
    return scored


def group_summary(rows):
    """counts and averages for one group of runs"""
    n = len(rows)
    count = {o: sum(r['outcome'] == o for r in rows) for o in OUTCOMES}
    wins = [r for r in rows if r['outcome'] == 'success']
    driven = [r for r in rows if r['outcome'] != 'crashed']

    def mean(values, digits=3):
        return round(sum(values) / len(values), digits) if values else ''
    return dict(runs=n, **count,
                success_rate=round(count['success'] / n, 3) if n else '',
                collision_rate=round(count['collided'] / n, 3) if n else '',
                spl=mean([float(r['spl']) for r in rows]),
                progress=mean([float(r['progress']) for r in rows]),
                time_to_ball_s=mean([float(r['sim_time_s']) for r in wins], 1),
                path_m=mean([float(r['path_length_m']) for r in wins], 2),
                closest_wall_cm=round(100 * min(float(r['closest_wall_m']) for r in driven), 1) if driven else '')


def summarize(out):
    scored = score_runs(out)
    if not scored:
        print('no runs yet')
        return
    write_csv(out / 'runs_scored.csv', scored)
    table, per_maze = [], []
    for walls in sorted({r['walls'] for r in scored}):
        for split in ('train', 'val', 'test', 'all'):
            rows = [r for r in scored if r['walls'] == walls and (split == 'all' or r['split'] == split)]
            if rows:
                table.append(dict(walls=walls, split=split, **group_summary(rows)))
        for maze in sorted({r['world'] for r in scored}):
            rows = [r for r in scored if r['walls'] == walls and r['world'] == maze]
            if rows:
                per_maze.append(dict(walls=walls, maze=maze, split=split_of(maze), **group_summary(rows)))
    write_csv(out / 'summary.csv', table + per_maze)

    columns = ['walls', 'split', 'runs', 'success', 'collided', 'timeout', 'stopped', 'crashed',
               'success_rate', 'spl', 'progress', 'time_to_ball_s', 'closest_wall_cm']
    lines = ['# Navigator results', '',
             'walls = network: the real method (camera -> wall network). '
             'walls = true: DIAGNOSTIC, perfect wall masks from the simulator.', '',
             '| ' + ' | '.join(columns) + ' |', '|' + '---|' * len(columns)]
    lines += ['| ' + ' | '.join(str(r[c]) for c in columns) + ' |' for r in table]
    lines += ['', '## Per maze', '', '| ' + ' | '.join(['maze'] + columns[:1] + columns[2:]) + ' |',
              '|' + '---|' * (len(columns))]
    lines += ['| ' + ' | '.join(str(r[c]) for c in ['maze'] + columns[:1] + columns[2:]) + ' |' for r in per_maze]
    lines += ['', 'time_to_ball_s: mean over successful runs. closest_wall_cm: closest the robot centre came to '
              'a wall in any run (collision below 4 cm).']
    (out / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines[:6 + len(table)]))
    print(f'\nFull tables: {out / "summary.md"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--split', nargs='+', default=['train', 'val', 'test'], choices=['train', 'val', 'test'])
    parser.add_argument('--walls', nargs='+', default=['network', 'true'], choices=['network', 'true'])
    parser.add_argument('--mazes', nargs='+', help='only these mazes, e.g. train_maze_01 test_maze_03')
    parser.add_argument('--starts', nargs='+', default=STARTS)
    parser.add_argument('--max-time', type=float, default=240, help='simulated seconds per run (default 240)')
    parser.add_argument('--wall-clock-limit', type=float, default=1800,
                        help='real seconds before a stuck Webots is killed (default 1800)')
    parser.add_argument('--webots-bin', default=WEBOTS_BIN_DEFAULT)
    parser.add_argument('--resume', type=Path, help='continue the batch in this folder')
    parser.add_argument('--summary-only', type=Path, help='only (re)write the tables of this batch folder')
    args = parser.parse_args()

    if args.summary_only:
        summarize(args.summary_only)
        return
    out = args.resume or PROJECT / 'eval' / 'results' / time.strftime('nav_%Y-%m-%d_%H%M')
    (out / 'logs').mkdir(parents=True, exist_ok=True)
    mazes = args.mazes or [m for split in args.split for m in SPLITS[split]]
    run_batch(out, mazes, args.walls, args.starts, args.max_time, args.wall_clock_limit, args.webots_bin)
    summarize(out)


if __name__ == '__main__':
    main()
