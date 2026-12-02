"""Step 5: the closed loop. The robot stops for 1 s when a monitor warns (controllers/maze_robot/monitor.py).

    python eval/predictor/closed_loop.py stage1      runs conditions none, ours, ood        (Webots, hours)
    python eval/predictor/closed_loop.py stage2      runs random and slow, with the stop rate / speed taken from 'ours'
    python eval/predictor/closed_loop.py analyze     -> results/closed_loop_tables.md, results/closed_loop_runs.csv
    python eval/predictor/closed_loop.py smoke       2 runs of every condition on one maze, then `analyze smoke`

Conditions:
    none    the navigator alone
    ours    warning = picture + signals predictor (frozen setup)          ood     warning = OOD-KL
    random  warnings at random with the same average stop rate as 'ours' (per corruption)
    slow    no warnings; the whole run at the speed that gives the same total run time as 'ours' (per corruption)
Test mazes 1-5 (the models of fold k never saw test_maze_0k), the same starts for every condition: the 5 fixed starts
and 5 corner starts per maze; reduced_fov, occlusion, motion_blur at severity 5 (danger) and noise 5 (no-danger check,
fixed starts only). Time limit 90 s.

Runs that crashed (Webots ended without a result) have no step log; the analysis leaves them out and says how many.
"""

import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c                           # noqa: E402

MAZES = [f'test_maze_0{k}' for k in range(1, 6)]
FIXED = ['canonical', 'swapped', 'start1', 'start2', 'start3']
DANGER = ['reduced_fov', 'occlusion', 'motion_blur']
CORRUPTIONS = DANGER + ['noise']
CONDITIONS = ['none', 'random', 'ood', 'ours', 'slow']
NAMES = {'none': 'No warning', 'random': 'Random warnings (same stop rate as ours)', 'ood': 'OOD-KL warnings',
         'ours': 'Ours (picture + signals)', 'slow': 'Always slow (same run time as ours)'}
MAX_TIME = 90
N_BOOT = 2000


def folder_of(root, condition, corruption):
    return os.path.join(root, f'{condition}__{corruption}')


# ---------- running ----------
def run(root, condition, corruption, extra_env=None, mazes=MAZES, starts=None, corner_count=5):
    env = dict(os.environ)
    env.pop('NAV_MONITOR', None)
    if condition != 'none':
        env['NAV_MONITOR'] = condition
    env.update(extra_env or {})
    starts = starts or (FIXED + ['corner'] if corruption in DANGER else FIXED)
    command = [sys.executable, os.path.join(c.PROJECT, 'eval', 'nav_eval.py'), '--resume', folder_of(root, condition, corruption),
               '--walls', 'network', '--mazes', *mazes, '--starts', *starts, '--corruptions', corruption, '--severities', '5',
               '--max-time', str(MAX_TIME), '--jobs', '5']
    if 'corner' in starts:
        command += ['--corner-count', str(corner_count)]
    print('>>', condition, corruption, extra_env or '', flush=True)
    subprocess.run(command, env=env, cwd=c.PROJECT, check=True)


def load(root, condition, corruption):
    """the scored runs of one condition and corruption, with the monitor's stop counts; crashed runs included"""
    folder = folder_of(root, condition, corruption)
    runs = pd.read_csv(os.path.join(folder, 'runs_scored.csv'))
    runs['steps_dir'] = [os.path.join(folder, 'steps', f'{r.world}_{r.start}_{r.walls}_{r.corruption}_{r.severity}')
                         for r in runs.itertuples()]
    summaries = []
    for steps_dir in runs.steps_dir:
        path = os.path.join(steps_dir, 'monitor_summary.json')
        if os.path.exists(path):
            with open(path) as f:
                summaries.append(json.load(f))
        else:
            summaries.append({})
    runs['stops'] = [s.get('stops', 0) for s in summaries]
    runs['stop_time_s'] = [s.get('stop_time_s', 0.0) for s in summaries]
    runs['pictures'] = [s.get('pictures', 0) for s in summaries]
    return runs


def stage2_parameters(root):
    """stop rate per picture (random) and speed factor (slow) for every corruption, from the 'ours' runs"""
    params = {}
    for corruption in CORRUPTIONS:
        r = load(root, 'ours', corruption)
        r = r[r.outcome != 'crashed']
        eligible = r.pictures.sum() - 2 * r.stops.sum()         # a stop of 1 s covers about 2 pictures, no new stop in them
        params[corruption] = dict(rate=float(r.stops.sum() / eligible), speed=float(1 - r.stop_time_s.sum() / r.sim_time_s.sum()),
                                  stops_per_run=float(r.stops.mean()), runs=len(r))
    with open(os.path.join(root, 'stage2_parameters.json'), 'w') as f:
        json.dump(params, f, indent=1)
    return params


# ---------- analysis ----------
def run_table(root):
    """one row per finished run, with its number of close-call events; (table, number of crashed runs left out)"""
    parts, crashed = [], 0
    for condition in CONDITIONS:
        for corruption in CORRUPTIONS:
            if not os.path.exists(os.path.join(folder_of(root, condition, corruption), 'runs_scored.csv')):
                continue
            r = load(root, condition, corruption)
            crashed += int((r.outcome == 'crashed').sum())
            r = r[r.outcome != 'crashed'].copy()
            events = []
            for steps_dir in r.steps_dir:
                steps = c.read_steps(steps_dir, ['sim_time_s', 'true_clearance_m'])
                events.append(len(c.close_call_events(steps.sim_time_s.values, steps.true_clearance_m.values)))
            r['close_calls'] = events
            r['condition'] = condition
            parts.append(r.drop(columns='steps_dir'))
    runs = pd.concat(parts, ignore_index=True)
    runs['collided_run'] = (runs.outcome == 'collided').astype(int)
    runs['success_run'] = (runs.outcome == 'success').astype(int)
    runs['timeout_run'] = (runs.outcome == 'timeout').astype(int)
    runs['any_close_call'] = (runs.close_calls > 0).astype(int)
    runs['group'] = np.where(runs.corruption == 'noise', 'noise (no danger)', 'danger corruptions')
    return runs, crashed


def markdown(table):
    table = table.reset_index()
    lines = ['| ' + ' | '.join(str(k) for k in table.columns) + ' |', '|' + '---|' * len(table.columns)]
    return '\n'.join(lines + ['| ' + ' | '.join(str(v) for v in row) + ' |' for row in table.itertuples(index=False)])


def summary(runs, by):
    t = runs.groupby(by).agg(runs=('world', 'size'), close_calls=('close_calls', 'sum'), runs_with_close_call=('any_close_call', 'sum'),
                             collisions=('collided_run', 'sum'), successes=('success_run', 'sum'), timeouts=('timeout_run', 'sum'),
                             run_time_s=('sim_time_s', 'mean'), progress=('progress', 'mean'), path_m=('path_length_m', 'mean'),
                             stops_per_run=('stops', 'mean'), stopped_s_per_run=('stop_time_s', 'mean'))
    t['close_calls_per_run'] = t.close_calls / t.runs
    return t


def paired(runs, a, b, group_filter, metric):
    """mean of metric(a) - metric(b) over the (maze, start, corruption) pairs, and a bootstrap interval over pairs"""
    key = ['world', 'start', 'corruption']
    ra = runs[(runs.condition == a) & group_filter(runs)].set_index(key)[metric]
    rb = runs[(runs.condition == b) & group_filter(runs)].set_index(key)[metric]
    both = ra.index.intersection(rb.index)
    d = (ra[both] - rb[both]).values
    if len(d) == 0:
        return None
    draws = np.random.default_rng(3).integers(0, len(d), size=(N_BOOT, len(d)))
    lo, hi = np.percentile(d[draws].mean(axis=1), [2.5, 97.5])
    return dict(n=len(d), diff=d.mean(), lo=lo, hi=hi)


def analyze(root, suffix=''):
    runs, crashed = run_table(root)
    os.makedirs(c.OUT, exist_ok=True)
    runs.to_csv(os.path.join(c.OUT, f'closed_loop_runs{suffix}.csv'), index=False)
    out = [f'{len(runs)} finished runs; {crashed} crashed runs left out (their pairs are missing below).', '']
    for label, group in [('danger corruptions pooled (reduced_fov 5, occlusion 5, motion_blur 5)', 'danger corruptions'),
                         ('noise 5 (no-danger check)', 'noise (no danger)')]:
        sub = runs[runs.group == group]
        if sub.empty:
            continue
        t = summary(sub, 'condition').reindex([k for k in CONDITIONS if k in set(sub.condition)])
        t.insert(0, 'name', [NAMES[k] for k in t.index])
        out += [f'## {label}', '', markdown(t.round(3)), '']
    out += ['## danger corruptions, per corruption', '', markdown(summary(runs[runs.group == 'danger corruptions'], ['corruption', 'condition']).round(3)), '']
    rows = ['| comparison (A minus B) | group | metric | mean difference per run [95% over pairs] | pairs |', '|---|---|---|---|---|']
    groups = [('danger', lambda r: r.group == 'danger corruptions'), ('noise', lambda r: r.group == 'noise (no danger)')]
    groups += [(k, lambda r, k=k: r.corruption == k) for k in DANGER]
    for a, b in [('ours', 'none'), ('ours', 'random'), ('ours', 'ood'), ('ours', 'slow'), ('ood', 'none'), ('random', 'none'), ('slow', 'none')]:
        for label, group_filter in groups:
            for metric in ['close_calls', 'collided_run', 'success_run', 'sim_time_s', 'stops']:
                d = paired(runs, a, b, group_filter, metric)
                if d:
                    rows.append(f"| {a} - {b} | {label} | {metric} | {d['diff']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}] | {d['n']} |")
    out += ['## paired differences (same maze, start and corruption)', '', '\n'.join(rows), '']
    text = '\n'.join(out)
    with open(os.path.join(c.OUT, f'closed_loop_tables{suffix}.md'), 'w', encoding='utf-8') as f:
        f.write(text)
    print(text)


def main(args):
    what = args[0] if args else ''
    if what == 'analyze':
        smoke = args[1:] == ['smoke']
        analyze(c.CLOSED_LOOP + ('_smoke' if smoke else ''), '_smoke' if smoke else '')
        return
    if what not in ('stage1', 'stage2', 'smoke'):
        raise SystemExit(__doc__)
    root = c.CLOSED_LOOP + ('_smoke' if what == 'smoke' else '')        # (a smoke test never mixes with the real runs)
    os.makedirs(root, exist_ok=True)
    if what == 'smoke':
        for condition, extra in [('none', {}), ('ours', {}), ('ood', {}), ('random', dict(NAV_MONITOR_RATE='0.3')),
                                 ('slow', dict(NAV_MONITOR_SPEED='0.8'))]:
            run(root, condition, 'occlusion', extra, mazes=MAZES[:1], starts=['canonical', 'start1'])
    elif what == 'stage1':
        for condition in ('none', 'ours', 'ood'):
            for corruption in CORRUPTIONS:
                run(root, condition, corruption)
    else:
        params = stage2_parameters(root)
        print(json.dumps(params, indent=1))
        for corruption in CORRUPTIONS:
            run(root, 'random', corruption, dict(NAV_MONITOR_RATE=str(params[corruption]['rate'])))
            run(root, 'slow', corruption, dict(NAV_MONITOR_SPEED=str(params[corruption]['speed'])))


if __name__ == '__main__':
    main(sys.argv[1:])
