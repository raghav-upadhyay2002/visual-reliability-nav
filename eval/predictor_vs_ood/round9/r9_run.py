"""Round 9, Part B: ours and the rule-based intervention at three thresholds, and random warnings matched to ours at the middle one,
all with the round-8 response (stop and look: a turn in place whenever the warning is on and there was no look in the last 3 s;
40% speed cap while the warning is on), on the 150 test-maze starts of rounds 6-8 (reduced_fov, occlusion, motion_blur, severity 5,
120 s).

  python eval/predictor_vs_ood/round9/r9_run.py check          # 2 single runs first
  python eval/predictor_vs_ood/round9/r9_run.py all            # middle thresholds of ours and the rule, random, then the other thresholds
  python eval/predictor_vs_ood/round9/r9_run.py random S       # random again with both rates multiplied by S

Conditions: ours_{0.75,1.5,3}, rule_{0.75,1.5,3} (thresholds_closed_loop.json, chosen in CHOICES.md), random (matched to ours_1.5).
No warning = round 6, ORACLE (diagnostic) = round 7, OOD-KL = round 8. An interrupted batch continues where it stopped.
"""

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'round8'))
import r8_run                                            # noqa: E402

cl = r8_run.cl
PROJECT = r8_run.PROJECT
OUT = os.path.join(PROJECT, 'eval', 'results', 'nav_closed_loop4_2026-12-06')
CHECK = os.path.join(PROJECT, 'eval', 'results', 'r9_check')
THRESHOLDS = os.path.join(HERE, 'thresholds_closed_loop.json')
RATES = ['1.5', '0.75', '3.0']
sys.path.insert(0, os.path.join(PROJECT, 'controllers', 'new_main'))
from monitor import DRIVING                              # noqa: E402


def folder_of(name, corruption, out=OUT):
    return os.path.join(out, f'{name}__{corruption}')


def run_folder(name, corruption, world, start, out=OUT):
    return os.path.join(folder_of(name, corruption, out), 'steps', f'{world}_{start}_network_{corruption}_5')


def run(name, kind, corruption, extra_env, mazes=cl.MAZES, starts=cl.FIXED + ['corner'], out=OUT, jobs=5):
    env = dict(os.environ)
    for key in ('NAV_MONITOR', 'NAV_RESPONSE', 'NAV_MONITOR_RATE', 'NAV_MONITOR_RATE_IDLE', 'NAV_MONITOR_SPEED', 'NAV_MONITOR_DURATIONS',
                'NAV_MONITOR_SEED', 'NAV_MONITOR_THRESHOLDS', 'NAV_R9_METHOD', 'NAV_R9_LABEL', 'NAV_R9_RATE'):
        env.pop(key, None)
    env.update(NAV_MONITOR=kind, NAV_RESPONSE='repeat')
    env.update(extra_env)
    import subprocess
    cmd = [sys.executable, os.path.join(PROJECT, 'eval', 'nav_eval.py'), '--resume', folder_of(name, corruption, out), '--walls', 'network',
           '--mazes', *mazes, '--starts', *starts, '--corruptions', corruption, '--severities', '5', '--max-time', str(cl.MAX_TIME),
           '--jobs', str(jobs)]
    if 'corner' in starts:
        cmd += ['--corner-count', str(cl.CORNER_COUNT)]
    print('>>', name, corruption, flush=True)
    subprocess.run(cmd, env=env, cwd=PROJECT, check=True)


def method_env(label, rate):
    method = json.load(open(THRESHOLDS))[label]['method']
    return dict(NAV_MONITOR_THRESHOLDS=THRESHOLDS, NAV_R9_METHOD=method, NAV_R9_LABEL=label, NAV_R9_RATE=rate)


def random_parameters(scale=1.0, name='random'):
    """for every corruption random's onset probabilities and warning lengths, from the ours_1.5 runs (as round 8)"""
    params = {}
    for c in cl.DANGER:
        runs = pd.read_csv(os.path.join(folder_of('ours_1.5', c), 'runs_scored.csv'))
        onsets, eligible, lengths = np.zeros(2), np.zeros(2), []              # [not driving, driving]
        for r in runs[runs.outcome != 'crashed'].itertuples():
            m = pd.read_csv(os.path.join(run_folder('ours_1.5', c, r.world, r.start), 'monitor.csv'))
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
    if what == 'check':
        for label in ('ours', 'rule'):
            run(f'{label}_1.5', 'r9', 'reduced_fov', method_env(label, '1.5'), ['test_maze_03'], ['swapped'], CHECK, 1)
            run(f'{label}_1.5', 'r9', 'motion_blur', method_env(label, '1.5'), ['test_maze_02'], ['canonical'], CHECK, 1)
    elif what == 'all':
        os.makedirs(OUT, exist_ok=True)
        for label in ('ours', 'rule'):
            for c in cl.DANGER:
                run(f'{label}_1.5', 'r9', c, method_env(label, '1.5'))
        run_random()
        for rate in RATES[1:]:
            for label in ('ours', 'rule'):
                for c in cl.DANGER:
                    run(f'{label}_{rate}', 'r9', c, method_env(label, rate))
    elif what == 'random':
        scale = float(sys.argv[2])
        run_random(scale, f'random_x{scale:g}')
    else:
        raise SystemExit('use: check | all | random SCALE')


if __name__ == '__main__':
    main()
