"""Round 7, part 2: ** ORACLE DIAGNOSTIC ** - the "stop and look" response with warnings read from the SIMULATOR'S TRUTH
(controllers/new_main/monitor.py, NAV_MONITOR=oracle). It is an upper bound for the response, not a method.

  python eval/predictor_vs_ood/round7/oracle_run.py check     # 3 single runs first
  python eval/predictor_vs_ood/round7/oracle_run.py all       # the sweep: round-6 test mazes, starts, corruptions, 120 s

The no-warning runs it is compared with are round 6's (they repeat exactly). An interrupted batch continues where it stopped.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(HERE, '..', 'round6'))
import closed_loop_run as cl                             # noqa: E402  (round 6: mazes, starts, time limit)

OUT = os.path.join(PROJECT, 'eval', 'results', 'nav_ORACLE_DIAGNOSTIC_2026-12-05')
CHECK = os.path.join(PROJECT, 'eval', 'results', 'r7_check')


def folder_of(corruption, out=OUT):
    return os.path.join(out, f'ORACLE_DIAGNOSTIC__{corruption}')


def run_folder(corruption, world, start, out=OUT):
    return os.path.join(folder_of(corruption, out), 'steps', f'{world}_{start}_network_{corruption}_5')


def run(corruption, mazes, starts, out, jobs=5):
    env = dict(os.environ)
    for key in ('NAV_MONITOR_RATE', 'NAV_MONITOR_SPEED', 'NAV_MONITOR_DURATIONS', 'NAV_MONITOR_SEED'):
        env.pop(key, None)
    env.update(NAV_MONITOR='oracle', NAV_RESPONSE='look')
    cmd = [sys.executable, os.path.join(PROJECT, 'eval', 'nav_eval.py'), '--resume', folder_of(corruption, out), '--walls', 'network',
           '--mazes', *mazes, '--starts', *starts, '--corruptions', corruption, '--severities', '5', '--max-time', str(cl.MAX_TIME),
           '--jobs', str(jobs)]
    if 'corner' in starts:
        cmd += ['--corner-count', str(cl.CORNER_COUNT)]
    print('>> ORACLE DIAGNOSTIC', corruption, flush=True)
    subprocess.run(cmd, env=env, cwd=PROJECT, check=True)


def main():
    what = sys.argv[1]
    if what == 'check':                                  # runs in which round 6 saw close calls without warnings
        run('reduced_fov', ['test_maze_03'], ['swapped'], CHECK, 1)
        run('motion_blur', ['test_maze_02'], ['canonical'], CHECK, 1)
        run('occlusion', ['test_maze_02'], ['start3'], CHECK, 1)
    elif what == 'all':
        for corruption in cl.DANGER:
            run(corruption, cl.MAZES, cl.FIXED + ['corner'], OUT)
    else:
        raise SystemExit('use: check | all')


if __name__ == '__main__':
    main()
