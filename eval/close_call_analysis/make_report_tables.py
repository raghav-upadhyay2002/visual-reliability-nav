"""Prints the markdown tables used in REPORT.md, straight from the csv files the other scripts wrote.
(Run the other scripts first.)   Run:  python make_report_tables.py > tables.md
"""

import os

import numpy as np
import pandas as pd

import common

H = common.HERE


def fmt(x, digits=1, pct=False):
    if pd.isna(x):
        return '-'
    return f'{100 * x:.0f}%' if pct else f'{x:.{digits}f}'


def pair(a, b, **kw):
    """'train+val / test'"""
    return f'{fmt(a, **kw)} / {fmt(b, **kw)}'


def task1_table():
    t = pd.read_csv(os.path.join(H, 'bottom_edge_error.csv'))
    print('### Task 1 (each cell: train+val mazes / test mazes)\n')
    print('| corruption | sev | median row error | columns >= 1 row too high | columns >= 1 row too low | median dist. error, walls < 20 cm | median dist. error, walls < 50 cm |')
    print('|---|---|---|---|---|---|---|')
    rows = [('clean', 0)] + [(c, s) for c in common.CORRUPTIONS for s in (3, 5)]
    for c, s in rows:
        a = t[(t.corruption == c) & (t.severity == s) & (t.split_group == 'train+val')].iloc[0]
        b = t[(t.corruption == c) & (t.severity == s) & (t.split_group == 'test')].iloc[0]
        print(f'| {c} | {s} | {pair(a.median_row_error, b.median_row_error, digits=0)} | '
              f'{pair(a.share_ge1_row_too_high, b.share_ge1_row_too_high, pct=True)} | '
              f'{pair(a.share_ge1_row_too_low, b.share_ge1_row_too_low, pct=True)} | '
              f'{pair(a.median_dist_err_cm_under20, b.median_dist_err_cm_under20)} cm | '
              f'{pair(a.median_dist_err_cm_under50, b.median_dist_err_cm_under50)} cm |')


def counts_tables():
    c = pd.read_csv(os.path.join(H, 'close_call_counts.csv'))
    c['group'] = np.where(c.split == 'test', 'test', 'train+val')

    def table(by, order):
        g = c.groupby(by + ['group'])[['runs', 'collisions', 'close_call_events', 'runs_with_close_call']].sum()
        print('| ' + ' | '.join(by) + ' | runs (tv / test) | collisions | close-call events | runs with a close call |')
        print('|' + '---|' * (len(by) + 4))
        for key in order:
            key = key if isinstance(key, tuple) else (key,)
            a = g.loc[key + ('train+val',)] if key + ('train+val',) in g.index else None
            b = g.loc[key + ('test',)] if key + ('test',) in g.index else None
            def get(col):
                return f'{int(a[col]) if a is not None else 0} / {int(b[col]) if b is not None else 0}'
            print(f'| {" | ".join(str(k) for k in key)} | {get("runs")} | {get("collisions")} | {get("close_call_events")} | {get("runs_with_close_call")} |')
        tot = c.groupby('group')[['runs', 'collisions', 'close_call_events', 'runs_with_close_call']].sum()
        print('| **all** ' + '| ' * (len(by) - 1) + '| ' + ' | '.join(
            f'{int(tot.loc["train+val", col])} / {int(tot.loc["test", col])}'
            for col in ['runs', 'collisions', 'close_call_events', 'runs_with_close_call']) + ' |')

    print('\n### Task 2: per corruption (each cell: train+val / test)\n')
    table(['corruption'], ['clean'] + common.CORRUPTIONS)
    print('\n### Task 2: per severity (clean = 0)\n')
    table(['severity'], [0, 1, 2, 3, 4, 5])
    print('\n### Task 2: leave-one-corruption-out folds (close-call events of the held-out corruption on the test mazes)\n')
    f = pd.read_csv(os.path.join(H, 'close_call_folds.csv'))
    print('| held-out corruption | test runs | close-call events | runs with one | collision events | short of 30 by |')
    print('|---|---|---|---|---|---|')
    for r in f.itertuples():
        print(f'| {r.held_out} | {r.test_runs} | {r.test_close_call_events} | {r.test_runs_with_close_call} | {r.test_collision_events} | {r.short_by} |')


def task3_tables():
    m = pd.read_csv(os.path.join(H, 'before_close_calls_matched.csv'))
    print('\n### Task 3A: pictures in the 2 s before a close call vs matched controls (centre third of the picture)\n')
    print('| group | corruption | case pictures | close-call runs | mean row error: case / control | share >= 2 rows: case / control |')
    print('|---|---|---|---|---|---|')
    m = m[m.measure == 'error_centre']
    for r in m.itertuples():
        print(f'| {r.group} | {r.corruption} | {r.case_pictures} | {r.case_events_runs} | '
              f'{r.case_mean_error:.2f} / {r.control_mean_error:.2f} | {100 * r.case_share_ge2:.0f}% / {100 * r.control_share_ge2:.0f}% |')
    print('\nSame comparison with other columns (ALL corruptions pooled):\n')
    m2 = pd.read_csv(os.path.join(H, 'before_close_calls_matched.csv'))
    m2 = m2[m2.corruption == 'ALL']
    print('| measure | group | case pictures | share >= 2 rows: case / control | mean row error: case / control |')
    print('|---|---|---|---|---|')
    for r in m2.itertuples():
        print(f'| {r.measure} | {r.group} | {r.case_pictures} | {100 * r.case_share_ge2:.0f}% / {100 * r.control_share_ge2:.0f}% | '
              f'{r.case_mean_error:.2f} / {r.control_mean_error:.2f} |')

    e = pd.read_csv(os.path.join(H, 'before_close_calls_events.csv'))
    e['group'] = np.where(e.split == 'test', 'test', 'train+val')
    print('\n### Task 3B: lead times per close call (seconds before the minimum clearance)\n')
    print('| | close calls | error warning at all | error warning >= 1 s early | median lead (s) | navigator blocked at all | blocked >= 1 s early | median lead (s) | error warning came before blocked |')
    print('|---|---|---|---|---|---|---|---|---|')
    def row(name, part):
        a, b = part.error_warning_lead_s, part.blocked_lead_s
        print(f'| {name} | {len(part)} | {int(a.notna().sum())} | {int((a >= 1).sum())} | {fmt(a.median())} | '
              f'{int(b.notna().sum())} | {int((b >= 1).sum())} | {fmt(b.median())} | {int((a > b).sum())} |')
    for c in common.CORRUPTIONS + ['clean']:
        row(c, e[e.corruption == c])
    row('**all close calls**', e)
    row('collisions only', e[e.collided])
    row('test mazes', e[e.group == 'test'])


if __name__ == '__main__':
    task1_table()
    counts_tables()
    task3_tables()
