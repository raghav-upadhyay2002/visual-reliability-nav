"""Step 4: tables and the plot for RESULTS.md (reads cache/eval_main.pkl, cache/eval_loco.pkl, cache/training_log.csv).

  python eval/predictor_vs_ood/make_results.py          -> tables.md, results_summary.csv, collisions_caught.png
Error bars: bootstrap over MAZES (20 mazes drawn with replacement, 2000 times; the models are not retrained).
"""

import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt              # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pvo_common as pv                      # noqa: E402
import run_experiments as rx                 # noqa: E402

HERE = pv.HERE
RATES = [0.5, 1.0, 2.0]
NAMES = {'random': 'Random warnings', 'blocked': 'Blocked rule (wall_ahead_m)', 'ood_vib': 'OOD-KL (VIB, clean only)',
         'ood_ae': 'OOD-AE (clean only)', 'pic': 'Ours: picture only', 'sig': 'Ours: picture + robot signals'}
ORDER = ['random', 'blocked', 'ood_vib', 'ood_ae', 'pic', 'sig']
N_BOOT = 2000


def method_id(kind, chosen, horizon):
    if kind in ('pic', 'sig'):
        return f'{kind}_{"coll" if chosen[kind] == "collision" else "cc"}_H{horizon}'
    return kind


def share_with_ci(ev, threshold_s, worlds, rng):
    """share of events with lead >= threshold, bootstrap 95% interval over mazes. ev: rows of one method / rate / kind."""
    n = ev.groupby('world').size().reindex(worlds, fill_value=0).values.astype(float)
    k = ev[ev.lead_s >= threshold_s - 1e-9].groupby('world').size().reindex(worlds, fill_value=0).values.astype(float)
    point = k.sum() / n.sum() if n.sum() else np.nan
    draws = rng.integers(0, len(worlds), size=(N_BOOT, len(worlds)))
    totals = n[draws].sum(axis=1)
    shares = np.where(totals > 0, k[draws].sum(axis=1) / np.maximum(totals, 1), np.nan)
    lo, hi = np.nanpercentile(shares, [2.5, 97.5])
    return point, lo, hi, int(k.sum()), int(n.sum())


def summarise(rates, events, setting_filter, horizon, kind, chosen, threshold_s, worlds, only_worlds=None, label_kind=None):
    """One row per method and false-alarm rate."""
    rng = np.random.default_rng(0)
    rows = []
    for kind_name in ORDER:
        mid = method_id(kind_name, chosen, horizon)
        for rate in RATES + [0.25, 4.0]:
            r = rates[(rates.method == mid) & (rates.horizon == horizon) & (rates.rate == rate) & setting_filter(rates)]
            if r.empty:
                continue
            e = events[(events.method == mid) & (events.horizon == horizon) & (events.rate == rate) & (events.kind == kind)
                       & setting_filter(events)]
            if only_worlds is not None:
                e = e[e.world.isin(only_worlds)]
            share, lo, hi, k, n = share_with_ci(e, threshold_s, worlds, rng)
            caught = e[e.lead_s > 0]
            rows.append(dict(method=kind_name, name=NAMES[kind_name], rate=rate, share=share, lo=lo, hi=hi, k=k, n=n,
                             caught_any=len(caught), median_lead_s=caught.lead_s.median() if len(caught) else np.nan,
                             test_fa_per_min=r.test_false_alarms.sum() / r.test_minutes.sum(),
                             test_minutes=r.test_minutes.sum()))
    return pd.DataFrame(rows)


def fmt_cell(row):
    return f'{100 * row.share:.0f}% ({row.k}/{row.n}); {100 * row.lo:.0f}-{100 * row.hi:.0f}%; median {row.median_lead_s:.1f} s'


def md_table(df, rates=RATES):
    lines = ['| method | ' + ' | '.join(f'{r:g} false alarms / min' for r in rates) + ' |', '|---|' + '---|' * len(rates)]
    for kind_name in ORDER:
        part = df[df.method == kind_name].set_index('rate')
        cells = [fmt_cell(part.loc[r]) if r in part.index else '-' for r in rates]
        lines.append(f'| {NAMES[kind_name]} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)


def fa_table(df):
    lines = ['| method | ' + ' | '.join(f'target {r:g}' for r in RATES) + ' |', '|---|' + '---|' * len(RATES)]
    for kind_name in ORDER:
        part = df[df.method == kind_name].set_index('rate')
        lines.append(f'| {NAMES[kind_name]} | ' + ' | '.join(f'{part.loc[r].test_fa_per_min:.2f}' if r in part.index else '-' for r in RATES) + ' |')
    return '\n'.join(lines)


def matched_table(rates, events, chosen, worlds, kind='collision', threshold_s=1.0, targets=(0.5, 1.0, 2.0), horizon=2, sel=None):
    """Share of events warned >= threshold_s early at EXACTLY the given false alarms per minute: each method's curve
    (5 points: share against the false alarms per minute it really reached on the test runs) is interpolated
    (straight line against log false-alarm rate). Outside the range the method reached: NaN. Bootstrap over mazes."""
    rng = np.random.default_rng(5)
    draws = rng.integers(0, len(worlds), size=(N_BOOT, len(worlds)))
    rows = []
    for kind_name in ORDER:
        mid = method_id(kind_name, chosen, horizon)
        fa, point, boot = [], [], []
        for rate in sorted(rates.rate.unique()):
            r = rates[(rates.method == mid) & (rates.horizon == horizon) & (rates.rate == rate)]
            e = events[(events.method == mid) & (events.horizon == horizon) & (events.rate == rate) & (events.kind == kind)]
            if r.empty or e.empty:
                continue
            n = e.groupby('world').size().reindex(worlds, fill_value=0).values.astype(float)
            k = e[e.lead_s >= threshold_s - 1e-9].groupby('world').size().reindex(worlds, fill_value=0).values.astype(float)
            tot = n[draws].sum(axis=1)
            fa.append(r.test_false_alarms.sum() / r.test_minutes.sum())
            point.append(k.sum() / n.sum())
            boot.append(np.where(tot > 0, k[draws].sum(axis=1) / np.maximum(tot, 1), np.nan))
        order = np.argsort(fa)
        fa, point, boot = np.array(fa)[order], np.array(point)[order], np.array(boot)[:, order] if False else np.array(boot).T[:, order]
        for target in targets:
            if len(fa) < 2 or target < fa.min() or target > fa.max():
                rows.append(dict(method=kind_name, target=target, share=np.nan, lo=np.nan, hi=np.nan, fa_min=fa.min() if len(fa) else np.nan, fa_max=fa.max() if len(fa) else np.nan))
                continue
            x = np.log(np.maximum(fa, 0.01))
            value = np.interp(np.log(target), x, point)
            b = np.array([np.interp(np.log(target), x, row) for row in boot])
            lo, hi = np.nanpercentile(b, [2.5, 97.5])
            rows.append(dict(method=kind_name, target=target, share=value, lo=lo, hi=hi, fa_min=fa.min(), fa_max=fa.max()))
    return pd.DataFrame(rows)


def matched_md(df, targets=(0.5, 1.0, 2.0)):
    lines = ['| method | ' + ' | '.join(f'{t:g} false alarms / min' for t in targets) + ' |', '|---|' + '---|' * len(targets)]
    for kind_name in ORDER:
        p = df[df.method == kind_name].set_index('target')
        cells = []
        for t in targets:
            r = p.loc[t]
            cells.append(f'{100 * r.share:.0f}% ({100 * r.lo:.0f}-{100 * r.hi:.0f}%)' if np.isfinite(r.share) else f'not reached (it ran {r.fa_min:.1f}-{r.fa_max:.1f})')
        lines.append(f'| {NAMES[kind_name]} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)


def main():
    data = pv.Data()
    chosen = rx.chosen_kinds()
    worlds = sorted(data.meta.world.unique())
    test_worlds = [w for w in worlds if w.startswith('test_')]
    rates_m, events_m, corr_m = pd.read_pickle(os.path.join(pv.CACHE, 'eval_main.pkl'))
    out = ['<!-- generated by make_results.py -->', f'labels chosen by validation (collision AUC, H=2): {chosen}\n']
    allsel = lambda d: np.ones(len(d), bool)                                   # noqa: E731

    # ---- main table: collisions, H = 2 s, warned >= 1 s early ----
    main_tab = summarise(rates_m, events_m, allsel, 2, 'collision', chosen, 1.0, worlds)
    out += ['## main (H=2, collisions warned >= 1 s early)', md_table(main_tab), '', 'test false alarms per minute actually reached:', fa_table(main_tab), '']
    main_tab.to_csv(os.path.join(HERE, 'results_main.csv'), index=False)
    matched = matched_table(rates_m, events_m, chosen, worlds)
    matched.to_csv(os.path.join(HERE, 'results_main_matched.csv'), index=False)
    out += ['## main, matched false-alarm rates (interpolated), collisions >= 1 s early', matched_md(matched), '']
    # same, warned >= 0.5 s and >= 2 s early
    for t in (0.5, 2.0):
        out += [f'## main (H=2, collisions warned >= {t} s early)', md_table(summarise(rates_m, events_m, allsel, 2, 'collision', chosen, t, worlds)), '']
    # original test mazes only
    out += ['## original test mazes only (H=2, collisions >= 1 s early)',
            md_table(summarise(rates_m, events_m, allsel, 2, 'collision', chosen, 1.0, test_worlds, only_worlds=test_worlds)), '']
    # close calls
    out += ['## close calls (H=2, >= 1 s early, thresholds from collision false alarms)',
            md_table(summarise(rates_m, events_m, allsel, 2, 'close_call', chosen, 1.0, worlds)), '']
    # other horizons at 1 FA/min
    lines = ['| method | H=1 s: >= 0.5 s early | H=2 s: >= 1 s early | H=3 s: >= 1 s early | H=3 s: >= 2 s early |', '|---|---|---|---|---|']
    tabs = {(h, t): summarise(rates_m, events_m, allsel, h, 'collision', chosen, t, worlds) for h, t in [(1, 0.5), (2, 1.0), (3, 1.0), (3, 2.0)]}
    for kind_name in ORDER:
        cells = []
        for key in [(1, 0.5), (2, 1.0), (3, 1.0), (3, 2.0)]:
            p = tabs[key]
            p = p[(p.method == kind_name) & (p.rate == 1.0)]
            cells.append(f'{100 * p.share.iloc[0]:.0f}% ({p.k.iloc[0]}/{p.n.iloc[0]})' if len(p) else '-')
        lines.append(f'| {NAMES[kind_name]} | ' + ' | '.join(cells) + ' |')
    out += ['## other horizons, collisions, 1 false alarm / min', '\n'.join(lines), '']
    # both labels, all horizons, validation AUC
    log = pd.read_csv(rx.LOG)
    log = log[log.setting == 'main']
    out += ['## validation AUC for collisions by label type and horizon (mean of 5 folds)',
            log.groupby(['method']).val_auc_collision.mean().round(3).to_string(), '']

    # ---- false alarms by corruption (1 FA/min, main, H=2) ----
    c = corr_m[(corr_m.horizon == 2) & (corr_m.rate == 1.0)].copy()
    c['mid'] = c.method
    lines = ['| method | ' + ' | '.join(pv.cc.CORRUPTIONS) + ' |', '|---|' + '---|' * len(pv.cc.CORRUPTIONS)]
    for kind_name in ORDER:
        mid = method_id(kind_name, chosen, 2)
        p = c[c.method == mid].groupby('corruption').apply(lambda g: g.false_alarms.sum() / g.minutes.sum(), include_groups=False)
        lines.append(f'| {NAMES[kind_name]} | ' + ' | '.join(f'{p.get(k, np.nan):.2f}' for k in pv.cc.CORRUPTIONS) + ' |')
    out += ['## test false alarms per minute by corruption (target 1 / min, main, H=2)', '\n'.join(lines), '']

    # ---- random-seed spread of the two predictors (H=2, target 1 and 2 FA/min) ----
    seeds_path = os.path.join(pv.CACHE, 'eval_seeds.pkl')
    if os.path.exists(seeds_path):
        rates_s, events_s, _ = pd.read_pickle(seeds_path)
        lines = ['| predictor | target | seed 0 (main) | seed 1 | seed 2 |', '|---|---|---|---|---|']
        for kind_name in ['pic', 'sig']:
            mid = method_id(kind_name, chosen, 2)
            for rate in (1.0, 2.0):
                cells = []
                for seed in (0, 1, 2):
                    r, e = (rates_m, events_m) if seed == 0 else (rates_s[rates_s.setting == f'seed{seed}'], events_s[events_s.setting == f'seed{seed}'])
                    r = r[(r.method == mid) & (r.horizon == 2) & (r.rate == rate)]
                    e = e[(e.method == mid) & (e.horizon == 2) & (e.rate == rate) & (e.kind == 'collision')]
                    cells.append(f'{(e.lead_s >= 1.0 - 1e-9).sum()}/{len(e)} at {r.test_false_alarms.sum() / r.test_minutes.sum():.2f} FA/min')
                lines.append(f'| {NAMES[kind_name]} | {rate:g} | ' + ' | '.join(cells) + ' |')
        out += ['## same predictor, 3 random seeds: collisions warned >= 1 s early (H=2)', '\n'.join(lines), '']

    # ---- collisions caught by corruption group (1 FA/min, H=2): where do the catches come from? ----
    lines = ['| method | reduced_fov collisions (14) | all other corruptions (17) |', '|---|---|---|']
    for kind_name in ORDER:
        mid = method_id(kind_name, chosen, 2)
        e = events_m[(events_m.method == mid) & (events_m.horizon == 2) & (events_m.rate == 1.0) & (events_m.kind == 'collision')]
        cells = []
        for sel in (e.corruption == 'reduced_fov', e.corruption != 'reduced_fov'):
            g = e[sel]
            cells.append(f'{(g.lead_s >= 1.0 - 1e-9).sum()}/{len(g)}')
        lines.append(f'| {NAMES[kind_name]} | ' + ' | '.join(cells) + ' |')
    out += ['## collisions warned >= 1 s early at 1 FA/min target, by corruption group', '\n'.join(lines), '']

    # ---- unseen corruptions: A = threshold from validation WITHOUT the held-out corruption, B = from validation runs OF it ----
    unseen_tabs = {}
    if os.path.exists(os.path.join(pv.CACHE, 'eval_loco.pkl')):
        rates_all, events_all, corr_all = pd.read_pickle(os.path.join(pv.CACHE, 'eval_loco.pkl'))
        for calibration, label in [('exclude', 'A: threshold from validation runs WITHOUT the held-out corruption'),
                                   ('same', 'B: threshold from validation runs OF the held-out corruption (false alarms matched)')]:
            rates_l = rates_all[rates_all.calibration == calibration]
            events_l = events_all[events_all.calibration == calibration]
            for kind in ['collision', 'close_call']:
                tabs = []
                for corruption in pv.DANGER_CORRUPTIONS:
                    sel = lambda d, c=corruption: (d.setting == f'loco_{c}').values                  # noqa: E731
                    t = summarise(rates_l, events_l, sel, 2, kind, chosen, 1.0, worlds)
                    t['heldout'] = corruption
                    tabs.append(t)
                t = pd.concat(tabs)
                lines = ['| held-out corruption | method | warned >= 1 s early | median lead | test false alarms / min on it |', '|---|---|---|---|---|']
                for corruption in pv.DANGER_CORRUPTIONS:
                    for kind_name in ORDER:
                        p = t[(t.heldout == corruption) & (t.method == kind_name) & (t.rate == 1.0)]
                        if len(p):
                            p = p.iloc[0]
                            lines.append(f'| {corruption} | {NAMES[kind_name]} | {100 * p.share:.0f}% ({p.k}/{p.n}) | {p.median_lead_s:.1f} s | {p.test_fa_per_min:.2f} |')
                out += [f'## unseen corruptions ({label}), {kind}s, 1 FA/min', '\n'.join(lines), '']
                rows = []
                for kind_name in ORDER:
                    for rate in RATES + [0.25, 4.0]:
                        p = t[(t.method == kind_name) & (t.rate == rate)]
                        if p.empty:
                            continue
                        mid = method_id(kind_name, chosen, 2)
                        ev = events_l[(events_l.kind == kind) & (events_l.horizon == 2) & (events_l.rate == rate) & (events_l.method == mid)]
                        share, lo, hi, k, n = share_with_ci(ev, 1.0, worlds, np.random.default_rng(1))
                        rr = rates_l[(rates_l.horizon == 2) & (rates_l.rate == rate) & (rates_l.method == mid)]
                        rows.append(dict(method=kind_name, name=NAMES[kind_name], rate=rate, share=share, lo=lo, hi=hi, k=k, n=n,
                                         median_lead_s=ev[ev.lead_s > 0].lead_s.median(),
                                         test_fa_per_min=rr.test_false_alarms.sum() / rr.test_minutes.sum()))
                pool = pd.DataFrame(rows)
                pool.to_csv(os.path.join(HERE, f'results_unseen_{calibration}_{kind}.csv'), index=False)
                unseen_tabs[(calibration, kind)] = pool
                lines = ['| method | ' + ' | '.join(f'target {r:g}' for r in RATES) + ' |', '|---|' + '---|' * len(RATES)]
                for kind_name in ORDER:
                    p = pool[pool.method == kind_name].set_index('rate')
                    lines.append(f'| {NAMES[kind_name]} | ' + ' | '.join(
                        f'{100 * p.loc[r].share:.0f}% ({p.loc[r].k}/{p.loc[r].n}); {100 * p.loc[r].lo:.0f}-{100 * p.loc[r].hi:.0f}%; median {p.loc[r].median_lead_s:.1f} s; FA {p.loc[r].test_fa_per_min:.2f}/min'
                        if r in p.index else '-' for r in RATES) + ' |')
                out += [f'## unseen corruptions pooled over the 4 held-out corruptions ({label[:1]}), {kind}s >= 1 s early', '\n'.join(lines), '']
    make_plot(main_tab, unseen_tabs)
    open(os.path.join(HERE, 'tables.md'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out))


def make_plot(main_tab, unseen_tabs):
    """collisions warned >= 1 s early vs the false alarms per minute really reached (target rates 0.25 ... 4)"""
    panels = [('maze folds, all corruptions (31 collisions)', main_tab)]
    if ('exclude', 'collision') in unseen_tabs:
        panels.append(('unseen corruptions, threshold chosen WITHOUT it (30 collisions)', unseen_tabs[('exclude', 'collision')]))
        panels.append(('unseen corruptions, threshold chosen ON its validation runs', unseen_tabs[('same', 'collision')]))
    fig, axes = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 4.2), squeeze=False)
    colors = {'random': '#999999', 'blocked': '#8c564b', 'ood_vib': '#1f77b4', 'ood_ae': '#17becf', 'pic': '#ff7f0e', 'sig': '#d62728'}
    for ax, (title, tab) in zip(axes[0], panels):
        for kind_name in ORDER:
            p = tab[tab.method == kind_name].sort_values('rate')
            if p.empty:
                continue
            x = p.test_fa_per_min.clip(lower=0.05)
            ax.plot(x, 100 * p.share, marker='o', color=colors[kind_name], label=NAMES[kind_name])
            ax.fill_between(x, 100 * p.lo, 100 * p.hi, color=colors[kind_name], alpha=0.08)
        ax.set_xscale('log')
        ax.set_xlabel('false alarms per minute reached on the test runs (log)')
        ax.set_ylabel('collisions warned >= 1 s early (%)')
        ax.set_title(title, fontsize=8)
        ax.set_ylim(0, 100)
        ax.grid(alpha=0.3)
    axes[0][0].legend(fontsize=6.5, loc='upper left')
    fig.suptitle('H = 2 s. Points = target rates 0.25, 0.5, 1, 2, 4 false alarms per minute; band = 95% bootstrap over mazes', fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'collisions_caught.png'), dpi=130)


if __name__ == '__main__':
    main()
