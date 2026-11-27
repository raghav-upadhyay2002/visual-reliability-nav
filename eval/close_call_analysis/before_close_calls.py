"""TASK 3: is the danger visible early?

Per picture we measure the bottom-edge error of the network in the CENTRE THIRD of the picture:
the median (true bottom row - network bottom row) over the columns where both masks show wall
(>= 2 rows = the network puts the wall's foot at least 2 rows too high = wall looks farther).

A) Matched comparison.
   case    = a picture taken while the robot is still above 6 cm, with a close call starting within the next 2 s
   control = a picture above 6 cm with NO close call in the next 2 s
   Each case picture is compared with controls from the same corruption, same severity and the same distance
   to the nearest wall (true_clearance_m in 1 cm bins; 30 cm and more is one bin). Same split group only
   (train+val mazes together, test mazes separate).
B) Lead times per close call (seconds before the minimum clearance), looking back at most 10 s:
   (a) how long the centre-third error has been >= 2 rows without a break up to the minimum
   (b) how long ago the navigator's most recent "blocked" period started (see close_calls.py)

Needs the cache from bottom_edge_error.py and close_calls.csv from close_calls.py.
Run:  python before_close_calls.py
Writes: before_close_calls_matched.csv, before_close_calls_events.csv, before_close_calls.png
Uses ground truth (true masks, true_clearance_m): fine here, this is diagnosis of finished runs.
"""

import os
import warnings

import numpy as np
import pandas as pd

import bottom_edge_error as bee
import close_calls
import common

WARN_ROWS = 2            # "danger visible" = centre-third error of at least this many rows
HORIZON_S = 2.0          # a close call within this many seconds = case picture
LOOK_BACK_S = 10.0       # lead times look back at most this far
BIN_CAP_CM = 30


def median_error(error):
    """Median over the columns of every picture (NaN if fewer than 3 columns have wall in both masks)."""
    enough = np.isfinite(error).sum(axis=1) >= 3
    out = np.full(len(error), np.nan)
    out[enough] = np.nanmedian(error[enough], axis=1)
    return out


def picture_errors(rows_net, rows_true):
    """Row error (true bottom row - network bottom row) per picture, as the median over
    the centre third, the two outer thirds together, and all columns."""
    width = rows_net.shape[1]
    error = np.where((rows_net >= 0) & (rows_true >= 0), rows_true - rows_net, np.nan).astype(float)
    centre = np.zeros(width, dtype=bool)
    centre[width // 3: width - width // 3] = True
    return dict(error_centre=median_error(error[:, centre]), error_sides=median_error(error[:, ~centre]),
                error_all=median_error(error))


def pictures_of_run(run):
    """One row per saved picture of the run: time, clearance, error, lowest clearance in the next 2 s."""
    saved_steps, rows_net, rows_true = bee.load_cache(run.run)
    if len(saved_steps) == 0:
        return None
    log = common.read_steps(run.steps_dir, ['step', 'sim_time_s', 'true_clearance_m'])
    time, clearance = log.sim_time_s.to_numpy(), log.true_clearance_m.to_numpy()
    index = np.searchsorted(log.step.to_numpy(), saved_steps)        # position of each saved picture in the log
    ahead_min = np.array([clearance[i:np.searchsorted(time, time[i] + HORIZON_S, side='right')].min() for i in index])
    return pd.DataFrame(dict(run=run.run, split=run.split, corruption=run.corruption, severity=run.severity,
                             step=saved_steps, time_s=time[index], clearance_m=clearance[index],
                             min_clearance_next_2s=ahead_min, **picture_errors(rows_net, rows_true)))


def matched_comparison(pictures, column='error_centre'):
    pictures = pictures[(pictures.clearance_m >= common.CLOSE_CALL_M) & pictures[column].notna()].copy()
    pictures['error'] = pictures[column]
    pictures['case'] = pictures.min_clearance_next_2s < common.CLOSE_CALL_M
    pictures['bin_cm'] = np.minimum((pictures.clearance_m * 100).astype(int), BIN_CAP_CM)
    pictures['group'] = np.where(pictures.split == 'test', 'test', 'train+val')
    pictures['warn'] = pictures.error >= WARN_ROWS
    cell = ['group', 'corruption', 'severity', 'bin_cm']
    controls = pictures[~pictures.case].groupby(cell).agg(control_error=('error', 'mean'),
                                                          control_warn=('warn', 'mean'),
                                                          control_n=('warn', 'size')).reset_index()
    cases = pictures[pictures.case].merge(controls, on=cell, how='left')

    def one_row(group, corruption, part):
        matched = part[part.control_n.notna()]
        return dict(measure=column, group=group, corruption=corruption, case_pictures=len(part), unmatched=len(part) - len(matched),
                    case_events_runs=part.run.nunique(),
                    case_mean_error=matched.error.mean(), control_mean_error=matched.control_error.mean(),
                    case_share_ge2=matched.warn.mean(), control_share_ge2=matched.control_warn.mean(),
                    controls_used=int(matched.control_n.sum()))

    rows = [one_row(g, c, part) for (g, c), part in cases.groupby(['group', 'corruption'])]
    rows += [one_row(g, 'ALL', part) for g, part in cases.groupby('group')]
    return pd.DataFrame(rows)


def stretch_start(times, flags, end_time):
    """Time at which the unbroken run of True flags that ends at the last picture (time <= end_time) began.
    NaN if the last flag is False (no warning at the minimum)."""
    keep = times <= end_time
    times, flags = times[keep], flags[keep]
    if len(times) == 0 or not flags[-1]:
        return np.nan
    i = len(flags) - 1
    while i > 0 and flags[i - 1]:
        i -= 1
    return times[i]


def blocked_lead(steps, t_min):
    """Seconds before t_min at which the most recent 'blocked' period (blocked steps < 1 s apart) started.
    NaN if the navigator was not blocked in the 10 s before t_min."""
    t = steps.sim_time_s.to_numpy()
    blocked = close_calls.blocked_steps(steps)
    in_window = (t >= t_min - LOOK_BACK_S) & (t <= t_min)
    times_blocked = t[in_window & blocked]
    if len(times_blocked) == 0:
        return np.nan
    start = times_blocked[-1]
    for x in times_blocked[::-1][1:]:
        if start - x < 1.0:
            start = x
        else:
            break
    return t_min - start


def lead_times(events, pictures_all, steps_dir_of):
    """Per close call: lead time (s before the minimum) of the error warning (a) and of 'blocked' (b)."""
    by_run = {run: p.sort_values('time_s') for run, p in pictures_all.groupby('run')}
    rows = []
    for ev in events.itertuples():
        t_min = ev.time_of_min_s
        lead_a, capped = np.nan, False
        pics = by_run.get(ev.run)
        if pics is not None:
            w = pics[(pics.time_s >= t_min - LOOK_BACK_S) & (pics.time_s <= t_min)]
            if len(w):
                start = stretch_start(w.time_s.to_numpy(), (w.error_centre >= WARN_ROWS).to_numpy(), t_min)
                lead_a = t_min - start
                capped = bool(np.isfinite(start) and start == w.time_s.min() and w.time_s.min() <= t_min - LOOK_BACK_S + 0.6)
        steps = common.read_steps(steps_dir_of[ev.run], ['sim_time_s', 'state', 'wall_ahead_m'])
        rows.append(dict(run=ev.run, split=ev.split, corruption=ev.corruption, severity=ev.severity,
                         collided=ev.collided, time_of_min_s=t_min, min_clearance_m=ev.min_clearance_m,
                         error_warning_lead_s=lead_a, error_warning_since_window_start=capped,
                         blocked_lead_s=blocked_lead(steps, t_min)))
    return pd.DataFrame(rows)


def lead_summary(part):
    a, b = part.error_warning_lead_s, part.blocked_lead_s
    return pd.Series(dict(events=len(part),
                          error_warning_any=int(a.notna().sum()),
                          error_warning_ge1s=int((a >= 1).sum()),
                          median_error_lead_s=a.median(),
                          error_since_window_start=int(part.error_warning_since_window_start.sum()),
                          blocked_any=int(b.notna().sum()),
                          blocked_ge1s=int((b >= 1).sum()),
                          median_blocked_lead_s=b.median(),
                          error_earlier_than_blocked=int((a > b).sum()),
                          error_but_never_blocked=int((a.notna() & b.isna()).sum())))


def make_plot(leads):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    bins = np.arange(0, LOOK_BACK_S + 1.01, 1)
    panels = ((axes[0], 'error_warning_lead_s', f'(a) centre-third error >= {WARN_ROWS} rows'),
              (axes[1], 'blocked_lead_s', '(b) navigator blocked'))
    for ax, column, title in panels:
        values = leads[column].dropna()
        ax.hist(values, bins=bins, color='tab:blue')
        ax.set_title(f'{title}\n(no warning in {len(leads) - len(values)} of {len(leads)} close calls)', fontsize=9)
        ax.set_xlabel('seconds before the minimum clearance (10 = at least 10)')
        ax.grid(alpha=0.3)
    axes[0].set_ylabel('close calls')
    fig.tight_layout()
    fig.savefig(os.path.join(common.HERE, 'before_close_calls.png'), dpi=130)


def main():
    warnings.filterwarnings('ignore', message='Mean of empty slice')     # (a median of nothing = NaN, as intended)
    runs = common.load_runs()
    steps_dir_of = dict(zip(runs.run, runs.steps_dir))
    events = pd.read_csv(os.path.join(common.HERE, 'close_calls.csv'))

    print('reading the pictures of all runs ...')
    parts = [pictures_of_run(r) for r in runs.itertuples()]
    pictures_all = pd.concat([p for p in parts if p is not None], ignore_index=True)
    print(f'{len(pictures_all)} pictures, {int(pictures_all.error_centre.notna().sum())} with a usable centre-third error')

    matched = pd.concat([matched_comparison(pictures_all, c) for c in ('error_centre', 'error_sides', 'error_all')])
    matched.to_csv(os.path.join(common.HERE, 'before_close_calls_matched.csv'), index=False, float_format='%.3f')
    print('\nA) case pictures (2 s before a close call) vs matched control pictures')
    print(matched.round(3).to_string(index=False))

    leads = lead_times(events, pictures_all, steps_dir_of)
    leads.to_csv(os.path.join(common.HERE, 'before_close_calls_events.csv'), index=False, float_format='%.3f')
    leads['group'] = np.where(leads.split == 'test', 'test', 'train+val')
    print('\nB) lead times (seconds before the minimum), by corruption')
    print(leads.groupby('corruption').apply(lead_summary, include_groups=False).round(2).to_string())
    print('\nB) by group')
    print(leads.groupby('group').apply(lead_summary, include_groups=False).round(2).to_string())
    print('\nB) collisions only')
    print(lead_summary(leads[leads.collided]).round(2).to_string())
    print('\nB) all close calls')
    print(lead_summary(leads).round(2).to_string())
    make_plot(leads)


if __name__ == '__main__':
    main()
