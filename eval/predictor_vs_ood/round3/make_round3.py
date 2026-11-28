"""Round 3: tables for round3/RESULTS.md.   python eval/predictor_vs_ood/round3/make_round3.py   -> tables.md"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_common as r3                       # noqa: E402

r2 = r3.r2
import evaluate_round2 as e2                 # noqa: E402
import make_round2 as m2                     # noqa: E402
import paired as pr                          # noqa: E402

NAMES = m2.NAMES
ORDER = m2.ORDER


def placebo_table(T, out):
    table = pd.read_pickle(os.path.join(r3.CACHE3, 'placebo.pkl'))
    rows = ['| method | real collisions (31) | fake impact at a random time | fake impact at the end of the run |', '|---|---|---|---|']

    def stat(kind, base, outcome=None):
        seeds = r2.SEEDS if base in e2.SEEDED else [0]
        means, boots, n = [], [], 0
        for seed in seeds:
            t = table[(table.method == base) & (table.seed == seed) & (table.kind == kind)]
            if outcome:
                t = t[t.outcome == outcome]
            s = t.groupby('world').auc_sum.sum().reindex(T.worlds, fill_value=0).values
            c = t.groupby('world').n.sum().reindex(T.worlds, fill_value=0).values.astype(float)
            means.append(s.sum() / c.sum())
            tot = c[T.draws].sum(axis=1)
            boots.append(np.where(tot > 0, s[T.draws].sum(axis=1) / np.maximum(tot, 1), np.nan))
            n = int(c.sum())
        lo, hi = np.nanpercentile(np.nanmean(boots, axis=0), [2.5, 97.5])
        return np.mean(means), min(means), max(means), lo, hi, n

    def fmt(x):
        mean, mn, mx, lo, hi, n = x
        return f'{mean:.2f}' + (f' ({mn:.2f}-{mx:.2f})' if mx - mn > 1e-9 else '') + f' [{lo:.2f}-{hi:.2f}]'

    csv = []
    for base in ORDER:
        real = T.timing_auc(['main'], base, 'collision')
        r, e = stat('random', base), stat('end', base)
        rows.append(f"| {NAMES[base]} | {m2.num(real)} | {fmt(r)} | {fmt(e)} |")
        csv.append(dict(method=base, real=real['mean'], random=r[0], end=e[0], n_random=r[5], n_end=e[5]))
    out += ['## placebo timing AUC: mean (min-max over seeds) [95% interval over mazes]', '\n'.join(rows), '']
    pd.DataFrame(csv).to_csv(os.path.join(r3.HERE, 'results_round3_placebo.csv'), index=False)
    out += [f"(placebo events: {csv[0]['n_random']} random, {csv[0]['n_end']} at the end of a run)", '']
    rows = ['| method | end of run: reached the ball | end of run: time limit |', '|---|---|---|']
    for base in ORDER:
        rows.append(f"| {NAMES[base]} | {fmt(stat('end', base, 'success'))} | {fmt(stat('end', base, 'timeout'))} |")
    out += ['## fake impact at the end of the run, by how the run ended', '\n'.join(rows), '']


def main():
    e2.SEEDED = list(e2.SEEDED) + r3.config_names()      # the 12 configurations have 5 seeds each (the workers set this themselves)
    out = []
    T = m2.Tables()
    placebo_table(T, out)

    # ---- part 2: paired differences ----
    paired = pd.read_csv(os.path.join(r3.CACHE3, 'paired.csv'))
    rows = ['| comparison (ours minus ...) | setting | target/min | mode | ours | other | difference [95% over mazes] | FA/min ours / other (raw) |', '|---|---|---|---|---|---|---|---|']
    for p in paired.itertuples():
        fa = f'{p.fa_ours:.1f} / {p.fa_other:.1f}' if p.mode == 'raw' else 'equal'
        rows.append(f'| {NAMES[p.ours]} - {NAMES[p.other]} ({p.part}) | {p.setting} | {p.target:g} | {p.mode} | {100 * p.share_ours:.0f}% | {100 * p.share_other:.0f}% | {100 * p.diff:+.0f} [{100 * p.lo:+.0f} to {100 * p.hi:+.0f}] | {fa} |')
    out += ['## paired catching differences (percentage points)', '\n'.join(rows), '']

    # ---- part 3: label / horizon ----
    sel = pd.read_csv(os.path.join(r3.CACHE3, 'selection.csv'))
    out += ['## validation scores of the 12 configurations (collisions warned >= 1 s on validation folds, mean of 1 and 2 /min; 5 seeds)', sel.round(3).to_string(index=False), '']
    r2_tables = pd.read_pickle(os.path.join(r2.CACHE2, 'eval_round2.pkl'))
    cfg_tables = pd.read_pickle(os.path.join(r3.CACHE3, 'eval_configs.pkl'))
    merged = [pd.concat([a[a.setting == 'main'], b], ignore_index=True) for a, b in zip(r2_tables, cfg_tables)]
    path = os.path.join(r3.CACHE3, 'eval_merged.pkl')
    pd.to_pickle(merged, path)
    P = pr.Paired(path)
    names = r3.config_names()
    rows = ['| configuration | warned >= 1 s at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |', '|---|---|---|---|---|']
    for name in names:
        rows.append(f"| {name} | {m2.pct(P.matched(['main'], 'all', name, 'collision', 1.0, 1.0))} | {m2.pct(P.matched(['main'], 'all', name, 'collision', 1.0, 2.0))} | "
                    f"{m2.num(P.timing_auc(['main'], name, 'collision'))} | {m2.num(P.timing_auc(['main'], name, 'close_call'))} |")
    out += ['## TEST folds, all 12 configurations (looked at AFTER the choice, not used for it)', '\n'.join(rows), '']
    # the chosen configurations
    chosen = {m: sel[sel.model == m].sort_values('score', ascending=False).config.iloc[0] for m in r3.MODELS}
    before = {m: f'{m}_{k}_H{h}' for m, (k, h) in r3.ROUND2_CONFIG.items()}
    out += [f'chosen now: {chosen}; round 2 used: {before}', '']
    rows = []
    for m in r3.MODELS:
        for label, name in [('round 2', before[m]), ('re-chosen', chosen[m])]:
            for other in ['ood_vib', 'ood_ae', 'corr_only']:
                for target in (1.0, 2.0):
                    d = P.difference(['main'], 'all', name, other, target)
                    rows.append(dict(model=m, which=label, config=name, other=other, target=target, mode=d['mode'], ours=d['share_ours'], theirs=d['share_other'], diff=d['diff'], lo=d['lo'], hi=d['hi']))
    cmp = pd.DataFrame(rows)
    cmp.to_csv(os.path.join(r3.HERE, 'results_round3_choice.csv'), index=False, float_format='%.4f')
    out += ['## paired differences, round-2 choice vs re-chosen (maze folds)', cmp.round(3).to_string(index=False), '']
    text = '\n'.join(out)
    open(os.path.join(r3.HERE, 'tables.md'), 'w', encoding='utf-8').write(text)
    print(text)


if __name__ == '__main__':
    main()
