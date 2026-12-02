"""Round 5, part B: tables of the closed-loop pilot.   python eval/predictor_vs_ood/round5/closed_loop_analysis.py [smoke]

Per condition (and corruption): runs, close calls (events below 6 cm, collisions included) per run, runs with a close call,
collisions, successes, timeouts, mean run time (simulated seconds, all runs), stops per run, stopped time. Paired differences
(same maze, same start, same corruption) with a 95% bootstrap over the pairs (2,000 draws). Simulator truth (clearance) is used for
scoring only. Writes closed_loop_tables.md and closed_loop_runs.csv.
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import closed_loop_run as cl                 # noqa: E402
import r5_common as r5                       # noqa: E402

cc = r5.pv.cc
CONDITIONS = ['none', 'random', 'ood', 'ours', 'slow']
NAME = {'none': 'No warning', 'random': 'Random warnings (same stop rate as ours)', 'ood': 'OOD-KL warnings', 'ours': 'Ours (picture + signals)',
        'slow': 'Always slow (same run time as ours)'}
N_BOOT = 2000


def md(df):
    """dataframe -> markdown table (no extra packages)"""
    df = df.reset_index()
    lines = ['| ' + ' | '.join(str(c) for c in df.columns) + ' |', '|' + '---|' * len(df.columns)]
    return '\n'.join(lines +['| ' + ' | '.join(str(v) for v in row) + ' |' for row in df.itertuples(index=False)])


def run_table():
    parts = []
    for condition in CONDITIONS:
        for c in cl.CORRUPTIONS:
            if not os.path.exists(os.path.join(cl.OUT, f'{condition}__{c}', 'runs_scored.csv')):
                continue
            r = cl.load(condition, c)
            events = []
            for x in r.itertuples():
                steps = pd.read_csv(os.path.join(cl.OUT, f'{condition}__{c}', 'steps', f'{x.world}_{x.start}_{x.walls}_{x.corruption}_{x.severity}', 'steps.csv.gz'),
                                    usecols=['sim_time_s', 'true_clearance_m'])
                events.append(len(cc.close_call_events(steps.sim_time_s.values, steps.true_clearance_m.values)))
            r['close_calls'] = events
            r['condition'] = condition
            parts.append(r)
    runs = pd.concat(parts, ignore_index=True)
    runs['collided_run'] = (runs.outcome == 'collided').astype(int)
    runs['success_run'] = (runs.outcome == 'success').astype(int)
    runs['timeout_run'] = (runs.outcome == 'timeout').astype(int)
    runs['any_close_call'] = (runs.close_calls > 0).astype(int)
    runs['group'] = np.where(runs.corruption == 'noise', 'noise (no danger)', 'danger corruptions')
    return runs


def summary(runs, by):
    g = runs.groupby(by)
    t = g.agg(runs=('world', 'size'), close_calls=('close_calls', 'sum'), runs_with_close_call=('any_close_call', 'sum'),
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


def fmt(d, scale=1.0, digits=2):
    return 'n/a' if d is None else f"{scale * d['diff']:+.{digits}f} [{scale * d['lo']:+.{digits}f}, {scale * d['hi']:+.{digits}f}]"


def main():
    if 'smoke' in sys.argv[1:]:
        cl.OUT += '_smoke'
    runs = run_table()
    runs.to_csv(os.path.join(r5.HERE, 'closed_loop_runs.csv'), index=False)
    out = []
    for label, filt in [('danger corruptions pooled (reduced_fov 5, occlusion 5, motion_blur 5)', lambda r: r.group == 'danger corruptions'),
                        ('noise 5 (no-danger check)', lambda r: r.group == 'noise (no danger)')]:
        sub = runs[filt(runs)]
        t = summary(sub, 'condition').reindex([c for c in CONDITIONS if c in set(sub.condition)])
        t.insert(0, 'name', [NAME[c] for c in t.index])
        out += [f'## {label}', md(t.round(3)), '']
    t = summary(runs[runs.group == 'danger corruptions'], ['corruption', 'condition'])
    out += ['## danger corruptions, per corruption', md(t.round(3)), '']
    rows = ['| comparison (A minus B) | group | metric | mean difference per run [95% over pairs] | pairs |', '|---|---|---|---|---|']
    for a, b in [('ours', 'none'), ('ours', 'random'), ('ours', 'ood'), ('ours', 'slow'), ('ood', 'none'), ('random', 'none'), ('slow', 'none')]:
        for label, filt in [('danger', lambda r: r.group == 'danger corruptions'), ('noise', lambda r: r.group == 'noise (no danger)')] + \
                           [(c, (lambda c: lambda r: r.corruption == c)(c)) for c in cl.DANGER]:
            for metric in ['close_calls', 'collided_run', 'success_run', 'sim_time_s', 'stops']:
                d = paired(runs, a, b, filt, metric)
                if d:
                    rows.append(f'| {a} - {b} | {label} | {metric} | {fmt(d)} | {d["n"]} |')
    out += ['## paired differences (same maze, start and corruption)', '\n'.join(rows), '']
    text = '\n'.join(out)
    open(os.path.join(r5.HERE, 'closed_loop_tables.md' if 'smoke' not in sys.argv[1:] else 'closed_loop_tables_smoke.md'), 'w', encoding='utf-8').write(text)
    print(text)


if __name__ == '__main__':
    main()
