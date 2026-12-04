"""Round 6, part 3: tables of the closed-loop check with the stop-and-look response.

  python eval/predictor_vs_ood/round6/closed_loop_analysis.py      -> closed_loop_tables.md, closed_loop_runs.csv

Per condition: runs, success, collided, timeout (and crashed, left out of everything else), close calls (events below 6 cm,
collisions included), progress, path, run time, looks, time looking and time capped. Paired differences (same maze, start and
corruption) with 95% bootstrap intervals over the pairs and over the 5 mazes (4,000 draws). Checks: do the random and
always-slower controls match ours, do the new no-warning runs repeat the round-5 ones, what did the looks add to the map,
where was each method's warning on, and were ours' close calls warned in time.
Simulator truth (clearance) is used for scoring only.
"""

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import closed_loop_run as cl                             # noqa: E402
import diagnose as dg                                    # noqa: E402

CONDITIONS = ['none', 'random', 'ood', 'ours', 'slow']
N_BOOT = 4000


def run_table():
    rows, looks, crashed = [], [], []
    for condition in CONDITIONS:
        for corruption in cl.CORRUPTIONS:
            runs = pd.read_csv(os.path.join(cl.OUT, f'{condition}__{corruption}', 'runs_scored.csv'))
            for r in runs.itertuples():
                folder = cl.run_folder(condition, corruption, r)
                path = os.path.join(folder, 'steps.csv.gz')
                if r.outcome == 'crashed' or not os.path.exists(path) or os.path.getsize(path) < 100:
                    crashed.append(dict(condition=condition, corruption=corruption, world=r.world, start=r.start))
                    continue
                steps = pd.read_csv(path)
                events = dg.events_of(steps)
                row = dict(condition=condition, corruption=corruption, world=r.world, start=r.start, outcome=r.outcome,
                           run_time_s=r.sim_time_s, progress=r.progress, path_m=r.path_length_m, final_ball_dist_m=r.final_ball_dist_m,
                           close_calls=len(events), any_close_call=int(bool(events)), success=int(r.outcome == 'success'),
                           collided=int(r.outcome == 'collided'), timeout=int(r.outcome == 'timeout'),
                           looks=0, look_s=0.0, capped_s=0.0, lost_s=0.0, alarm_share=math.nan, warned_close_calls=0,
                           close_calls_after_look=0)
                summary = os.path.join(folder, 'monitor_summary.json')
                if os.path.exists(summary):
                    s = json.load(open(summary))
                    row.update(looks=s.get('stops', 0), look_s=s.get('stop_time_s', 0.0), capped_s=s.get('capped_time_s', 0.0),
                               lost_s=s.get('lost_time_s', 0.0))
                    if condition in ('ours', 'ood', 'random'):
                        monitor = pd.read_csv(os.path.join(folder, 'monitor.csv'))
                        row['alarm_share'] = float(monitor.alarm.mean())
                        row['warned_close_calls'] = sum(dg.warned(monitor, e['start_s'])[0] for e in events)
                        one = pd.read_csv(os.path.join(folder, 'looks.csv'))
                        row['close_calls_after_look'] = sum(bool(((one.start_s >= e['start_s'] - 5) & (one.start_s < e['start_s'])).any()) for e in events)
                        looks += [dict(condition=condition, corruption=corruption, world=r.world, start=r.start, **x._asdict()) for x in one.itertuples(index=False)]
                rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(looks), pd.DataFrame(crashed)


def table(runs):
    lines = ['| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run | looking s | capped s |',
             '|' + '---|' * 13]
    for c in CONDITIONS:
        r = runs[runs.condition == c]
        if len(r):
            lines.append(f'| {c} | {len(r)} | {r.success.sum()} | {r.collided.sum()} | {r.timeout.sum()} | {100 * (1 - r.collided.mean()):.0f}% | '
                         f'{r.close_calls.sum()} ({r.any_close_call.sum()}) | {r.progress.mean():.2f} | {r.path_m.mean():.2f} | {r.run_time_s.mean():.1f} | '
                         f'{r.looks.mean():.2f} | {r.look_s.mean():.1f} | {r.capped_s.mean():.1f} |')
    return '\n'.join(lines)


def paired(runs, a, b, metric, both_succeed=False):
    key = ['world', 'start', 'corruption']
    x, y = runs[runs.condition == a].set_index(key), runs[runs.condition == b].set_index(key)
    both = x.index.intersection(y.index)
    if both_succeed:
        both = both[(x.success[both] == 1).values & (y.success[both] == 1).values]
    if len(both) == 0:
        return 'n/a'
    d = (x[metric][both] - y[metric][both]).values.astype(float)
    maze = np.array([k[0] for k in both])
    rng = np.random.default_rng(6)
    lo, hi = np.percentile(d[rng.integers(0, len(d), (N_BOOT, len(d)))].mean(axis=1), [2.5, 97.5])
    sums = np.array([d[maze == m].sum() for m in np.unique(maze)])
    counts = np.array([(maze == m).sum() for m in np.unique(maze)])
    draws = rng.integers(0, len(sums), (N_BOOT, len(sums)))
    mlo, mhi = np.percentile(sums[draws].sum(axis=1) / counts[draws].sum(axis=1), [2.5, 97.5])
    return f'{d.mean():+.3f} [{lo:+.3f}, {hi:+.3f}] / mazes [{mlo:+.3f}, {mhi:+.3f}] (n={len(d)})'


def repeats_round5(runs):
    """new no-warning runs against round 5: round-5 runs that ended before 90 s must end the same way; the first 90 s of
    the others must be the same path"""
    same, total, largest = 0, 0, 0.0
    for r in runs[runs.condition == 'none'].itertuples():
        old = os.path.join(dg.folder_of('none', r.corruption, r.world, r.start), 'steps.csv.gz')
        if not os.path.exists(old):
            continue
        a = pd.read_csv(old, usecols=['true_x', 'true_y'])
        b = pd.read_csv(os.path.join(cl.run_folder('none', r.corruption, r), 'steps.csv.gz'), usecols=['true_x', 'true_y'])
        n = min(len(a), len(b))
        gap = float(np.abs(a.values[:n] - b.values[:n]).max())
        total += 1
        same += gap == 0.0
        largest = max(largest, gap)
    return f'{same} of {total} new no-warning runs repeat the round-5 run step for step over the common time (largest position difference {100 * largest:.2f} cm)'


def paired_counts(runs):
    """danger runs, same maze, start and corruption: in how many pairs does ours have fewer / the same / more"""
    lines = ['| ours vs | metric | fewer | same | more |', '|---|---|---|---|---|']
    d = runs[runs.group == 'danger'].set_index(['world', 'start', 'corruption'])
    ours = d[d.condition == 'ours']
    for b in ('none', 'random', 'ood', 'slow'):
        other = d[d.condition == b].loc[ours.index]
        for metric in ('close_calls', 'collided', 'success'):
            x = ours[metric] - other[metric]
            lines.append(f'| {b} | {metric} | {(x < 0).sum()} | {(x == 0).sum()} | {(x > 0).sum()} |')
    return '\n'.join(lines)


def activity():
    """what each warning method did, per corruption: where it was on and what the response got to do"""
    lines = ['| corruption | condition | runs with a warning on | share of pictures on | on from the first 3 pictures | looks | capped s (total) |',
             '|' + '---|' * 7]
    for corruption in cl.CORRUPTIONS:
        for c in ('ours', 'ood', 'random'):
            runs = pd.read_csv(os.path.join(cl.OUT, f'{c}__{corruption}', 'runs_scored.csv'))
            on, share, first, looks, capped = 0, [], 0, 0, 0.0
            for r in runs.itertuples():
                folder = cl.run_folder(c, corruption, r)
                alarm = pd.read_csv(os.path.join(folder, 'monitor.csv')).alarm
                s = json.load(open(os.path.join(folder, 'monitor_summary.json')))
                on += int(alarm.max() == 1)
                first += int(alarm.iloc[:3].max() == 1)
                share.append(alarm.mean())
                looks += s['stops']
                capped += s['capped_time_s']
            lines.append(f'| {corruption} | {c} | {on} of {len(runs)} | {np.mean(share):.3f} | {first} | {looks} | {capped:.0f} |')
    return '\n'.join(lines)


def ours_close_calls():
    """every close call of the ours runs: warned in time (chance level as in diagnose.py), and had a look just happened?"""
    lines = ['| corruption | close calls | warned >= 1 s before the start | chance level | warned, a look in the 5 s before | warned, only the speed cap | look going on at the start |',
             '|' + '---|' * 7]
    counts = {}
    for corruption in cl.CORRUPTIONS:
        runs = pd.read_csv(os.path.join(cl.OUT, f'ours__{corruption}', 'runs_scored.csv'))
        n, hit, after, capped, during, far_hit, far = 0, 0, 0, 0, 0, 0, 0
        for r in runs.itertuples():
            folder = cl.run_folder('ours', corruption, r)
            events = dg.events_of(pd.read_csv(os.path.join(folder, 'steps.csv.gz')))
            monitor = pd.read_csv(os.path.join(folder, 'monitor.csv'))
            looks = pd.read_csv(os.path.join(folder, 'looks.csv'))
            for e in events:
                x = e['start_s']
                w = dg.warned(monitor, x)[0]
                look = bool(((looks.start_s >= x - 5) & (looks.start_s < x)).any())
                n, hit, after, capped = n + 1, hit + w, after + (w and look), capped + (w and not look)
                during += bool(((looks.start_s <= x) & (looks.end_s >= x)).any())
            for x in monitor.time_s.values:
                if all(not (e['start_s'] - dg.LOOK_BACK <= x <= e['end_s']) for e in events):
                    far += 1
                    far_hit += dg.warned(monitor, x)[0]
        counts[corruption] = np.array([n, hit, far_hit, far, after, capped, during])
    counts['danger'] = sum(counts[c] for c in cl.DANGER)
    for corruption, (n, hit, far_hit, far, after, capped, during) in counts.items():
        lines.append(f'| {corruption} | {n} | {hit} | {100 * far_hit / far:.0f}% | {after} | {capped} | {during} |')
    return '\n'.join(lines)


def main():
    runs, looks, crashed = run_table()
    runs.to_csv(os.path.join(HERE, 'closed_loop_runs.csv'), index=False)
    runs['group'] = np.where(runs.corruption == 'noise', 'noise', 'danger')
    out = [f'{len(runs)} finished runs, {len(crashed)} crashed (left out; their pairs are missing).']
    if len(crashed):
        out += ['crashed: ' + '; '.join(f'{r.condition} {r.corruption} {r.world} {r.start}' for r in crashed.itertuples())]
    for title, sub in [('danger corruptions pooled (reduced_fov, occlusion, motion_blur, severity 5)', runs[runs.group == 'danger']),
                       ('noise 5 (no-danger check)', runs[runs.group == 'noise'])] + [(c, runs[runs.corruption == c]) for c in cl.DANGER]:
        out += ['', f'## {title}', table(sub)]
    out += ['', '## paired differences A - B per run: mean [95% over pairs] / [95% over mazes]',
            '| A - B | group | metric | difference |', '|---|---|---|---|']
    for a, b in [('ours', 'none'), ('ours', 'random'), ('ours', 'ood'), ('ours', 'slow'), ('ood', 'none'), ('random', 'none'), ('slow', 'none')]:
        for group in ['danger', 'noise'] + (cl.DANGER if a == 'ours' else []):
            sub = runs[(runs.group == group) | (runs.corruption == group)]
            for metric in ['close_calls', 'collided', 'success', 'timeout', 'progress', 'run_time_s', 'looks']:
                out.append(f'| {a} - {b} | {group} | {metric} | {paired(sub, a, b, metric)} |')
            out.append(f'| {a} - {b} | {group} | run_time_s, pairs where both succeed | {paired(sub, a, b, "run_time_s", True)} |')
    out += ['', '## checks']
    d = runs[runs.group == 'danger']
    for corruption in cl.CORRUPTIONS:
        r = runs[runs.corruption == corruption]
        m = r.groupby('condition')[['looks', 'look_s', 'capped_s', 'lost_s', 'run_time_s']].mean()
        total = r.groupby('condition').run_time_s.sum()
        out.append(f'- {corruption}: looks per run ours {m.looks["ours"]:.2f} / random {m.looks["random"]:.2f}; capped s ours {m.capped_s["ours"]:.1f} / '
                   f'random {m.capped_s["random"]:.1f}; total run time slow / ours {total["slow"] / total["ours"]:.3f}')
    out.append('- ' + repeats_round5(runs))
    for c in ('ours', 'ood', 'random'):
        r = d[d.condition == c]
        on = r[r.alarm_share > 0]
        out.append(f'- {c}, danger runs: warning on in {len(on)} runs, {int((on.looks == 0).sum())} of them without any look; mean share of pictures with a warning on '
                   f'{r.alarm_share.mean():.2f}; close calls warned >= 1 s before their start {r.warned_close_calls.sum()} of {r.close_calls.sum()}; '
                   f'close calls with a look in the 5 s before {r.close_calls_after_look.sum()}')
    if len(looks):
        for c in ('ours', 'ood', 'random'):
            x = looks[looks.condition == c]
            if len(x):
                out.append(f'- {c} looks: {len(x)}; turned median {x.turned_deg.median():.0f} deg; map gained wall squares in {int((x.walls_new > 0).sum())} '
                           f'({100 * (x.walls_new > 0).mean():.0f}%), median new {x.walls_new.median():.0f}, median lost {x.walls_lost.median():.0f}')
    out += ['', '## paired counts, danger corruptions', paired_counts(runs),
            '', '## what each warning method did', activity(),
            '', '## close calls of the ours runs', ours_close_calls()]
    text = '\n'.join(out)
    open(os.path.join(HERE, 'closed_loop_tables.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
