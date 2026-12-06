"""Round 8, step 1: no-warning corner-start runs on the 15 TRAIN/VAL mazes, to choose ours' closed-loop threshold before any
test-maze run. (The earlier pilot and top-up have corner starts on these mazes for reduced_fov only, and with a 60 s limit.)

  python eval/predictor_vs_ood/round8/calib_run.py      -> eval/results/nav_r8_calibration_2026-12-05/

Same corruptions, severity, time limit and corner starts per maze as the test runs. No monitor. An interrupted batch continues.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(HERE, '..', 'round6'))
import closed_loop_run as cl                             # noqa: E402  (round 6: corruptions, time limit, corner starts per maze)

OUT = os.path.join(PROJECT, 'eval', 'results', 'nav_r8_calibration_2026-12-05')
SPLITS = json.load(open(os.path.join(PROJECT, 'controllers', 'new_main', 'splits.json')))
MAZES = sorted(SPLITS['train'] + SPLITS['val'])


def folder_of(corruption):
    return os.path.join(OUT, f'none__{corruption}')


def run_folder(corruption, world, start):
    return os.path.join(folder_of(corruption), 'steps', f'{world}_{start}_network_{corruption}_5')


def main():
    env = dict(os.environ)
    for key in ('NAV_MONITOR', 'NAV_RESPONSE', 'NAV_MONITOR_RATE', 'NAV_MONITOR_SPEED', 'NAV_MONITOR_DURATIONS', 'NAV_MONITOR_SEED'):
        env.pop(key, None)
    for corruption in cl.DANGER:
        print('>> calibration, no warning', corruption, flush=True)
        subprocess.run([sys.executable, os.path.join(PROJECT, 'eval', 'nav_eval.py'), '--resume', folder_of(corruption), '--walls', 'network',
                        '--mazes', *MAZES, '--starts', 'corner', '--corner-count', str(cl.CORNER_COUNT), '--corruptions', corruption,
                        '--severities', '5', '--max-time', str(cl.MAX_TIME), '--jobs', '5'], env=env, cwd=PROJECT, check=True)


if __name__ == '__main__':
    main()
