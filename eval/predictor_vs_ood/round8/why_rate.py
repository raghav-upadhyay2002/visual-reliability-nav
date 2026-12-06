"""Round 8, step 1: why did ours' frozen threshold give 5.5 false warnings per minute in the closed loop, when it was chosen for 1?
Existing runs and the calibration runs only; the SAME frozen threshold and counting everywhere.

  python eval/predictor_vs_ood/round8/why_rate.py      -> why_rate.md

The old recordings and their cached scores are read (only read) from the main folder next to this one.
"""

import json
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r8_common as r8                                   # noqa: E402
import calib_threshold as ct                             # noqa: E402

sys.path.insert(0, r8.dg.PVO)
import alarms as al                                      # noqa: E402

OLD = os.path.join(os.path.dirname(r8.PROJECT), 'visual-reliability-nav', 'eval')
CACHE = os.path.join(OLD, 'predictor', 'cache')
SWEEPS = {False: os.path.join(OLD, 'results', 'nav_corruption_sweep_frozen_2026-10-29_1114'),
          True: os.path.join(OLD, 'results', 'nav_reduced_fov_crop_2026-11-01_1258')}      # key: is it a reduced_fov run?
FIXED = r8.cl.FIXED


def old_runs():
    """every old run as the frozen setup used it: as VALIDATION run of the model that validated on its maze, and (test mazes) as
    TEST run of the model that never saw it; yields (part, corruption, severity, world, pictures)"""
    meta = pd.read_pickle(os.path.join(CACHE, 'old', 'meta.pkl'))
    meta['fold'] = meta.world.map(r8.FOLD_OF)
    states = {}

    def pictures_of(run, m):
        if run not in states:
            folder = os.path.join(SWEEPS[m.corruption.iloc[0] == 'reduced_fov'], 'steps', run)
            states[run] = pd.read_csv(os.path.join(folder, 'steps.csv.gz'), usecols=['state']).state.values
        collision = float((m.time_s + m.t_to_collision).min())
        return pd.DataFrame(dict(step=m.step.values, time_s=m.time_s.values, smoothed=m.smoothed.values, clearance=m.clearance_m.values,
                                 state=states[run][m.step.values], t_collision=collision if math.isfinite(collision) else math.inf))

    for k in range(5):
        z = np.load(os.path.join(CACHE, 'scores', f'main__sig_cc_H3_s0__fold{k}.npz'))
        for part, group in (('val', (k + 1) % 5), ('test', k)):
            m = meta[meta.fold == group].copy()
            assert len(m) == len(z[part])
            m['smoothed'] = al.smooth(z[part], m.row_in_run.values)
            if part == 'test':
                m = m[(m.world == r8.GROUPS[k][0]) & m.corruption.isin(r8.cl.DANGER) & (m.severity == 5) & m.start.isin(FIXED)]
            for run, x in m.groupby('run', sort=False):
                yield part, k, x.corruption.iloc[0], int(x.severity.iloc[0]), pictures_of(run, x)


def main():
    frozen = json.load(open(os.path.join(r8.dg.PVO, 'round5', 'thresholds.json')))['sig_cc_H3']['0']
    rows = {}

    def add(name, pictures, on):
        rows.setdefault(name, []).append(r8.counts(pictures, on))

    names = ['old recordings the threshold was chosen on (validation, every corruption and severity)',
             'same, only the 3 danger corruptions at severity 5',
             'old recordings, test mazes, 3 danger corruptions at severity 5',
             'new runs, train/val mazes, corner starts (round-8 calibration)',
             'round-6 runs without warnings, test mazes, fixed starts',
             'round-6 runs without warnings, test mazes, corner starts',
             'round-6 runs without warnings, test mazes, all starts',
             'round-6 ours, live, with the response']
    for part, k, corruption, severity, p in old_runs():
        on = r8.alarm_of(p, frozen[str(k)])
        if part == 'val':
            add(names[0], p, on)
            if corruption in r8.cl.DANGER and severity == 5:
                add(names[1], p, on)
        else:
            add(names[2], p, on)
    for x in ct.read_runs():
        add(names[3], x['pictures'], r8.alarm_of(x['pictures'], frozen[str(r8.FOLD_OF[x['world']])]))
    offline = pd.read_pickle(os.path.join(r8.PROJECT, 'eval', 'results', 'r7_offline_scores.pkl'))
    for corruption in r8.cl.DANGER:
        for condition in ('none', 'ours'):
            runs = pd.read_csv(os.path.join(r8.cl.OUT, f'{condition}__{corruption}', 'runs_scored.csv'))
            for r in runs[runs.outcome != 'crashed'].itertuples():
                folder = r8.cl.run_folder(condition, corruption, r)
                steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'), usecols=['state', 'sim_time_s', 'true_clearance_m'])
                if condition == 'none':
                    p = r8.with_truth(offline['none'][corruption, r.world, r.start], steps)
                    on = r8.alarm_of(p, frozen[str(r8.FOLD_OF[r.world])])
                    add(names[4 if r.start in FIXED else 5], p, on)
                    add(names[6], p, on)
                else:
                    m = pd.read_csv(os.path.join(folder, 'monitor.csv'))
                    p = r8.with_truth(m[['step', 'time_s', 'smoothed']], steps)
                    on = r8.alarm_of(p, frozen[str(r8.FOLD_OF[r.world])])
                    assert (on[0] == m.alarm.values.astype(bool)).all()           # (the replay is the live alarm)
                    add(names[7], p, on)
    lines = ['# Round 8, step 1: ours\' frozen threshold on different recordings (same counting everywhere)', '',
             'False warning: a warning at the start and every 2 s while the alarm is on, not followed by a collision within 2 s; per run minute.',
             'Near = the true centre-to-wall distance is below 10 cm (evaluation only).', '',
             '| recordings | runs | run min | time driving | time near a wall | false warnings per run min | ... near a wall (per near min) | ... elsewhere | starts per driving min | alarm on |',
             '|' + '---|' * 10]
    for name in names:
        v = r8.rates(rows[name])
        lines.append(f'| {name} | {v["runs"]} | {v["minutes"]:.0f} | {100 * v["driving_share"]:.0f}% | {100 * v["near_share"]:.0f}% | {v["false"]:.2f} | '
                     f'{v["false_near"]:.2f} | {v["false_far"]:.2f} | {v["starts_driving"]:.2f} | {100 * v["on_share"]:.0f}% |')
    lines += ['', '## the new (round-6 / round-8) runs by corruption: false warnings per run min, frozen threshold', '',
              '| recordings | ' + ' | '.join(r8.cl.DANGER) + ' |', '|' + '---|' * 4]
    by = {}
    for x in ct.read_runs():
        by.setdefault(('train/val mazes, corner starts', x['corruption']), []).append(r8.counts(x['pictures'], r8.alarm_of(x['pictures'], frozen[str(r8.FOLD_OF[x['world']])])))
    for corruption in r8.cl.DANGER:
        runs = pd.read_csv(os.path.join(r8.cl.OUT, f'none__{corruption}', 'runs_scored.csv'))
        for r in runs[runs.outcome != 'crashed'].itertuples():
            steps = pd.read_csv(os.path.join(r8.cl.run_folder('none', corruption, r), 'steps.csv.gz'), usecols=['state', 'sim_time_s', 'true_clearance_m'])
            p = r8.with_truth(offline['none'][corruption, r.world, r.start], steps)
            where = 'test mazes, fixed starts' if r.start in FIXED else 'test mazes, corner starts'
            by.setdefault((where, corruption), []).append(r8.counts(p, r8.alarm_of(p, frozen[str(r8.FOLD_OF[r.world])])))
    for where in ('train/val mazes, corner starts', 'test mazes, fixed starts', 'test mazes, corner starts'):
        lines.append(f'| {where} | ' + ' | '.join(f'{r8.rates(by[where, c])["false"]:.2f}' for c in r8.cl.DANGER) + ' |')
    text = '\n'.join(lines)
    open(os.path.join(r8.HERE, 'why_rate.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
