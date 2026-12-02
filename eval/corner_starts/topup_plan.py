"""Size of the top-up sweep under the rule of 2026-11-28 (nothing is run).   python eval/corner_starts/topup_plan.py

Rule: >= 40 close-call events per danger corruption over all 20 mazes (old sweeps + new), severities 4-5.
Start type per corruption: old-style or corner, whichever gave more close calls per SIMULATED hour in the existing data.
Time limit 120 s for defocus_blur, 60 s otherwise. Old events/hours are counted within that limit (a run cut at the limit
would not have shown later events). Runs are spread equally over the 20 mazes (and over severity 4 and 5).
Writes topup_plan.csv.
"""

import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PROJECT, 'eval', 'close_call_analysis'))
import common                                # noqa: E402

TARGET, MARGIN, MAZES, SEVERITIES = 40, 1.25, 20, 2
LIMIT = {'reduced_fov': 60, 'occlusion': 60, 'motion_blur': 60, 'defocus_blur': 120}
SPEED = 2.4                                   # simulated hours per wall-clock hour (pilot, 5 Webots at a time); old sweeps: 1.9-3.8
PILOT = os.path.join(PROJECT, 'eval', 'results', 'nav_corner_pilot_2026-11-27')
PILOT_EVENTS = os.path.join(HERE, 'pilot_analysis', 'close_calls.csv')


def main():
    runs = common.load_runs()
    events = pd.read_csv(os.path.join(PROJECT, 'eval', 'close_call_analysis', 'close_calls.csv'))
    pilot_runs = pd.read_csv(os.path.join(PILOT, 'runs_scored.csv'))
    pilot_events = pd.read_csv(PILOT_EVENTS)
    rows = []
    for c, limit in LIMIT.items():
        r = runs[(runs.corruption == c) & runs.severity.isin([4, 5])]
        e = events[(events.corruption == c) & events.severity.isin([4, 5])]
        e_in = e[e.event_start_s <= limit]
        hours = np.minimum(r.sim_time_s, limit).sum() / 3600
        old = dict(per_hour=len(e_in) / hours, per_run=len(e_in) / len(r), mean_t=np.minimum(r.sim_time_s, limit).mean(), events=len(e_in), runs=len(r))
        corner = None
        p = pilot_runs[pilot_runs.corruption == c]
        if len(p):
            pe = pilot_events[pilot_events.corruption == c]
            corner = dict(per_hour=len(pe) / (p.sim_time_s.sum() / 3600), per_run=len(pe) / len(p), mean_t=p.sim_time_s.mean(), events=len(pe), runs=len(p))
        use, best = ('corner', corner) if corner and corner['per_hour'] > old['per_hour'] else ('old-style (random start)', old)
        have = len(e)
        need = max(0, TARGET - have)
        n_runs = math.ceil(need * MARGIN / best['per_run']) if need else 0
        per_maze_sev = math.ceil(n_runs / (MAZES * SEVERITIES)) if n_runs else 0
        n_runs = per_maze_sev * MAZES * SEVERITIES
        k = best['events']
        lo_rate = stats.chi2.ppf(0.1, 2 * k) / 2 / best['runs'] if k else 0.0
        hi_rate = stats.chi2.ppf(0.9, 2 * k + 2) / 2 / best['runs']
        sim_h = n_runs * best['mean_t'] / 3600
        rows.append(dict(corruption=c, limit_s=limit, old_events_sev45=have, need_new=need, start_type=use,
                         old_per_hour=round(old['per_hour'], 2), corner_per_hour=round(corner['per_hour'], 2) if corner else np.nan,
                         events_per_run=round(best['per_run'], 3), events_behind_rate=k, runs_per_maze_and_severity=per_maze_sev, runs=n_runs,
                         mean_sim_s=round(best['mean_t'], 1), sim_hours=round(sim_h, 1), wall_hours=round(sim_h / SPEED, 1),
                         runs_if_rate_high=math.ceil(need * MARGIN / hi_rate) if need else 0, runs_if_rate_low=math.ceil(need * MARGIN / lo_rate) if need and lo_rate else np.nan))
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(HERE, 'topup_plan.csv'), index=False)
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 30)
    print(table.T.to_string())
    print(f'\nrule as written: {table.runs.sum()} runs, {table.sim_hours.sum():.1f} simulated hours, {table.sim_hours.sum() / SPEED:.1f} wall-clock hours at {SPEED} '
          f'(range {table.sim_hours.sum() / 3.8:.1f} to {table.sim_hours.sum() / 1.9:.1f})')
    rest = table[table.corruption != 'defocus_blur']
    print(f'without defocus_blur: {rest.runs.sum()} runs, {rest.sim_hours.sum():.1f} simulated hours, {rest.sim_hours.sum() / SPEED:.1f} wall-clock hours')


if __name__ == '__main__':
    main()
