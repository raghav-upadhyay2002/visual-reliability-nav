"""Pilot analysis: how many close calls do corner starts give, compared with the old sweeps?
(Run after the three scripts of eval/close_call_analysis have processed the pilot, see PILOT_REPORT.md.)

Prints the numbers used in PILOT_REPORT.md and writes pilot_summary.csv.
Run:  python eval/corner_starts/pilot_analysis.py
Uses ground truth (clearances, positions) for labelling and evaluation only.
"""

import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
PILOT = os.path.join(PROJECT, 'eval', 'results', 'nav_corner_pilot_2026-11-27')
PILOT_OUT = os.path.join(HERE, 'pilot_analysis')
OLD_OUT = os.path.join(PROJECT, 'eval', 'close_call_analysis')
sys.path.insert(0, os.path.join(PROJECT, 'eval', 'close_call_analysis'))
import maze_corners as mc                       # noqa: E402  (this folder)

GO_THRESHOLD = 0.1          # close calls per run needed to go on (sweep_plan.md)
PLAN_RATE = {'reduced_fov': 0.186, 'motion_blur': 0.117, 'occlusion': 0.143, 'defocus_blur': 0.071}   # sweep_plan.md, per hotspot pass
SEVERITIES_OLD = (4, 5)


def poisson_interval(k, n, level=0.8):
    """exact Poisson interval for k events in n runs, as rates per run"""
    a = (1 - level) / 2
    low = stats.chi2.ppf(a, 2 * k) / 2 if k > 0 else 0.0
    high = stats.chi2.ppf(1 - a, 2 * k + 2) / 2
    return low / n, high / n


def group_label(split):
    return 'test' if split == 'test' else 'train'


def main():
    runs = pd.read_csv(os.path.join(PILOT, 'runs_scored.csv'))
    events = pd.read_csv(os.path.join(PILOT_OUT, 'close_calls.csv'))
    runs['group'] = runs.split.map(group_label)
    events['group'] = events.split.map(group_label)
    runs['events'] = runs.apply(lambda r: int(((events.world == r.world) & (events.start == r.start)
                                               & (events.corruption == r.corruption)).sum()), axis=1)
    runs['has_close_call'] = runs.events > 0
    runs['collided_run'] = runs.outcome == 'collided'

    print(f'pilot: {len(runs)} runs, outcomes {runs.outcome.value_counts().to_dict()}, '
          f'close-call events {int(runs.events.sum())} in {int(runs.has_close_call.sum())} runs, '
          f'collisions {int(runs.collided_run.sum())}')

    # ---- old per-run rates for the same conditions ----
    old_runs = pd.read_csv(os.path.join(OLD_OUT, 'close_call_counts.csv'))
    old_all = old_runs[old_runs.severity == 5].groupby('corruption')[['runs', 'close_call_events']].sum()
    old_hi = old_runs[old_runs.severity.isin(SEVERITIES_OLD)].groupby('corruption')[['runs', 'close_call_events']].sum()
    old_test = old_runs[(old_runs.severity == 5) & (old_runs.split == 'test')].groupby('corruption')[['runs', 'close_call_events']].sum()

    rows = []
    for corruption in ['motion_blur', 'reduced_fov', 'noise']:
        for label, part in [('all', runs[runs.corruption == corruption]),
                            ('test', runs[(runs.corruption == corruption) & (runs.group == 'test')]),
                            ('train', runs[(runs.corruption == corruption) & (runs.group == 'train')])]:
            if len(part) == 0:
                continue
            k, n = int(part.events.sum()), len(part)
            low, high = poisson_interval(k, n)
            rows.append(dict(corruption=corruption, mazes=label, runs=n, events=k, runs_with_close_call=int(part.has_close_call.sum()),
                             collisions=int(part.collided_run.sum()), events_per_run=k / n, ci80_low=low, ci80_high=high,
                             success=int((part.outcome == 'success').sum()), timeout=int((part.outcome == 'timeout').sum()),
                             mean_sim_time_s=part.sim_time_s.mean(),
                             old_rate_sev5_all_mazes=(old_all.close_call_events / old_all.runs).get(corruption, np.nan),
                             old_rate_sev5_test=(old_test.close_call_events / old_test.runs).get(corruption, np.nan),
                             old_rate_sev4_5=(old_hi.close_call_events / old_hi.runs).get(corruption, np.nan),
                             plan_rate=PLAN_RATE.get(corruption, np.nan)))
    summary = pd.DataFrame(rows)
    summary.to_csv(os.path.join(HERE, 'pilot_summary.csv'), index=False, float_format='%.4f')
    pd.set_option('display.width', 250)
    print('\nclose calls per run (80% interval from the Poisson count):')
    print(summary.round(3).to_string(index=False))

    # ---- same mazes and conditions in the OLD sweeps (5 old starts) for a like-for-like comparison ----
    old_events = pd.read_csv(os.path.join(OLD_OUT, 'close_calls.csv'))
    old_runs_all = pd.concat([pd.read_csv(os.path.join(PROJECT, 'eval', 'results', d, 'runs_scored.csv')).assign(sweep=d)
                              for d in ['nav_corruption_sweep_frozen_2026-10-29_1114', 'nav_reduced_fov_crop_2026-11-01_1258']])
    old_runs_all = old_runs_all[~((old_runs_all.sweep.str.startswith('nav_corruption')) & (old_runs_all.corruption == 'reduced_fov'))]
    pilot_mazes = sorted(runs.world.unique())
    print(f'\nsame {len(pilot_mazes)} mazes, severity 5, OLD starts (5 per maze):')
    for corruption in ['motion_blur', 'reduced_fov']:
        o = old_runs_all[(old_runs_all.corruption == corruption) & (old_runs_all.severity == 5) & old_runs_all.world.isin(pilot_mazes)]
        k = int(((old_events.corruption == corruption) & (old_events.severity == 5) & old_events.world.isin(pilot_mazes)).sum())
        p = runs[runs.corruption == corruption]
        print(f'  {corruption}: old {k} events in {len(o)} runs = {k / len(o):.3f} per run, mean sim time {o.sim_time_s.mean():.0f} s; '
              f'pilot {int(p.events.sum())} events in {len(p)} runs = {p.events.sum() / len(p):.3f} per run, mean sim time {p.sim_time_s.mean():.0f} s')
        print(f'      per simulated hour: old {k / (o.sim_time_s.sum() / 3600):.1f}, pilot {p.events.sum() / (p.sim_time_s.sum() / 3600):.1f}')

    # ---- which start variants produce close calls ----
    starts = pd.read_csv(os.path.join(HERE, 'corner_starts.csv')).rename(columns={'maze': 'world', 'name': 'start'})
    both = runs[runs.corruption.isin(['motion_blur', 'reduced_fov'])].merge(starts[['world', 'start', 's', 'heading_offset', 'sideways', 'kind', 'start_clearance']],
                                                                           on=['world', 'start'], how='left')
    print('\nclose calls per run by variant (motion_blur + reduced_fov, severity 5):')
    for column in ['s', 'heading_offset', 'kind']:
        t = both.groupby(column).agg(runs=('events', 'size'), events=('events', 'sum'))
        t['per_run'] = (t.events / t.runs).round(3)
        print(t.to_string()); print()

    # ---- where do the close calls happen? ----
    mazes = {m: mc.Maze(m) for m in pilot_mazes}
    near = []
    for e in events.itertuples():
        pts = [(c['x'], c['y']) for c in mazes[e.world].inside_corners()]
        near.append(min(math.hypot(e.x_at_min - x, e.y_at_min - y) for x, y in pts))
    events['dist_to_inside_corner_m'] = near
    print(f'close-call events within 25 cm of an inside corner: {int((events.dist_to_inside_corner_m < 0.25).sum())} of {len(events)}; '
          f'median distance {events.dist_to_inside_corner_m.median() * 100:.0f} cm')
    print(f'time of the minimum: median {events.time_of_min_s.median():.1f} s, max {events.time_of_min_s.max():.1f} s')

    # ---- cost of a run (for the sweep size) ----
    runs['finished'] = pd.to_datetime(runs.finished_at)
    hours = (runs.finished.max() - runs.finished.min()).total_seconds() / 3600
    print(f'\ncost: {len(runs)} runs = {runs.sim_time_s.sum() / 3600:.2f} simulated hours in about {hours:.2f} wall-clock hours '
          f'(first to last finished_at; 5 Webots at a time) = {runs.sim_time_s.sum() / 3600 / hours:.1f} simulated hours per hour')
    print('mean sim time per run by corruption:', runs.groupby('corruption').sim_time_s.mean().round(1).to_dict())
    print('outcomes by corruption:', pd.crosstab(runs.corruption, runs.outcome).to_dict('index'))
    pic = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(PILOT, 'steps')) for f in fs)
    print(f'size of the step logs and pictures: {pic / 1e6:.0f} MB for {runs.sim_time_s.sum() / 3600:.2f} simulated hours '
          f'= {pic / 1e6 / (runs.sim_time_s.sum() / 3600):.0f} MB per simulated hour')
    events.to_csv(os.path.join(PILOT_OUT, 'close_calls_with_corner_distance.csv'), index=False, float_format='%.4f')


if __name__ == '__main__':
    main()
