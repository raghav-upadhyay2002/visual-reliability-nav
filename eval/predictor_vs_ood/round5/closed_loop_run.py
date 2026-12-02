"""Round 5, part B: the closed-loop pilot. Runs Webots (nav_eval.py) for every condition.

  python eval/predictor_vs_ood/round5/closed_loop_run.py stage1     # conditions none, ours, ood
  python eval/predictor_vs_ood/round5/closed_loop_run.py stage2     # random and slow, with the stop rate / speed taken from 'ours'
  python eval/predictor_vs_ood/round5/closed_loop_run.py smoke      # 2 runs of every condition on test_maze_01 (a quick check)

Conditions (controllers/new_main/monitor.py, switched on by NAV_MONITOR):
  none    the navigator alone
  ours    warning = picture + signals predictor (frozen setup)          ood     warning = OOD-KL
  random  warnings at random with the same average stop rate as 'ours' (per corruption)
  slow    no warnings; the whole run at the speed that gives the same total run time as 'ours' (per corruption)
Response to a warning (the same for all): stop 1.0 s, then the navigator drives again.
Test mazes 1-5 (the models of fold k never saw test_maze_0k), the same starts for every condition: the 5 fixed starts (canonical,
swapped, start1-3) and 5 corner starts per maze; corruptions reduced_fov, occlusion, motion_blur at severity 5 (danger) and noise 5
(no-danger check; the 5 fixed starts only). Time limit 90 s. One folder per condition and corruption under eval/results/nav_closed_loop_<date>/.
"""

import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(PROJECT, 'eval', 'results', 'nav_closed_loop_2026-11-29')
MAZES = [f'test_maze_0{k}' for k in range(1, 6)]
FIXED = ['canonical', 'swapped', 'start1', 'start2', 'start3']
DANGER = ['reduced_fov', 'occlusion', 'motion_blur']
CORRUPTIONS = DANGER + ['noise']
MAX_TIME = 90


def run(condition, corruption, extra_env=None, mazes=MAZES, starts=None, corner_count=5):
    folder = os.path.join(OUT, f'{condition}__{corruption}')
    env = dict(os.environ)
    env.pop('NAV_MONITOR', None)
    if condition in ('ours', 'ood', 'random', 'slow'):
        env['NAV_MONITOR'] = condition
    env.update(extra_env or {})
    starts = starts or (FIXED + ['corner'] if corruption in DANGER else FIXED)
    cmd = [sys.executable, os.path.join(PROJECT, 'eval', 'nav_eval.py'), '--resume', folder, '--walls', 'network', '--mazes', *mazes,
           '--starts', *starts, '--corruptions', corruption, '--severities', '5', '--max-time', str(MAX_TIME), '--jobs', '5']
    if 'corner' in starts:
        cmd += ['--corner-count', str(corner_count)]
    print('>>', condition, corruption, extra_env or '', flush=True)
    subprocess.run(cmd, env=env, cwd=PROJECT, check=True)


def load(condition, corruption):
    folder = os.path.join(OUT, f'{condition}__{corruption}')
    runs = pd.read_csv(os.path.join(folder, 'runs_scored.csv'))
    summaries = []
    for r in runs.itertuples():
        path = os.path.join(folder, 'steps', f'{r.world}_{r.start}_{r.walls}_{r.corruption}_{r.severity}', 'monitor_summary.json')
        summaries.append(json.load(open(path)) if os.path.exists(path) else {})
    runs['stops'] = [s.get('stops', 0) for s in summaries]
    runs['stop_time_s'] = [s.get('stop_time_s', 0.0) for s in summaries]
    runs['pictures'] = [s.get('pictures', 0) for s in summaries]
    return runs


def stage2_parameters():
    """stop rate per picture (random) and speed factor (slow) for every corruption, from the 'ours' runs"""
    params = {}
    for c in CORRUPTIONS:
        r = load('ours', c)
        eligible = r.pictures.sum() - 2 * r.stops.sum()           # a stop of 1 s covers about 2 pictures, no new stop starts in them
        params[c] = dict(rate=float(r.stops.sum() / eligible), speed=float(1 - r.stop_time_s.sum() / r.sim_time_s.sum()),
                         stops_per_run=float(r.stops.mean()), runs=len(r))
    json.dump(params, open(os.path.join(OUT, 'stage2_parameters.json'), 'w'), indent=1)
    return params


def main():
    global OUT
    what = sys.argv[1]
    if what == 'smoke':
        OUT += '_smoke'                                    # (never mixed with the real runs)
    os.makedirs(OUT, exist_ok=True)
    if what == 'smoke':
        for condition, extra in [('none', {}), ('ours', {}), ('ood', {}), ('random', dict(NAV_MONITOR_RATE='0.3')), ('slow', dict(NAV_MONITOR_SPEED='0.8'))]:
            run(condition, 'occlusion', extra, mazes=MAZES[:1], starts=['canonical', 'start1'])
    elif what == 'stage1':
        for condition in ('none', 'ours', 'ood'):
            for c in CORRUPTIONS:
                run(condition, c)
    elif what == 'stage2':
        params = stage2_parameters()
        print(json.dumps(params, indent=1))
        for c in CORRUPTIONS:
            run('random', c, dict(NAV_MONITOR_RATE=str(params[c]['rate'])))
            run('slow', c, dict(NAV_MONITOR_SPEED=str(params[c]['speed'])))


if __name__ == '__main__':
    main()
