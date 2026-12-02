"""Batch evaluation of the robot (controllers/maze_robot): one command runs every maze x start
(x camera corruption), headless, and writes the results tables.

Run from the project folder:
    python eval/nav_eval.py                                  # clean runs, network + true walls (200 runs)
    python eval/nav_eval.py --split test --walls network     # only some of it
    python eval/nav_eval.py --walls network --corruptions clean all --severities 1 2 3 4 5 --jobs 4
                                                             # the corruption sweep (3,600 runs), 4 Webots at a time
    python eval/nav_eval.py --resume eval/results/nav_2026-10-09_0930    # finish a stopped batch
    python eval/nav_eval.py --summary-only eval/results/nav_2026-10-09_0930  # just redo the tables

What one batch does:
    for each wall source (network = the real method, true = DIAGNOSTIC with perfect wall masks)
      for each camera condition (clean, or a corruption at a severity, see corruption.py)
        for each maze of the chosen splits (controllers/maze_robot/splits.json)
          for each start (canonical, swapped, start1, start2, start3; or the corner starts, --starts corner)
            start Webots headless; the robot drives; run_judge.py scores the run and adds a row to runs.csv;
            run_logger.py records every step into steps/<run name>/ (switch off with --no-step-logs)

Then it scores every run (simulator truth, scoring only):
    SPL       success x shortest route / max(shortest route, path driven)   (0 for a failed run)
    progress  how much of the shortest route was covered: 1 - route left at the end / route at the start
              (1 for a success, 0 if the robot ended farther away than it started)
and writes, into the batch folder (eval/results/nav_<date_time>/, not committed to git):
    runs.csv          one row per run, written by run_judge.py
    runs_scored.csv   the same plus shortest route, SPL and progress
    crashed.csv       runs where Webots ended without a result (crash or wall-clock limit)
    summary.csv / summary.md   counts and averages per wall source, camera condition and split, and per maze
    logs/             the Webots console output of every run
    steps/            the per-step records of every run (data for the failure predictor)

Shortest routes come from routes.py (the real wall shapes, robot centre kept 4 cm from walls).
Windows only: Webots is started and, if it hangs, killed through its process id.
"""

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EVAL = Path(__file__).resolve().parent
PROJECT = EVAL.parent
sys.path.insert(0, str(EVAL))
from routes import route_remaining_m, spl as spl_of  # noqa: E402

WEBOTS_BIN_DEFAULT = r"C:\Program Files\Webots\msys64\mingw64\bin\webots-bin.exe"

STARTS = ['canonical', 'swapped', 'start1', 'start2', 'start3']
CORRUPTIONS = ['low_illumination', 'motion_blur', 'defocus_blur', 'occlusion', 'noise', 'brightness_contrast',
               'reduced_fov']    # same list as controllers/maze_robot/corruption.py
SPLITS = json.loads((PROJECT / 'controllers' / 'maze_robot' / 'splits.json').read_text())
OUTCOMES = ['success', 'collided', 'timeout', 'stopped', 'crashed']


def world_file(maze):
    return PROJECT / 'worlds' / f'{maze}.wbt'


def corner_starts_of(maze, count=None):
    """Names of the corner starts (corner01, corner02, ...) stored in the maze's world file
    (made by eval/corner_starts.py). With count: that many, evenly spread over the list."""
    text = world_file(maze).read_text(encoding='utf-8')
    names = re.findall(r'[;"](corner\d+)=', text)
    if count and count < len(names):
        names = [names[round(i * (len(names) - 1) / (count - 1))] if count > 1 else names[0] for i in range(count)]
    return names


def starts_of(maze, starts, corner_count=None):
    """The start names to run in one maze: the word 'corner' stands for the maze's corner starts."""
    names = []
    for start in starts:
        names += corner_starts_of(maze, corner_count) if start == 'corner' else [start]
    return names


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


def condition_of(row):
    """(corruption, severity) of a results row; older batches have no such columns (clean)"""
    corruption = row.get('corruption') or 'clean'
    return corruption, '0' if corruption == 'clean' else str(row.get('severity'))


def run_name(maze, start, walls, corruption, severity):
    return f'{maze}_{start}_{walls}_{corruption}' + ('' if corruption == 'clean' else f'_{severity}')


# ---------- running ----------
def launch_webots(world, env, limit_s, log_path, webots_bin):
    """One headless Webots run. It is killed (with its child processes) after limit_s of real time, or if this script
    is interrupted. Returns (exit code or None if killed, real seconds)."""
    # --stdout --stderr: forward the controller's messages and errors. Webots only delivers them through a pipe (written
    # straight to a file, nothing arrives), so a thread copies the pipe into the log.
    command = [webots_bin, "--mode=fast", "--batch", "--minimize", "--no-rendering", "--stdout", "--stderr",
               str(Path(world).resolve())]
    env = dict(env, PYTHONUNBUFFERED='1')           # so the messages of a killed run are not lost
    start = time.monotonic()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    # its own process group: only this function decides when it gets killed
    process = subprocess.Popen(command, env=env, cwd=str(PROJECT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    copier = threading.Thread(target=_copy_to_file, args=(process.stdout, log_path), daemon=True)
    copier.start()
    try:
        return process.wait(timeout=limit_s), time.monotonic() - start
    except subprocess.TimeoutExpired:
        _kill_tree(process)
        return None, time.monotonic() - start
    except BaseException:                           # Ctrl+C or any other failure: never leave Webots running
        _kill_tree(process)
        raise
    finally:
        copier.join(timeout=15)                     # (a left-over child process must not hang the batch)


def _copy_to_file(pipe, path):
    with open(path, "wb") as log:
        for chunk in iter(lambda: pipe.read1(65536), b""):
            log.write(chunk)
            log.flush()


def _kill_tree(process):
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
    try:
        process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass


def run_batch(out, mazes, walls_list, conditions, starts, max_time, wall_clock_limit, webots_bin, step_logs, jobs,
              corner_count=None):
    runs_csv = out / 'runs.csv'
    crashed_csv = out / 'crashed.csv'
    done = {(r['world'], r['start'], r['walls'], *condition_of(r)) for r in read_csv(runs_csv) + read_csv(crashed_csv)}
    todo = [(m, s, w, c, v) for w in walls_list for c, v in conditions for m in mazes
            for s in starts_of(m, starts, corner_count) if (m, s, w, c, v) not in done]
    print(f'{len(done)} runs already done, {len(todo)} to run, {jobs} Webots at a time. Results: {out}', flush=True)
    (out / 'one_run').mkdir(exist_ok=True)
    lock = threading.Lock()                       # runs finish in any order: one writer at a time for the csv files
    finished = [0]
    started = time.monotonic()

    def one_run(job):
        maze, start, walls, corruption, severity = job
        name = run_name(maze, start, walls, corruption, severity)
        one_csv = out / 'one_run' / f'{name}.csv'      # each Webots writes its own result file
        one_csv.unlink(missing_ok=True)
        env = os.environ.copy()
        for key in ('NAV_COLLECT', 'NAV_VIEW', 'NAV_LOG_DIR'):   # the first two would switch the controller to another mode
            env.pop(key, None)
        env.update(NAV_START=start, NAV_WALLS=walls, NAV_CORRUPTION=corruption, NAV_SEVERITY=severity,
                   NAV_SHOW='0', NAV_BATCH='1', NAV_MAX_TIME=str(max_time), NAV_RESULTS=str(one_csv))
        if step_logs:
            env['NAV_LOG_DIR'] = str(out / 'steps' / name)
        exit_code, took = launch_webots(world_file(maze), env, wall_clock_limit, out / 'logs' / f'{name}.log', webots_bin)
        rows = read_csv(one_csv)
        with lock:
            finished[0] += 1
            hours_left = (time.monotonic() - started) / finished[0] * (len(todo) - finished[0]) / 3600
            label = f'[{finished[0]}/{len(todo)}] {name}'
            if rows:
                write_csv(runs_csv, read_csv(runs_csv) + rows)
                print(f'{label} -> {rows[0]["outcome"]} after {float(rows[0]["sim_time_s"]):.0f} s '
                      f'(took {took:.0f} s, about {hours_left:.1f} h left)', flush=True)
            else:                                       # Webots ended without a result line
                why = 'wall-clock limit' if exit_code is None else f'exit code {exit_code}'
                write_csv(crashed_csv, read_csv(crashed_csv) + [dict(world=maze, start=start, walls=walls,
                          corruption=corruption, severity=severity, outcome='crashed', note=why)])
                print(f'{label} -> CRASHED ({why}), see logs/{name}.log', flush=True)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(one_run, todo))


# ---------- scoring ----------
def score_runs(out):
    """runs.csv + crashed.csv -> list of rows with split, condition, shortest route, SPL and progress"""
    scored = []
    for row in read_csv(out / 'runs.csv'):
        maze = row['world']
        ball = (float(row['ball_x']), float(row['ball_y']))
        route_at_start, route_at_end = route_remaining_m(
            world_file(maze), ball, [float(row['start_x']), float(row['final_x'])],
            [float(row['start_y']), float(row['final_y'])])
        spl = spl_of(row['outcome'], float(row['path_length_m']), route_at_start)
        if row['start'].startswith('corner'):
            spl = ''                                   # corner starts are not on the route the SPL is defined for
        if row['outcome'] == 'success' or route_at_start <= 0:
            progress = 1.0                             # (success = within 10 cm of the ball, counts as all the way)
        else:
            progress = max(0.0, 1.0 - route_at_end / route_at_start)
        corruption, severity = condition_of(row)
        scored.append(dict(row, corruption=corruption, severity=severity, split=split_of(maze),
                           shortest_route_m=round(route_at_start, 3), route_left_m=round(route_at_end, 3),
                           spl=round(spl, 3) if spl != '' else '', progress=round(progress, 3)))
    for row in read_csv(out / 'crashed.csv'):
        corruption, severity = condition_of(row)
        scored.append(dict(world=row['world'], start=row['start'], walls=row['walls'], corruption=corruption,
                           severity=severity, outcome='crashed', split=split_of(row['world']), spl=0.0,
                           progress=0.0, note=row['note']))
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
                spl=mean([float(r['spl']) for r in rows if r['spl'] != '']),
                progress=mean([float(r['progress']) for r in rows]),
                time_to_ball_s=mean([float(r['sim_time_s']) for r in wins], 1),
                path_m=mean([float(r['path_length_m']) for r in wins], 2),
                closest_wall_cm=round(100 * min(float(r['closest_wall_m']) for r in driven), 1) if driven else '')


def markdown_table(rows, columns):
    lines = ['| ' + ' | '.join(columns) + ' |', '|' + '---|' * len(columns)]
    return lines + ['| ' + ' | '.join(str(r.get(c, '')) for c in columns) + ' |' for r in rows]


def summarize(out):
    scored = score_runs(out)
    if not scored:
        print('no runs yet')
        return
    write_csv(out / 'runs_scored.csv', scored)

    def order(condition):
        corruption, severity = condition
        return (corruption != 'clean', CORRUPTIONS.index(corruption) if corruption in CORRUPTIONS else -1, int(severity))
    conditions = sorted({(r['corruption'], r['severity']) for r in scored}, key=order)

    table, per_maze = [], []
    for walls in sorted({r['walls'] for r in scored}):
        for corruption, severity in conditions:
            group = [r for r in scored if r['walls'] == walls and (r['corruption'], r['severity']) == (corruption, severity)]
            for split in ('train', 'val', 'test', 'all'):
                rows = [r for r in group if split == 'all' or r['split'] == split]
                if rows:
                    table.append(dict(walls=walls, corruption=corruption, severity=severity, split=split,
                                      **group_summary(rows)))
            for maze in sorted({r['world'] for r in group}):
                rows = [r for r in group if r['world'] == maze]
                per_maze.append(dict(walls=walls, corruption=corruption, severity=severity, maze=maze,
                                     split=split_of(maze), **group_summary(rows)))
    write_csv(out / 'summary.csv', table + per_maze)

    columns = ['walls', 'corruption', 'severity', 'split', 'runs', 'success', 'collided', 'timeout', 'stopped',
               'crashed', 'success_rate', 'spl', 'progress', 'time_to_ball_s', 'closest_wall_cm']
    lines = ['# Navigator results', '',
             'walls = network: the real method (camera -> wall network). '
             'walls = true: DIAGNOSTIC, perfect wall masks from the simulator.', '',
             '## All mazes', ''] + markdown_table([r for r in table if r['split'] == 'all'], columns)
    lines += ['', '## Test mazes only', ''] + markdown_table([r for r in table if r['split'] == 'test'], columns)

    # success rate as a grid: one row per corruption, one column per severity
    for walls in sorted({r['walls'] for r in scored}):
        severities = sorted({s for c, s in conditions if c != 'clean'}, key=int)
        kinds = [c for c in CORRUPTIONS if any(r['corruption'] == c for r in scored)]
        if not kinds:
            continue
        grid = []
        for kind in ['clean'] + kinds:
            row = {'corruption': kind}
            for severity in (['0'] if kind == 'clean' else severities):
                match = [r for r in table if r['walls'] == walls and r['split'] == 'all'
                         and r['corruption'] == kind and r['severity'] == severity]
                if match:
                    cell = f"{match[0]['success_rate']} ({match[0]['collided']} coll.)"
                    row['clean' if kind == 'clean' else f'severity {severity}'] = cell
            grid.append(row)
        lines += ['', f'## Success rate by corruption and severity (walls = {walls}, all mazes)', '']
        lines += markdown_table(grid, ['corruption', 'clean'] + [f'severity {s}' for s in severities])

    lines += ['', '## Per maze, clean runs', '']
    lines += markdown_table([r for r in per_maze if r['corruption'] == 'clean'],
                            ['maze', 'walls', 'split'] + columns[4:])
    lines += ['', 'stopped: the robot stopped because it believed it was at the ball, but it was not (a wrong '
              'decision). time_to_ball_s: mean over successful runs. closest_wall_cm: closest the robot centre came '
              'to a wall in any run (collision below 4 cm). Per-maze rows of the corrupted runs are in summary.csv.']
    (out / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines[:7 + len([r for r in table if r['split'] == 'all'])]))
    print(f'\nFull tables: {out / "summary.md"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--split', nargs='+', default=['train', 'val', 'test'], choices=['train', 'val', 'test'])
    parser.add_argument('--walls', nargs='+', default=['network', 'true'], choices=['network', 'true'])
    parser.add_argument('--corruptions', nargs='+', default=['clean'],
                        help=f'clean, all, or some of: {" ".join(CORRUPTIONS)} (default clean)')
    parser.add_argument('--severities', nargs='+', default=['1', '3', '5'], choices=['1', '2', '3', '4', '5'],
                        help='severity levels of the corruptions (default 1 3 5)')
    parser.add_argument('--mazes', nargs='+', help='only these mazes, e.g. train_maze_01 test_maze_03')
    parser.add_argument('--starts', nargs='+', default=STARTS,
                        help='canonical swapped start1 start2 start3, corner01 ..., or the word corner = all corner starts of each maze')
    parser.add_argument('--corner-count', type=int,
                        help='with --starts corner: only this many corner starts per maze (evenly spread over its list)')
    parser.add_argument('--max-time', type=float, default=240, help='simulated seconds per run (default 240)')
    parser.add_argument('--wall-clock-limit', type=float, default=1800,
                        help='real seconds before a stuck Webots is killed (default 1800)')
    parser.add_argument('--no-step-logs', action='store_true', help='do not record every step (smaller, faster)')
    parser.add_argument('--jobs', type=int, default=1, help='how many Webots at once (each needs about 450 MB of RAM)')
    parser.add_argument('--webots-bin', default=WEBOTS_BIN_DEFAULT)
    parser.add_argument('--resume', type=Path, help='continue the batch in this folder')
    parser.add_argument('--summary-only', type=Path, help='only (re)write the tables of this batch folder')
    args = parser.parse_args()

    if args.summary_only:
        summarize(args.summary_only)
        return
    kinds = []
    for name in args.corruptions:
        kinds += CORRUPTIONS if name == 'all' else [name]
    for name in kinds:
        if name != 'clean' and name not in CORRUPTIONS:
            parser.error(f'unknown corruption {name!r}')
    conditions = [(k, '0') if k == 'clean' else (k, s) for k in kinds for s in (['0'] if k == 'clean' else args.severities)]
    out = (args.resume or PROJECT / 'eval' / 'results' / time.strftime('nav_%Y-%m-%d_%H%M')).resolve()   # absolute: Webots runs from the controller folder
    (out / 'logs').mkdir(parents=True, exist_ok=True)
    mazes = args.mazes or [m for split in args.split for m in SPLITS[split]]
    run_batch(out, mazes, args.walls, conditions, args.starts, args.max_time, args.wall_clock_limit,
              args.webots_bin, not args.no_step_logs, args.jobs, args.corner_count)
    summarize(out)


if __name__ == '__main__':
    main()
