"""Round 2, step 4: the tables for round2/RESULTS.md  (reads cache/eval_round2.pkl).

  python eval/predictor_vs_ood/round2/make_round2.py     -> tables.md, results_round2_*.csv

Numbers per method: mean over the 5 seeds, (min-max over seeds), and [95% bootstrap interval over mazes of the seed mean].
Deterministic methods (blocked rule, corruption-only) have one seed.
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate_round2 as e2                 # noqa: E402
import r2_common as r2                       # noqa: E402

pv = r2.pv
HERE = r2.HERE
N_BOOT = 2000
NAMES = {'random': 'Random', 'blocked': 'Blocked rule (wall_ahead_m)', 'corr_only': 'Corruption-only (oracle, constant per run)',
         'ood_vib': 'OOD-KL (VIB)', 'ood_ae': 'OOD-AE', 'pic': 'Ours: picture only', 'sig': 'Ours: picture + signals'}
ORDER = ['random', 'blocked', 'corr_only', 'ood_vib', 'ood_ae', 'pic', 'sig']
CORRUPTIONS = ['clean', 'low_illumination', 'motion_blur', 'defocus_blur', 'occlusion', 'noise', 'brightness_contrast', 'reduced_fov']
SHORT = {'clean': 'clean', 'low_illumination': 'low_ill', 'motion_blur': 'mot_blur', 'defocus_blur': 'defocus', 'occlusion': 'occl',
         'noise': 'noise', 'brightness_contrast': 'bri_con', 'reduced_fov': 'red_fov'}


class Tables:
    def __init__(self):
        self.rates, self.events, self.corr, self.timing = pd.read_pickle(os.path.join(r2.CACHE2, 'eval_round2.pkl'))
        self.worlds = sorted(pv.Data().meta.world.unique())
        self.draws = np.random.default_rng(7).integers(0, len(self.worlds), size=(N_BOOT, len(self.worlds)))
        self.w_index = {w: i for i, w in enumerate(self.worlds)}

    def per_world(self, df, mask):
        """count of rows per maze"""
        return df[mask].groupby('world').size().reindex(self.worlds, fill_value=0).values.astype(float)

    def curve(self, settings, calibration, base, seed, kind, threshold_s):
        """points of one method / seed: false alarms per minute reached, and the events (n) and warned events (k) per maze, per rate"""
        fa, n, k = [], [], []
        for rate in e2.RATES:
            r = self.rates[self.rates.setting.isin(settings) & (self.rates.calibration == calibration) & (self.rates.method == base)
                           & (self.rates.seed == seed) & (self.rates.rate == rate)]
            e = self.events[self.events.setting.isin(settings) & (self.events.calibration == calibration) & (self.events.method == base)
                            & (self.events.seed == seed) & (self.events.rate == rate) & (self.events.kind == kind)]
            if r.empty:
                return None
            fa.append(r.test_false_alarms.sum() / r.test_minutes.sum())
            n.append(self.per_world(e, e.lead_s >= -1))
            k.append(self.per_world(e, e.lead_s >= threshold_s - 1e-9))
        return dict(fa=np.array(fa), n=np.array(n), k=np.array(k))

    def share_draws(self, c, i):
        tot = c['n'][i][self.draws].sum(axis=1)
        return np.where(tot > 0, c['k'][i][self.draws].sum(axis=1) / np.maximum(tot, 1), np.nan)

    def matched(self, settings, calibration, base, kind, threshold_s, target):
        """share warned at exactly `target` false alarms per minute (interpolated, straight line against log rate);
        seeds that never reach it are left out; returns None if fewer than 3 seeds reach it"""
        seeds = r2.SEEDS if base in e2.SEEDED else [0]
        values, boots, reached = [], [], 0
        for seed in seeds:
            c = self.curve(settings, calibration, base, seed, kind, threshold_s)
            if c is None:
                continue
            order = np.argsort(c['fa'])
            fa = c['fa'][order]
            if target < fa.min() or target > fa.max():
                continue
            reached += 1
            x = np.log(np.maximum(fa, 0.01))
            share = [c['k'][i].sum() / c['n'][i].sum() for i in order]
            values.append(np.interp(np.log(target), x, share))
            boot = np.array([self.share_draws(c, i) for i in order]).T          # draws x points
            boots.append(np.array([np.interp(np.log(target), x, row) for row in boot]))
        need = 3 if base in e2.SEEDED else 1
        if reached < need:
            return None
        lo, hi = np.nanpercentile(np.nanmean(boots, axis=0), [2.5, 97.5])
        return dict(mean=np.mean(values), min=min(values), max=max(values), lo=lo, hi=hi, reached=reached, n=int(c['n'][0].sum()))

    def raw(self, settings, calibration, base, kind, threshold_s, rate):
        """share warned with the thresholds chosen for the target `rate`, and the false alarms per minute really reached"""
        seeds = r2.SEEDS if base in e2.SEEDED else [0]
        values, fas, boots = [], [], []
        for seed in seeds:
            c = self.curve(settings, calibration, base, seed, kind, threshold_s)
            if c is None:
                continue
            i = e2.RATES.index(rate)
            values.append(c['k'][i].sum() / c['n'][i].sum())
            fas.append(c['fa'][i])
            boots.append(self.share_draws(c, i))
        lo, hi = np.nanpercentile(np.nanmean(boots, axis=0), [2.5, 97.5])
        return dict(mean=np.mean(values), min=min(values), max=max(values), lo=lo, hi=hi, fa=np.mean(fas), fa_min=min(fas), fa_max=max(fas),
                    n=int(c['n'][0].sum()), k=np.mean([v for v in values]) * int(c['n'][0].sum()))

    def timing_auc(self, settings, base, kind):
        """mean within-run timing AUC over events (pooled over folds), seed mean, min-max, bootstrap over mazes"""
        seeds = r2.SEEDS if base in e2.SEEDED else [0]
        means, boots = [], []
        for seed in seeds:
            t = self.timing[self.timing.setting.isin(settings) & (self.timing.method == base) & (self.timing.seed == seed) & (self.timing.kind == kind)]
            if t.empty:
                continue
            s = t.groupby('world').auc.sum().reindex(self.worlds, fill_value=0).values
            n = t.groupby('world').size().reindex(self.worlds, fill_value=0).values.astype(float)
            means.append(s.sum() / n.sum())
            tot = n[self.draws].sum(axis=1)
            boots.append(np.where(tot > 0, s[self.draws].sum(axis=1) / np.maximum(tot, 1), np.nan))
        if not means:
            return None
        lo, hi = np.nanpercentile(np.nanmean(boots, axis=0), [2.5, 97.5])
        return dict(mean=np.mean(means), min=min(means), max=max(means), lo=lo, hi=hi, n=int(n.sum()), boot=np.nanmean(boots, axis=0))

    def fa_by_corruption(self, settings, calibration, base, rate):
        """false alarms per minute per corruption (seed mean)"""
        c = self.corr[self.corr.setting.isin(settings) & (self.corr.calibration == calibration) & (self.corr.method == base) & (self.corr.rate == rate)]
        per_seed = c.groupby(['seed', 'corruption']).apply(lambda g: g.false_alarms.sum() / g.minutes.sum(), include_groups=False)
        return per_seed.groupby('corruption').mean()


def pct(d, ci=False):
    if d is None:
        return 'not reached'
    s = f"{100 * d['mean']:.0f}%"
    if d['min'] != d['max']:
        s += f" ({100 * d['min']:.0f}-{100 * d['max']:.0f})"
    if ci:
        s += f" [{100 * d['lo']:.0f}-{100 * d['hi']:.0f}]"
    return s


def num(d):
    if d is None:
        return '-'
    s = f"{d['mean']:.2f}"
    if d['min'] != d['max']:
        s += f" ({d['min']:.2f}-{d['max']:.2f})"
    return s + f" [{d['lo']:.2f}-{d['hi']:.2f}]"


def main():
    T = Tables()
    main_set, out = ['main'], []
    # ---- Table 1 ----
    rows = ['| method | collisions warned >= 1 s early at 1 false alarm/min | at 2 false alarms/min | timing AUC, collisions (31) | timing AUC, close calls |', '|---|---|---|---|---|']
    csv = []
    for base in ORDER:
        c1 = T.matched(main_set, 'all', base, 'collision', 1.0, 1.0)
        c2 = T.matched(main_set, 'all', base, 'collision', 1.0, 2.0)
        t1 = T.timing_auc(main_set, base, 'collision')
        t2 = T.timing_auc(main_set, base, 'close_call')
        rows.append(f'| {NAMES[base]} | {pct(c1)} | {pct(c2)} | {num(t1)} | {num(t2)} |')
        csv.append(dict(method=base, at1=c1 and c1['mean'], at2=c2 and c2['mean'], timing_coll=t1 and t1['mean'], timing_cc=t2 and t2['mean']))
    out += ['## table 1 (main; share (min-max over seeds); timing AUC mean (min-max) [95% bootstrap over mazes])', '\n'.join(rows), '']
    pd.DataFrame(csv).to_csv(os.path.join(HERE, 'results_round2_table1.csv'), index=False)

    # ---- the same with the bootstrap interval of the share ----
    rows = ['| method | at 1 /min | at 2 /min | events used for timing (collisions / close calls) |', '|---|---|---|---|']
    for base in ORDER:
        c1 = T.matched(main_set, 'all', base, 'collision', 1.0, 1.0)
        c2 = T.matched(main_set, 'all', base, 'collision', 1.0, 2.0)
        t1 = T.timing_auc(main_set, base, 'collision')
        t2 = T.timing_auc(main_set, base, 'close_call')
        rows.append(f'| {NAMES[base]} | {pct(c1, True)} | {pct(c2, True)} | {t1 and t1["n"]} / {t2 and t2["n"]} |')
    out += ['## table 1b (share with 95% interval over mazes)', '\n'.join(rows), '']

    # ---- raw thresholds: share, reached false alarms, and false alarms per corruption ----
    for rate in (1.0, 2.0):
        rows = ['| method | collisions warned >= 1 s (count) | FA/min reached | ' + ' | '.join(SHORT[c] for c in CORRUPTIONS) + ' |', '|---|---|---|' + '---|' * len(CORRUPTIONS)]
        for base in ORDER:
            d = T.raw(main_set, 'all', base, 'collision', 1.0, rate)
            f = T.fa_by_corruption(main_set, 'all', base, rate)
            rows.append(f"| {NAMES[base]} | {pct(d)} ({d['k']:.1f}/{d['n']}) | {d['fa']:.2f} ({d['fa_min']:.2f}-{d['fa_max']:.2f}) | "
                        + ' | '.join(f'{f.get(c, np.nan):.2f}' for c in CORRUPTIONS) + ' |')
        out += [f'## table 2: thresholds chosen for {rate:g} false alarms/min (raw, not interpolated); false alarms per minute per corruption', '\n'.join(rows), '']

    # ---- timing: is ours better than OOD and than corruption-only? paired bootstrap over mazes of the AUC difference ----
    rows = ['| timing AUC, ours minus ... | collisions | close calls |', '|---|---|---|']
    for ours in ['pic', 'sig']:
        for other in ['ood_vib', 'ood_ae', 'corr_only']:
            cells = []
            for kind in ['collision', 'close_call']:
                a, b = T.timing_auc(main_set, ours, kind), T.timing_auc(main_set, other, kind)
                diff = a['boot'] - b['boot']
                lo, hi = np.nanpercentile(diff, [2.5, 97.5])
                cells.append(f"{a['mean'] - b['mean']:+.2f} [{lo:+.2f} to {hi:+.2f}]")
            rows.append(f'| {NAMES[ours]} - {NAMES[other]} | ' + ' | '.join(cells) + ' |')
    out += ['## timing differences (mean AUC difference [95% interval over mazes])', '\n'.join(rows), '']

    # ---- close calls matched ----
    rows = ['| method | close calls warned >= 1 s early at 1 /min | at 2 /min |', '|---|---|---|']
    for base in ORDER:
        rows.append(f"| {NAMES[base]} | {pct(T.matched(main_set, 'all', base, 'close_call', 1.0, 1.0))} | {pct(T.matched(main_set, 'all', base, 'close_call', 1.0, 2.0))} |")
    out += ['## close calls (127), matched false alarms', '\n'.join(rows), '']

    # ---- held-out corruptions ----
    held = [f'loco_{c}' for c in pv.DANGER_CORRUPTIONS]
    for calibration, label in [('exclude', 'A: threshold from validation runs WITHOUT the held-out corruption'), ('same', 'B: threshold from validation runs OF the held-out corruption')]:
        for rate in (1.0, 2.0):
            rows = ['| method | collisions warned >= 1 s (count) | FA/min reached | timing AUC collisions | timing AUC close calls |', '|---|---|---|---|---|']
            for base in ORDER:
                d = T.raw(held, calibration, base, 'collision', 1.0, rate)
                t1 = T.timing_auc(held, base, 'collision')
                t2 = T.timing_auc(held, base, 'close_call')
                rows.append(f"| {NAMES[base]} | {pct(d)} ({d['k']:.1f}/{d['n']}) | {d['fa']:.2f} ({d['fa_min']:.2f}-{d['fa_max']:.2f}) | {num(t1)} | {num(t2)} |")
            out += [f'## held-out corruptions pooled (30 collisions), {label}, target {rate:g}/min', '\n'.join(rows), '']
    # per corruption, B at target 1
    for calibration in ('exclude',):
        rows = ['| held-out | method | collisions warned (count) | FA/min on it | timing AUC collisions |', '|---|---|---|---|---|']
        for c in pv.DANGER_CORRUPTIONS:
            for base in ORDER:
                d = T.raw([f'loco_{c}'], calibration, base, 'collision', 1.0, 1.0)
                t1 = T.timing_auc([f'loco_{c}'], base, 'collision')
                rows.append(f"| {c} | {NAMES[base]} | {pct(d)} ({d['k']:.1f}/{d['n']}) | {d['fa']:.2f} | {num(t1)} |")
        out += ['## per held-out corruption, A, target 1/min', '\n'.join(rows), '']

    # ---- held-out corruptions at the SAME false-alarm rate (interpolated) ----
    for calibration, label in [('exclude', 'A'), ('same', 'B')]:
        rows = ['| method | collisions warned >= 1 s at 2 /min | at 4 /min |', '|---|---|---|']
        for base in ORDER:
            rows.append(f"| {NAMES[base]} | {pct(T.matched(held, calibration, base, 'collision', 1.0, 2.0))} | {pct(T.matched(held, calibration, base, 'collision', 1.0, 4.0))} |")
        out += [f'## held-out corruptions pooled, {label}, matched false-alarm rates', '\n'.join(rows), '']

    # ---- where do the catches come from? (target 2/min, seed mean): reduced_fov collisions (14) vs all others (17) ----
    rows = ['| method | reduced_fov collisions warned (of 14) | other collisions warned (of 17) |', '|---|---|---|']
    for base in ORDER:
        e = T.events[(T.events.setting == 'main') & (T.events.method == base) & (T.events.rate == 2.0) & (T.events.kind == 'collision')]
        warned = e[e.lead_s >= 1.0 - 1e-9].assign(group=lambda d: np.where(d.corruption == 'reduced_fov', 'rf', 'other'))
        counts = warned.groupby(['seed', 'group']).size().unstack(fill_value=0).reindex(columns=['rf', 'other'], fill_value=0).mean()
        rows.append(f"| {NAMES[base]} | {counts['rf']:.1f} | {counts['other']:.1f} |")
    out += ['## collisions warned >= 1 s early by group (thresholds for 2 /min)', '\n'.join(rows), '']

    # ---- sanity: do the OOD models see the corruptions? AUC of the picture score, corrupted (severity 4-5) vs clean-run pictures, test folds ----
    from scipy.stats import rankdata
    data = pv.Data()
    meta = data.meta
    rows = ['| OOD model | ' + ' | '.join(SHORT[c] for c in CORRUPTIONS[1:]) + ' |', '|---|' + '---|' * (len(CORRUPTIONS) - 1)]
    for base in ['ood_vib', 'ood_ae']:
        values = {c: [] for c in CORRUPTIONS[1:]}
        for seed in r2.SEEDS:
            for fold in range(5):
                idx = np.where(meta.fold.values == fold)[0]
                z = np.load(os.path.join(r2.SCORES2, f'main__{base}_s{seed}__fold{fold}.npz'))['test']
                corruption, severity = meta.corruption.values[idx], meta.severity.values[idx]
                clean = z[corruption == 'clean']
                for c in CORRUPTIONS[1:]:
                    bad = z[(corruption == c) & (severity >= 4)]
                    ranks = rankdata(np.concatenate([bad, clean]))
                    values[c].append((ranks[:len(bad)].sum() - len(bad) * (len(bad) + 1) / 2) / (len(bad) * len(clean)))
        rows.append(f'| {NAMES[base]} | ' + ' | '.join(f'{np.mean(values[c]):.2f}' for c in CORRUPTIONS[1:]) + ' |')
    out += ['## sanity: AUC of the OOD score, corrupted pictures (severity 4-5) vs pictures of clean runs (0.5 = blind, 1 = perfect)', '\n'.join(rows), '']

    text = '\n'.join(out)
    open(os.path.join(HERE, 'tables.md'), 'w', encoding='utf-8').write(text)
    print(text)


if __name__ == '__main__':
    main()
