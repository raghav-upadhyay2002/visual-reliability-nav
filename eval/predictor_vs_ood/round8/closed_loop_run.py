"""Round 8, step 2: every warning method with the round-7 response (a look whenever the warning is on and there was none in the
last 3 s; 40% speed cap while it is on), on the 150 test-maze starts of rounds 6-7, 120 s.

  python eval/predictor_vs_ood/round8/closed_loop_run.py check     # 2 single runs first
  python eval/predictor_vs_ood/round8/closed_loop_run.py all       # ours, then OOD-KL (occlusion only), then random
  python eval/predictor_vs_ood/round8/closed_loop_run.py random S  # random again with both rates multiplied by S

  ours     picture + signals, seed 0, the closed-loop threshold of step 1 (thresholds_closed_loop.json)
  ood      OOD-KL with its frozen threshold; occlusion only (it never warned on reduced_fov and motion_blur in round 6, so
           there its runs are the no-warning runs)
  random   per corruption, from the 'ours' runs of this round: onset probability per picture while the navigator is driving and
           while it is not, and warning lengths drawn from ours' warning lengths
No warning = round 6, ORACLE (diagnostic) = round 7. An interrupted batch continues where it stopped.
"""

import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(HERE, '..', 'round6'))
sys.path.insert(0, os.path.join(PROJECT, 'controllers', 'new_main'))
import closed_loop_run as cl                             # noqa: E402  (round 6: mazes, starts, time limit)
from monitor import DRIVING                              # noqa: E402

OUT = os.path.join(PROJECT, 'eval', 'results', 'nav_closed_loop3_2026-12-05')
CHECK = os.path.join(PROJECT, 'eval', 'results', 'r8_check')
THRESHOLDS = os.path.join(HERE, 'thresholds_closed_loop.json')


def folder_of(name, corruption, out=OUT):
    return os.path.join(out, f'{name}__{corruption}')


def run_folder(name, corruption, world, start, out=OUT):
    return os.path.join(folder_of(name, corruption, out), 'steps', f'{world}_{start}_network_{corruption}_5')


def run(name, kind, corruption, extra_env, mazes=cl.MAZES, starts=cl.FIXED + ['corner'], out=OUT, jobs=5):
    env = dict(os.environ)
    for key in ('NAV_MONITOR', 'NAV_RESPONSE', 'NAV_MONITOR_RATE', 'NAV_MONITOR_RATE_IDLE', 'NAV_MONITOR_SPEED', 'NAV_MONITOR_DURATIONS',
                'NAV_MONITOR_SEED', 'NAV_MONITOR_THRESHOLDS'):
        env.pop(key, None)
    env.update(NAV_MONITOR=kind, NAV_RESPONSE='repeat')
    env.update(extra_env)
    cmd = [sys.executable, os.path.join(PROJECT, 'eval', 'nav_eval.py'), '--resume', folder_of(name, corruption, out), '--walls', 'network',
           '--mazes', *mazes, '--starts', *starts, '--corruptions', corruption, '--severities', '5', '--max-time', str(cl.MAX_TIME),
           '--jobs', str(jobs)]
    if 'corner' in starts:
        cmd += ['--corner-count', str(cl.CORNER_COUNT)]
    print('>>', name, corruption, flush=True)
    subprocess.run(cmd, env=env, cwd=PROJECT, check=True)


def random_parameters(scale=1.0, name='random'):
    """for every corruption random's onset probabilities and warning lengths, from the 'ours' runs"""
    params = {}
    for c in cl.DANGER:
        runs = pd.read_csv(os.path.join(folder_of('ours', c), 'runs_scored.csv'))
        onsets, eligible, lengths = np.zeros(2), np.zeros(2), []              # [not driving, driving]
        for r in runs[runs.outcome != 'crashed'].itertuples():
            m = pd.read_csv(os.path.join(run_folder('ours', c, r.world, r.start), 'monitor.csv'))
            alarm = m.alarm.values.astype(int)
            off_before = np.concatenate([[0], alarm[:-1]]) == 0
            driving = np.isin(m.state.values, DRIVING)
            for d in (0, 1):
                eligible[d] += int((off_before & (driving == d)).sum())
                onsets[d] += int((off_before & (alarm == 1) & (driving == d)).sum())
            edges = np.flatnonzero(np.diff(np.concatenate([[0], alarm, [0]])))
            lengths += (edges[1::2] - edges[::2]).tolist()
        rate = np.minimum(scale * onsets / np.maximum(eligible, 1), 1.0)
        params[c] = dict(rate=float(rate[1]), rate_idle=float(rate[0]), onsets=onsets.tolist(), eligible=eligible.tolist(),
                         durations=lengths or [1], scale=scale)
    with open(os.path.join(OUT, f'{name}_parameters.json'), 'w') as f:
        json.dump(params, f)
    return params


def run_random(scale=1.0, name='random'):
    params = random_parameters(scale, name)
    for c in cl.DANGER:
        p = params[c]
        print(c, {k: v for k, v in p.items() if k != 'durations'}, flush=True)
        run(name, 'random', c, dict(NAV_MONITOR_RATE=str(p['rate']), NAV_MONITOR_RATE_IDLE=str(p['rate_idle']),
                                    NAV_MONITOR_DURATIONS=','.join(map(str, p['durations']))))


def main():
    what = sys.argv[1]
    ours = dict(NAV_MONITOR_THRESHOLDS=THRESHOLDS)
    if what == 'check':
        run('ours', 'ours', 'reduced_fov', ours, ['test_maze_03'], ['swapped'], CHECK, 1)
        run('ours', 'ours', 'motion_blur', ours, ['test_maze_02'], ['canonical'], CHECK, 1)
    elif what == 'all':
        os.makedirs(OUT, exist_ok=True)
        for c in cl.DANGER:
            run('ours', 'ours', c, ours)
        run('ood', 'ood', 'occlusion', {})
        run_random()
    elif what == 'random':
        scale = float(sys.argv[2])
        run_random(scale, f'random_x{scale:g}')
    else:
        raise SystemExit('use: check | all | random SCALE')


if __name__ == '__main__':
    main()
