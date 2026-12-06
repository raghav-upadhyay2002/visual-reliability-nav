"""Round 8, step 3: every warning method with the same (round-7) response against no warning (round 6) and the ORACLE
DIAGNOSTIC (round 7: warnings from the simulator truth), paired by maze, start and corruption.

  python eval/predictor_vs_ood/round8/analysis.py [random folder name]     -> tables.md, runs.csv

  share of the ORACLE's close-call reduction = (no-warning close calls - method) / (no-warning - ORACLE), bootstrap over the
  5 mazes (4,000 draws, the same draw for every method; draws in which the ORACLE removes nothing are left out).
OOD-KL = its round-8 runs on occlusion plus the no-warning runs on reduced_fov and motion_blur (it never warned there in round
6, which is checked below). Simulator truth is used for scoring only.
"""

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'round7'))
import r8_common as r8                                   # noqa: E402
import r8_run                                            # noqa: E402
import oracle_run as orc                                 # noqa: E402
import closed_loop_analysis as an6                       # noqa: E402

cl, dg = r8.cl, r8.dg
NAMES = {'none': 'no warning', 'ours': 'ours', 'random': 'random', 'ood': 'OOD-KL', 'ORACLE': 'ORACLE (diagnostic)'}
OOD_RAN = ['occlusion']
N_BOOT = 4000


def source(condition, corruption, random_name):
    """(batch folder, run folder function) of a condition"""
    if condition == 'none' or (condition == 'ood' and corruption not in OOD_RAN):
        return os.path.join(cl.OUT, f'none__{corruption}'), lambda r: cl.run_folder('none', corruption, r)
    if condition == 'ORACLE':
        return orc.folder_of(corruption), lambda r: orc.run_folder(corruption, r.world, r.start)
    name = random_name if condition == 'random' else condition
    return r8_run.folder_of(name, corruption), lambda r: r8_run.run_folder(name, corruption, r.world, r.start)


def read(random_name):
    rows, checks = [], dict(identical=[], looks_without_warning=0, looks=0, gaps=[], thresholds_wrong=0)
    thresholds = json.load(open(r8_run.THRESHOLDS))['sig_cc_H3']['0']
    for condition in NAMES:
        for corruption in cl.DANGER:
            batch, folder_of = source(condition, corruption, random_name)
            runs = pd.read_csv(os.path.join(batch, 'runs_scored.csv'))
            assert len(runs) == 50 and (runs.outcome != 'crashed').all(), (condition, corruption, len(runs))
            for r in runs.itertuples():
                folder = folder_of(r)
                steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'), usecols=['state', 'sim_time_s', 'true_x', 'true_y', 'true_clearance_m'])
                events = dg.events_of(pd.read_csv(os.path.join(folder, 'steps.csv.gz')))
                row = dict(condition=condition, corruption=corruption, world=r.world, start=r.start, outcome=r.outcome,
                           run_time_s=r.sim_time_s, progress=r.progress, path_m=r.path_length_m, close_calls=len(events),
                           any_close_call=int(bool(events)), success=int(r.outcome == 'success'), collided=int(r.outcome == 'collided'),
                           timeout=int(r.outcome == 'timeout'), looks=0, look_s=0.0, capped_s=0.0, pictures=0, driving=0, on=0,
                           starts_driving=0, starts=0)
                acted = condition in ('ours', 'random') or (condition == 'ood' and corruption in OOD_RAN)
                if acted or condition == 'ORACLE':
                    s = json.load(open(os.path.join(folder, 'monitor_summary.json')))
                    looks = pd.read_csv(os.path.join(folder, 'looks.csv'))
                    row.update(looks=s['stops'], look_s=s['stop_time_s'], capped_s=s['capped_time_s'])
                if acted:
                    assert s['response'] == 'repeat'
                    m = pd.read_csv(os.path.join(folder, 'monitor.csv'))
                    on = m.alarm.values.astype(bool)
                    driving = np.isin(m.state.values, r8.DRIVING)
                    start = on & ~np.concatenate([[False], on[:-1]])
                    row.update(pictures=len(m), driving=int(driving.sum()), on=int(on.sum()), starts=int(start.sum()),
                               starts_driving=int((start & driving).sum()))
                    if condition == 'ours':
                        checks['thresholds_wrong'] += s['threshold'] != thresholds[str(r8.FOLD_OF[r.world])]
                    # every look starts while the latest picture's warning is ON; 3 s between looks
                    checks['looks'] += len(looks)
                    checks['looks_without_warning'] += sum(not m[m.time_s <= k.start_s + 1e-6].alarm.iloc[-1] for k in looks.itertuples())
                    checks['gaps'] += list(looks.start_s.values[1:] - looks.end_s.values[:-1])
                    # until the first warning the run must be the no-warning run, step for step
                    none = pd.read_csv(os.path.join(cl.run_folder('none', corruption, r), 'steps.csv.gz'), usecols=['true_x', 'true_y'])
                    upto = int(m.step[on].iloc[0]) + 1 if on.any() else max(len(steps), len(none))
                    if not on.any():
                        assert len(steps) == len(none)
                    n = min(upto, len(steps), len(none))
                    checks['identical'].append(float(np.abs(steps[['true_x', 'true_y']].values[:n] - none.values[:n]).max()))
                rows.append(row)
    return pd.DataFrame(rows), checks


def table(runs):
    lines = ['| condition | runs | success | collided | timeout | no collision | close calls (runs with any) | progress | path m | run time s | looks per run minute | looking s per run | capped s per run |',
             '|' + '---|' * 13]
    for c in NAMES:
        r = runs[runs.condition == c]
        lines.append(f'| {NAMES[c]} | {len(r)} | {r.success.sum()} | {r.collided.sum()} | {r.timeout.sum()} | {100 * (1 - r.collided.mean()):.0f}% | '
                     f'{r.close_calls.sum()} ({r.any_close_call.sum()}) | {r.progress.mean():.2f} | {r.path_m.mean():.2f} | {r.run_time_s.mean():.1f} | '
                     f'{r.looks.sum() / (r.run_time_s.sum() / 60):.2f} | {r.look_s.mean():.1f} | {r.capped_s.mean():.1f} |')
    return '\n'.join(lines)


def shares(runs):
    mazes = cl.MAZES
    rng = np.random.default_rng(8)
    draws = rng.integers(0, len(mazes), (N_BOOT, len(mazes)))
    lines = ['| runs | method | close calls: no warning / method / ORACLE | share of the ORACLE\'s reduction [95% over mazes] | draws left out |', '|' + '---|' * 5]
    for group in ['three danger corruptions'] + cl.DANGER:
        sub = runs if group.startswith('three') else runs[runs.corruption == group]
        total = {c: sub[sub.condition == c].groupby('world').close_calls.sum().reindex(mazes, fill_value=0).values for c in NAMES}
        denominator = (total['none'] - total['ORACLE'])[draws].sum(axis=1)
        use = denominator > 0
        drawn = {}
        for c in ('ours', 'ood', 'random'):
            drawn[c] = (total['none'] - total[c])[draws].sum(axis=1)[use] / denominator[use]
            share = (total['none'].sum() - total[c].sum()) / (total['none'].sum() - total['ORACLE'].sum())
            lo, hi = np.percentile(drawn[c], [2.5, 97.5])
            lines.append(f'| {group} | {NAMES[c]} | {total["none"].sum()} / {total[c].sum()} / {total["ORACLE"].sum()} | {share:+.2f} [{lo:+.2f}, {hi:+.2f}] | {(~use).sum()} |')
        for a, b in (('ours', 'ood'), ('ours', 'random')):
            d = drawn[a] - drawn[b]
            value = (total[b].sum() - total[a].sum()) / (total['none'].sum() - total['ORACLE'].sum())
            lo, hi = np.percentile(d, [2.5, 97.5])
            lines.append(f'| {group} | {NAMES[a]} minus {NAMES[b]} | | {value:+.2f} [{lo:+.2f}, {hi:+.2f}] | |')
    return '\n'.join(lines)


def main():
    random_name = sys.argv[1] if len(sys.argv) > 1 else 'random'
    runs, checks = read(random_name)
    runs.to_csv(os.path.join(HERE, 'runs.csv'), index=False)
    out = ['# Round 8: the same response for every warning method (ORACLE = diagnostic, warnings from the simulator truth)', '',
           f'random runs: `{random_name}`.']
    for title, sub in [('three danger corruptions pooled', runs)] + [(c, runs[runs.corruption == c]) for c in cl.DANGER]:
        out += ['', f'## {title}', table(sub)]
    out += ['', '## paired by start, three danger corruptions: mean difference per run [95% over pairs] / [95% over mazes]',
            '| comparison | metric | difference | pairs with fewer / same / more |', '|---|---|---|---|']
    key = ['world', 'start', 'corruption']
    for a, b in (('ours', 'none'), ('ours', 'random'), ('ours', 'ood'), ('ood', 'none'), ('random', 'none'), ('ORACLE', 'none')):
        x, y = runs[runs.condition == a].set_index(key), runs[runs.condition == b].set_index(key)
        for metric in ('close_calls', 'collided', 'success', 'timeout', 'progress', 'path_m', 'run_time_s'):
            d = x[metric] - y.loc[x.index, metric]
            out.append(f'| {NAMES[a]} - {NAMES[b]} | {metric} | {an6.paired(runs, a, b, metric)} | {(d < 0).sum()} / {(d == 0).sum()} / {(d > 0).sum()} |')
        out.append(f'| {NAMES[a]} - {NAMES[b]} | run_time_s, pairs where both succeed | {an6.paired(runs, a, b, "run_time_s", True)} | |')
    out += ['', '## share of the ORACLE\'s close-call reduction', shares(runs)]
    out += ['', '## random against ours: time cost (matched = both within 20%, three corruptions pooled)',
            '| runs | looks per run minute: ours / random | capped s per run: ours / random | looking s per run: ours / random | alarm on: ours / random |', '|' + '---|' * 5]
    for group in ['pooled'] + cl.DANGER:
        sub = runs if group == 'pooled' else runs[runs.corruption == group]
        a, b = sub[sub.condition == 'ours'], sub[sub.condition == 'random']
        rate = lambda r: r.looks.sum() / (r.run_time_s.sum() / 60)
        out.append(f'| {group} | {rate(a):.2f} / {rate(b):.2f} ({100 * (rate(b) / rate(a) - 1):+.0f}%) | {a.capped_s.mean():.2f} / {b.capped_s.mean():.2f} '
                   f'({100 * (b.capped_s.mean() / a.capped_s.mean() - 1):+.0f}%) | {a.look_s.mean():.1f} / {b.look_s.mean():.1f} | '
                   f'{100 * a.on.sum() / a.pictures.sum():.0f}% / {100 * b.on.sum() / b.pictures.sum():.0f}% |')
    out += ['', '## ours in the loop by test maze (three corruptions, 30 runs each): did the calibrated threshold carry over?',
            '| maze | warnings started per driving minute (target 1.5) | alarm on | looks per run minute | close calls: no warning / ours / ORACLE | success: no warning / ours |', '|' + '---|' * 6]
    for maze in cl.MAZES + ['all']:
        sub = runs if maze == 'all' else runs[runs.world == maze]
        a, n, o = sub[sub.condition == 'ours'], sub[sub.condition == 'none'], sub[sub.condition == 'ORACLE']
        out.append(f'| {maze[-2:] if maze != "all" else "all"} | {a.starts_driving.sum() / (a.driving.sum() * r8.PICTURE_S / 60):.2f} | {100 * a.on.sum() / a.pictures.sum():.0f}% | '
                   f'{a.looks.sum() / (a.run_time_s.sum() / 60):.2f} | {n.close_calls.sum()} / {a.close_calls.sum()} / {o.close_calls.sum()} | {n.success.sum()} / {a.success.sum()} |')
    # OOD-KL never warned in round 6 on reduced_fov and motion_blur, and those runs were the no-warning runs
    warned, moved, count = 0, 0.0, 0
    for corruption in [c for c in cl.DANGER if c not in OOD_RAN]:
        for r in pd.read_csv(os.path.join(cl.OUT, f'ood__{corruption}', 'runs_scored.csv')).itertuples():
            warned += int(pd.read_csv(os.path.join(cl.run_folder('ood', corruption, r), 'monitor.csv')).alarm.sum())
            a = pd.read_csv(os.path.join(cl.run_folder('ood', corruption, r), 'steps.csv.gz'), usecols=['true_x', 'true_y']).values
            b = pd.read_csv(os.path.join(cl.run_folder('none', corruption, r), 'steps.csv.gz'), usecols=['true_x', 'true_y']).values
            moved = max(moved, float(np.abs(a - b).max()) if len(a) == len(b) else math.inf)
            count += 1
    out += ['', '## checks',
            f'- OOD-KL in round 6, reduced_fov and motion_blur, {count} runs: pictures with the alarm on {warned}; largest position difference to the no-warning run {100 * moved:.3f} cm',
            f'- round-8 runs identical to the no-warning run up to the first warning: largest difference {100 * max(checks["identical"]):.3f} cm over {len(checks["identical"])} runs',
            f'- looks: {checks["looks"]}; started with the latest warning off: {checks["looks_without_warning"]}; shortest time between two looks {min(checks["gaps"]):.2f} s',
            f'- ours runs whose threshold is not the one in thresholds_closed_loop.json: {checks["thresholds_wrong"]}']
    text = '\n'.join(out)
    open(os.path.join(HERE, 'tables.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
