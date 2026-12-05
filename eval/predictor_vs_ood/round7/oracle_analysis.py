"""Round 7, part 2: ** ORACLE DIAGNOSTIC ** (warnings from the simulator's truth + stop and look) against round 6's no-warning
runs, paired by maze, start and corruption.

  python eval/predictor_vs_ood/round7/oracle_analysis.py      -> oracle_tables.md, oracle_runs.csv
"""

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'round6'))
import closed_loop_run as cl                             # noqa: E402
import closed_loop_analysis as an6                       # noqa: E402
import diagnose as dg                                    # noqa: E402
import oracle_run as orc                                 # noqa: E402


def lead_of(monitor, x):
    """how long the oracle warning had been on without a break at time x (0 = it was off)"""
    before = monitor[monitor.time_s <= x + 1e-9]
    on, t = before.alarm.values, before.time_s.values
    i = len(on) - 1
    if i < 0 or not on[i]:
        return 0.0
    while i > 0 and on[i - 1]:
        i -= 1
    return float(x - t[i])


def read():
    rows, events, identical = [], [], []
    for corruption in cl.DANGER:
        for condition in ('none', 'ORACLE'):
            batch = os.path.join(cl.OUT, f'none__{corruption}') if condition == 'none' else orc.folder_of(corruption)
            for r in pd.read_csv(os.path.join(batch, 'runs_scored.csv')).itertuples():
                if r.outcome == 'crashed':
                    continue
                folder = cl.run_folder('none', corruption, r) if condition == 'none' else orc.run_folder(corruption, r.world, r.start)
                steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'))
                ev = dg.events_of(steps)
                row = dict(condition=condition, corruption=corruption, world=r.world, start=r.start, outcome=r.outcome,
                           run_time_s=r.sim_time_s, progress=r.progress, path_m=r.path_length_m, close_calls=len(ev),
                           any_close_call=int(bool(ev)), success=int(r.outcome == 'success'), collided=int(r.outcome == 'collided'),
                           timeout=int(r.outcome == 'timeout'), looks=0, look_s=0.0, capped_s=0.0, warning_share=math.nan)
                if condition == 'ORACLE':
                    monitor = pd.read_csv(os.path.join(folder, 'monitor.csv'))
                    looks = pd.read_csv(os.path.join(folder, 'looks.csv'))
                    s = json.load(open(os.path.join(folder, 'monitor_summary.json')))
                    row.update(looks=s['stops'], look_s=s['stop_time_s'], capped_s=s['capped_time_s'], warning_share=float(monitor.alarm.mean()))
                    for e in ev:
                        past = looks[looks.start_s <= e['start_s']]
                        s0 = steps[(steps.sim_time_s > e['start_s'] - 2) & (steps.sim_time_s <= e['start_s'])]
                        events.append(dict(corruption=corruption, world=r.world, start=r.start, start_s=e['start_s'], min_cm=e['min_cm'],
                                           collision=e['collision'], warned_for_s=lead_of(monitor, e['start_s']),
                                           since_last_look_start_s=e['start_s'] - past.start_s.max() if len(past) else math.nan,
                                           in_a_look=bool(((looks.start_s <= e['start_s']) & (looks.end_s >= e['start_s'])).any()),
                                           states='; '.join(sorted(set(s0.state)))))
                    # until the first warning the run must be the no-warning run, step for step
                    none = pd.read_csv(os.path.join(cl.run_folder('none', corruption, r), 'steps.csv.gz'), usecols=['true_x', 'true_y'])
                    on = monitor[monitor.alarm == 1]
                    upto = int(on.step.iloc[0]) + 1 if len(on) else len(monitor)
                    upto = min(upto, len(none), len(steps))
                    identical.append(float(np.abs(steps[['true_x', 'true_y']].values[:upto] - none.values[:upto]).max()))
                rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(events), identical


def table(runs):
    lines = ['| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run | time warned |',
             '|' + '---|' * 14]
    for c in ('none', 'ORACLE'):
        r = runs[runs.condition == c]
        warned = f'{100 * r.warning_share.mean():.0f}%' if c == 'ORACLE' else '-'
        lines.append(f'| {"no warning" if c == "none" else "ORACLE (diagnostic)"} | {len(r)} | {r.success.sum()} | {r.collided.sum()} | {r.timeout.sum()} | '
                     f'{100 * (1 - r.collided.mean()):.0f}% | {r.close_calls.sum()} ({r.any_close_call.sum()}) | {r.progress.mean():.2f} | {r.path_m.mean():.2f} | '
                     f'{r.run_time_s.mean():.1f} | {r.looks.sum() / (r.run_time_s.sum() / 60):.2f} | {r.look_s.mean():.1f} | {r.capped_s.mean():.1f} | {warned} |')
    return '\n'.join(lines)


def main():
    runs, events, identical = read()
    runs.to_csv(os.path.join(HERE, 'oracle_runs.csv'), index=False)
    out = ['# Round 7, part 2: ORACLE DIAGNOSTIC (warnings from the simulator truth) against no warning',
           '', f'{(runs.condition == "ORACLE").sum()} oracle runs, {(runs.condition == "none").sum()} no-warning runs of round 6.']
    for title, sub in [('three danger corruptions pooled', runs)] + [(c, runs[runs.corruption == c]) for c in cl.DANGER]:
        out += ['', f'## {title}', table(sub)]
    out += ['', '## paired by start: ORACLE minus no warning, per run: mean [95% over pairs] / [95% over mazes]',
            '| group | metric | difference | pairs with fewer / same / more |', '|---|---|---|---|']
    key = ['world', 'start', 'corruption']
    for group in ['pooled'] + cl.DANGER:
        sub = runs if group == 'pooled' else runs[runs.corruption == group]
        a, b = sub[sub.condition == 'ORACLE'].set_index(key), sub[sub.condition == 'none'].set_index(key)
        for metric in ('close_calls', 'collided', 'success', 'timeout', 'progress', 'path_m', 'run_time_s'):
            d = a[metric] - b.loc[a.index, metric]
            out.append(f'| {group} | {metric} | {an6.paired(sub, "ORACLE", "none", metric)} | {(d < 0).sum()} / {(d == 0).sum()} / {(d > 0).sum()} |')
        out.append(f'| {group} | run_time_s, pairs where both succeed | {an6.paired(sub, "ORACLE", "none", "run_time_s", True)} | |')
    out += ['', f'## check: oracle runs against the no-warning runs up to the first warning: largest position difference '
                f'{100 * max(identical):.3f} cm over {len(identical)} runs']
    out += ['', f'## close calls left in the ORACLE runs: {len(events)}']
    if len(events):
        events.to_csv(os.path.join(HERE, 'oracle_close_calls.csv'), index=False)
        out += [f'- warning already on when it got within 6 cm: {(events.warned_for_s > 0).sum()} of {len(events)}; on for at least 1 s: '
                f'{(events.warned_for_s >= 1).sum()}; median time on {events.warned_for_s.median():.2f} s',
                f'- during a look: {events.in_a_look.sum()}; a look had started in the 5 s before: {(events.since_last_look_start_s <= 5).sum()}',
                '', '| corruption | maze, start | start s | min cm | warning on for s | s since last look started | navigator state in the 2 s before |',
                '|' + '---|' * 7]
        out += [f'| {e.corruption} | {e.world[-2:]} {e.start} | {e.start_s:.1f} | {e.min_cm:.1f}{" collision" if e.collision else ""} | {e.warned_for_s:.2f} | '
                f'{e.since_last_look_start_s:.1f} | {e.states} |' for e in events.itertuples()]
    text = '\n'.join(out)
    open(os.path.join(HERE, 'oracle_tables.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
