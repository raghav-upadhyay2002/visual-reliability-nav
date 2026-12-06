"""Round 9, Part B: closed-loop results, paired by start, bootstrap over the 5 test mazes.

  python eval/predictor_vs_ood/round9/r9_analysis.py [random folder name]  -> tables.md, runs.csv, tradeoff.png

Definitions (from the simulator log, evaluation only): collision = the robot centre came within 4 cm of a wall (or the run ended
'collided'); success = reached the target without a collision within the time limit; timeout = the limit was reached without
collision; close call = within 6 cm (episodes); progress, path length (distance travelled) and completion time (of successful runs)
from the run summary. Intervention = a look. Unnecessary = a look with no close call starting within the next 5 s. Per driving
minute = per minute in which the navigator was exploring or driving to the ball.
No warning = round 6, ORACLE (DIAGNOSTIC, warnings from the simulator truth) = round 7, OOD-KL = round 8 (occlusion; its
no-warning runs elsewhere, it never warned there).
"""

import json
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                          # noqa: E402
import numpy as np                                       # noqa: E402
import pandas as pd                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'round7'))
import r9_common                                         # noqa: E402
import r9_run                                            # noqa: E402
import oracle_run as orc                                 # noqa: E402

r8_run = r9_run.r8_run
cl = r9_run.cl
dg = r8_run.dg if hasattr(r8_run, 'dg') else None
sys.path.insert(0, os.path.join(HERE, '..', 'round6'))
import diagnose as dg                                    # noqa: E402
from monitor import DRIVING                              # noqa: E402

CONDITIONS = ['none', 'ORACLE', 'ood', 'random', 'ours_0.75', 'ours_1.5', 'ours_3.0', 'rule_0.75', 'rule_1.5', 'rule_3.0']
NAMES = {'none': 'no warning', 'ORACLE': 'ORACLE (diagnostic)', 'ood': 'OOD-KL (side baseline)', 'random': 'random, matched to ours 1.5',
         'ours_0.75': 'ours 0.75', 'ours_1.5': 'ours 1.5', 'ours_3.0': 'ours 3', 'rule_0.75': 'brightness rule 0.75',
         'rule_1.5': 'brightness rule 1.5', 'rule_3.0': 'brightness rule 3'}
OOD_RAN = ['occlusion']
N_BOOT = 4000
UNNECESSARY_S = 5.0


def source(condition, corruption, random_name):
    if condition == 'none' or (condition == 'ood' and corruption not in OOD_RAN):
        return os.path.join(cl.OUT, f'none__{corruption}'), lambda r: cl.run_folder('none', corruption, r)
    if condition == 'ORACLE':
        return orc.folder_of(corruption), lambda r: orc.run_folder(corruption, r.world, r.start)
    if condition == 'ood':
        return r8_run.folder_of('ood', corruption), lambda r: r8_run.run_folder('ood', corruption, r.world, r.start)
    name = random_name if condition == 'random' else condition
    return r9_run.folder_of(name, corruption), lambda r: r9_run.run_folder(name, corruption, r.world, r.start)


def read(random_name):
    rows, checks = [], dict(identical=[], gaps=[], thresholds_wrong=0, looks=0, looks_without_warning=0, look_drops=[], look_min=[],
                            outcome_mismatch=0)
    thresholds = json.load(open(r9_run.THRESHOLDS))
    for condition in CONDITIONS:
        for corruption in cl.DANGER:
            batch, folder_of = source(condition, corruption, random_name)
            runs = pd.read_csv(os.path.join(batch, 'runs_scored.csv'))
            assert len(runs) == 50 and (runs.outcome != 'crashed').all(), (condition, corruption, len(runs))
            for r in runs.itertuples():
                folder = folder_of(r)
                steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'))
                events = dg.events_of(steps)
                t, clear = steps.sim_time_s.values, steps.true_clearance_m.values
                collided = r.outcome == 'collided' or bool((clear < 0.04).any())
                checks['outcome_mismatch'] += int(collided != (r.outcome == 'collided'))
                dt = float(np.median(np.diff(t)))
                acted = condition not in ('none',) and not (condition == 'ood' and corruption not in OOD_RAN)
                row = dict(condition=condition, corruption=corruption, world=r.world, start=r.start, outcome=r.outcome,
                           collided=int(collided), success=int(r.outcome == 'success' and not collided),
                           timeout=int(r.outcome == 'timeout' and not collided), progress=r.progress, path_m=r.path_length_m,
                           run_time_s=r.sim_time_s, completion_s=r.sim_time_s if r.outcome == 'success' and not collided else math.nan,
                           close_calls=len(events), any_close_call=int(bool(events)), driving_min=float(np.isin(steps.state.values, DRIVING).sum() * dt / 60),
                           looks=0, unnecessary=0, capped_s=0.0, look_s=0.0)
                if acted:
                    looks = pd.read_csv(os.path.join(folder, 'looks.csv'))
                    s = json.load(open(os.path.join(folder, 'monitor_summary.json')))
                    row.update(looks=len(looks), look_s=s['stop_time_s'], capped_s=s['capped_time_s'])
                    starts = np.array([e['start_s'] for e in events])
                    for k in looks.itertuples():
                        row['unnecessary'] += int(not ((starts >= k.start_s) & (starts <= k.start_s + UNNECESSARY_S)).any())
                        inside = (t >= k.start_s) & (t <= k.end_s)
                        before = clear[np.searchsorted(t, k.start_s)]
                        checks['look_drops'].append(float(before - clear[inside].min()))
                        checks['look_min'].append(float(clear[inside].min()))
                    checks['gaps'] += list(looks.start_s.values[1:] - looks.end_s.values[:-1])
                    checks['looks'] += len(looks)
                    if condition != 'ORACLE':
                        m = pd.read_csv(os.path.join(folder, 'monitor.csv'))
                        if condition.startswith(('ours', 'rule')):
                            label, rate = condition.split('_')
                            checks['thresholds_wrong'] += s['threshold'] != thresholds[label][rate][str(r9_common.r8.FOLD_OF[r.world])]
                        checks['looks_without_warning'] += sum(not m[m.time_s <= k.start_s + 1e-6].alarm.iloc[-1] for k in looks.itertuples())
                        on = m.alarm.values.astype(bool)
                        none = pd.read_csv(os.path.join(cl.run_folder('none', corruption, r), 'steps.csv.gz'), usecols=['true_x', 'true_y'])
                        upto = int(m.step[on].iloc[0]) + 1 if on.any() else max(len(steps), len(none))
                        if not on.any():
                            assert len(steps) == len(none), (condition, folder)
                        n = min(upto, len(steps), len(none))
                        checks['identical'].append(float(np.abs(steps[['true_x', 'true_y']].values[:n] - none.values[:n]).max()))
                rows.append(row)
    return pd.DataFrame(rows), checks


def table(runs, conditions):
    lines = ['| condition | runs | success | collided | timeout | no collision | progress | path m | completion time s (successes) | close calls (runs with any) | looks per driving min | unnecessary looks | capped s per run |',
             '|' + '---|' * 13]
    for c in conditions:
        r = runs[runs.condition == c]
        if len(r) == 0:
            continue
        looks = r.looks.sum()
        lines.append(f'| {NAMES[c]} | {len(r)} | {r.success.sum()} | {r.collided.sum()} | {r.timeout.sum()} | {100 * (1 - r.collided.mean()):.1f}% | {r.progress.mean():.2f} | '
                     f'{r.path_m.mean():.2f} | {r.completion_s.mean():.1f} | {r.close_calls.sum()} ({r.any_close_call.sum()}) | {looks / r.driving_min.sum():.2f} | '
                     f'{r.unnecessary.sum()}/{looks} ({100 * r.unnecessary.sum() / max(looks, 1):.0f}%) | {r.capped_s.mean():.1f} |')
    return lines


def paired(runs, a, b, metric, scale=1.0):
    """mean per-start difference a - b (x scale), [95% over mazes]; pairs with fewer / same / more"""
    key = ['world', 'start', 'corruption']
    x, y = runs[runs.condition == a].set_index(key), runs[runs.condition == b].set_index(key)
    d = (x[metric] - y.loc[x.index, metric]).values.astype(float)
    maze = np.array([k[0] for k in x.index])
    mazes = np.unique(maze)
    rng = np.random.default_rng(9)
    sums = np.array([d[maze == m].sum() for m in mazes])
    counts = np.array([(maze == m).sum() for m in mazes])
    draws = rng.integers(0, len(mazes), (N_BOOT, len(mazes)))
    lo, hi = np.percentile(sums[draws].sum(axis=1) / counts[draws].sum(axis=1), [2.5, 97.5])
    return f'{scale * d.mean():+.2f} [{scale * lo:+.2f}, {scale * hi:+.2f}] ({(d < 0).sum()}/{(d == 0).sum()}/{(d > 0).sum()})'


def paired_table(runs, pairs):
    lines = ['| comparison | success, points | collisions, points | timeouts, points | no-collision rate, points | progress | path m | completion time s (both succeed) | close calls per run |', '|' + '---|' * 9]
    for a, b in pairs:
        if not {a, b} <= set(runs.condition):
            continue
        key = ['world', 'start', 'corruption']
        x, y = runs[runs.condition == a].set_index(key), runs[runs.condition == b].set_index(key)
        both = x.index[(x.success == 1).values & (y.loc[x.index].success == 1).values]
        d = (x.loc[both].completion_s - y.loc[both].completion_s)
        lines.append(f'| {NAMES[a]} minus {NAMES[b]} | {paired(runs, a, b, "success", 100)} | {paired(runs, a, b, "collided", 100)} | {paired(runs, a, b, "timeout", 100)} | '
                     f'{paired(runs.assign(collided=1 - runs.collided), a, b, "collided", 100)} | {paired(runs, a, b, "progress")} | {paired(runs, a, b, "path_m")} | '
                     f'{d.mean():+.1f} (n={len(d)}) | {paired(runs, a, b, "close_calls")} |')
    return lines


def plot(runs, path):
    mazes = cl.MAZES
    rng = np.random.default_rng(3)
    draws = rng.integers(0, len(mazes), (N_BOOT, len(mazes)))
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    style = {'none': ('black', 'o'), 'ORACLE': ('tab:purple', 'D'), 'ood': ('tab:gray', 's'), 'random': ('tab:orange', 'v')}
    for c in CONDITIONS:
        r = runs[runs.condition == c]
        if len(r) == 0:
            continue
        coll = np.array([r[r.world == m].collided.sum() for m in mazes])
        succ = np.array([r[r.world == m].success.sum() for m in mazes])
        n = np.array([(r.world == m).sum() for m in mazes])
        x, y = 100 * coll.sum() / n.sum(), 100 * succ.sum() / n.sum()
        xb, yb = 100 * coll[draws].sum(axis=1) / n[draws].sum(axis=1), 100 * succ[draws].sum(axis=1) / n[draws].sum(axis=1)
        color, marker = style.get(c, ('tab:blue', 'o') if c.startswith('ours') else ('tab:green', '^'))
        ax.errorbar(x, y, xerr=[[x - np.percentile(xb, 2.5)], [np.percentile(xb, 97.5) - x]], yerr=[[y - np.percentile(yb, 2.5)], [np.percentile(yb, 97.5) - y]],
                    fmt=marker, color=color, alpha=0.8, capsize=2, markersize=7)
        ax.annotate(NAMES[c].replace(' (diagnostic)', '*').replace(' (side baseline)', '').replace(', matched to ours 1.5', ''), (x, y), textcoords='offset points', xytext=(5, 4), fontsize=7)
    ax.set_xlabel('runs with a collision, % of 150 (lower is better)')
    ax.set_ylabel('runs that reached the target without collision, % of 150')
    ax.set_title('Collisions against success (bars: 95% over the 5 test mazes). * = ORACLE, diagnostic')
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main():
    random_name = sys.argv[1] if len(sys.argv) > 1 else 'random'
    runs, checks = read(random_name)
    runs.to_csv(os.path.join(HERE, 'runs.csv'), index=False)
    out = ['# Round 9, Part B: closed loop with the same response for every method (ORACLE = diagnostic)', '', f'random runs: `{random_name}`.']
    for title, sub in [('three danger corruptions pooled', runs)] + [(c, runs[runs.corruption == c]) for c in cl.DANGER]:
        out += ['', f'## {title}', ''] + table(sub, CONDITIONS)
    out += ['', '## paired by start, three corruptions pooled: mean per-start difference [95% over the 5 mazes] (pairs with fewer / same / more)', '']
    pairs = [(c, 'none') for c in CONDITIONS if c != 'none'] + [(f'ours_{r}', f'rule_{r}') for r in ('0.75', '1.5', '3.0')] + \
            [(f'ours_{r}', 'random') for r in ('0.75', '1.5', '3.0')] + [(f'rule_{r}', 'random') for r in ('0.75', '1.5', '3.0')] + [('ours_1.5', 'ood'), ('ORACLE', 'ours_1.5')]
    out += paired_table(runs, pairs)
    out += ['', '## checks', f'- outcome label of the log vs collision < 4 cm: {checks["outcome_mismatch"]} runs differ',
            f'- new runs identical to the no-warning run until the first warning: largest position difference {max(checks["identical"]):.3f} cm over {len(checks["identical"])} runs',
            f'- looks: {checks["looks"]}; started with the latest warning off: {checks["looks_without_warning"]}; shortest time between two looks {min(checks["gaps"]):.2f} s; thresholds not those of the JSON: {checks["thresholds_wrong"]}',
            f'- clearance during {len(checks["look_drops"])} looks (diagnostic, simulator truth): largest drop from the look\'s start {100 * max(checks["look_drops"]):.2f} cm, '
            f'looks with a drop of more than 0.5 cm: {sum(d > 0.005 for d in checks["look_drops"])}, lowest clearance during any look {100 * min(checks["look_min"]):.1f} cm, looks below 4 cm: {sum(m < 0.04 for m in checks["look_min"])}']
    open(os.path.join(HERE, 'tables.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    plot(runs, os.path.join(HERE, 'tradeoff.png'))
    print('\n'.join(out))


if __name__ == '__main__':
    main()
