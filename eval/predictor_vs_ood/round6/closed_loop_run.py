"""Round 6, part 3: the closed-loop check with the "stop and look" response (controllers/new_main/monitor.py, NAV_RESPONSE=look).

  python eval/predictor_vs_ood/round6/closed_loop_run.py all        # stage1 (none, ours, ood), then stage2 (random, slow)
  python eval/predictor_vs_ood/round6/closed_loop_run.py stage1 | stage2

Same test mazes, starts and corruptions as round 5; time limit 120 s.
  random  warnings with ours' onset probability (per picture with no warning on) and lengths drawn from ours' warning lengths,
          per corruption; the same response
  slow    no warnings; the whole run with all wheel speeds multiplied by 1 - (time ours lost to looks and the speed cap) / run time
A batch that was interrupted continues where it stopped.
"""

import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(PROJECT, 'eval', 'results', 'nav_closed_loop2_2026-12-04')
MAZES = [f'test_maze_0{k}' for k in range(1, 6)]
FIXED = ['canonical', 'swapped', 'start1', 'start2', 'start3']
DANGER = ['reduced_fov', 'occlusion', 'motion_blur']
CORRUPTIONS = DANGER + ['noise']
MAX_TIME = 120
CORNER_COUNT = 5


def run(condition, corruption, extra_env=None):
    folder = os.path.join(OUT, f'{condition}__{corruption}')
    env = dict(os.environ)
    for key in ('NAV_MONITOR', 'NAV_RESPONSE', 'NAV_MONITOR_RATE', 'NAV_MONITOR_SPEED', 'NAV_MONITOR_DURATIONS', 'NAV_MONITOR_SEED'):
        env.pop(key, None)
    if condition != 'none':
        env.update(NAV_MONITOR=condition, NAV_RESPONSE='look')
    env.update(extra_env or {})
    starts = FIXED + ['corner'] if corruption in DANGER else FIXED
    cmd = [sys.executable, os.path.join(PROJECT, 'eval', 'nav_eval.py'), '--resume', folder, '--walls', 'network', '--mazes', *MAZES,
           '--starts', *starts, '--corruptions', corruption, '--severities', '5', '--max-time', str(MAX_TIME), '--jobs', '5']
    if 'corner' in starts:
        cmd += ['--corner-count', str(CORNER_COUNT)]
    print('>>', condition, corruption, flush=True)
    subprocess.run(cmd, env=env, cwd=PROJECT, check=True)


def run_folder(condition, corruption, r):
    return os.path.join(OUT, f'{condition}__{corruption}', 'steps', f'{r.world}_{r.start}_network_{corruption}_5')


def ours_parameters():
    """for every corruption: random's onset probability and warning lengths, and slow's speed factor, from the 'ours' runs"""
    params = {}
    for c in CORRUPTIONS:
        runs = pd.read_csv(os.path.join(OUT, f'ours__{c}', 'runs_scored.csv'))
        runs = runs[runs.outcome != 'crashed']
        onsets, eligible, lengths, lost, total, looks = 0, 0, [], 0.0, 0.0, 0
        for r in runs.itertuples():
            folder = run_folder('ours', c, r)
            alarm = pd.read_csv(os.path.join(folder, 'monitor.csv')).alarm.values.astype(int)
            before = np.concatenate([[0], alarm[:-1]])
            onsets += int(((alarm == 1) & (before == 0)).sum())
            eligible += int((before == 0).sum())
            edges = np.flatnonzero(np.diff(np.concatenate([[0], alarm, [0]])))
            lengths += (edges[1::2] - edges[::2]).tolist()
            summary = json.load(open(os.path.join(folder, 'monitor_summary.json')))
            lost += summary['lost_time_s']
            looks += summary['stops']
            total += r.sim_time_s
        params[c] = dict(runs=len(runs), onsets=onsets, rate=onsets / max(eligible, 1), durations=lengths or [1],
                         speed=1 - lost / total, looks_per_run=looks / len(runs))
    with open(os.path.join(OUT, 'stage2_parameters.json'), 'w') as f:
        json.dump(params, f)
    return params


def main():
    what = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    if what in ('stage1', 'all'):
        for condition in ('none', 'ours', 'ood'):
            for c in CORRUPTIONS:
                run(condition, c)
    if what in ('stage2', 'all'):
        params = ours_parameters()
        for c in CORRUPTIONS:
            print(c, {k: v for k, v in params[c].items() if k != 'durations'}, flush=True)
        for c in CORRUPTIONS:
            run('random', c, dict(NAV_MONITOR_RATE=str(params[c]['rate']), NAV_MONITOR_DURATIONS=','.join(map(str, params[c]['durations']))))
            run('slow', c, dict(NAV_MONITOR_SPEED=str(params[c]['speed'])))


if __name__ == '__main__':
    main()
