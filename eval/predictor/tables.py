"""Step 4: the tables of the fresh test (reads cache/eval_fresh.pkl, made by evaluate.py alarms).

    python eval/predictor/tables.py      -> results/tables_fresh.md, results/tables_fresh_heldout.md

Shares are the mean over the seeds; intervals are 95% bootstraps over the 20 mazes (2,000 draws, the same draws for
both methods of a difference). 'matched' = both methods at exactly the same false-alarm rate (interpolated); 'raw' =
the other method never reaches that rate, so it is compared at the thresholds chosen for it, which lets it run at MORE
false alarms (favours it).
"""

import os
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c                           # noqa: E402
import evaluate as ev                        # noqa: E402

N_BOOT = 2000
NAMES = {'random': 'Random', 'blocked': 'Blocked rule (wall_ahead_m)', 'corr_only': 'Corruption-only (oracle, constant per run)',
         'ood_vib': 'OOD-KL (VIB)', 'ood_ae': 'OOD-AE', 'pic_cc_H3': 'Ours: picture only', 'sig_cc_H3': 'Ours: picture + signals'}
OTHERS = ['ood_vib', 'ood_ae', 'corr_only']
HEADER = ('| method | collisions warned >= 1 s at 1 /min | at 2 /min | {} | timing AUC collisions | timing AUC close calls |\n'
          '|---|---|---|---|---|---|---|---|')


class Tables:
    def __init__(self, pickle_path):
        self.rates, self.events, self.corr, self.timing = pd.read_pickle(pickle_path)
        self.worlds = sorted(c.Pictures(c.OLD).meta.world.unique())
        self.draws = np.random.default_rng(7).integers(0, len(self.worlds), size=(N_BOOT, len(self.worlds)))

    def per_world(self, events, mask):
        return events[mask].groupby('world').size().reindex(self.worlds, fill_value=0).values.astype(float)

    def curve(self, settings, calibration, method, seed, kind, event_filter=None):
        """for every target rate: false alarms/min reached, and events (n) and events warned >= 1 s early (k) per maze"""
        def select(table, rate):
            return table[table.setting.isin(settings) & (table.calibration == calibration) & (table.method == method)
                         & (table.seed == seed) & (table.rate == rate)]
        fa, n, k = [], [], []
        for rate in ev.RATES:
            r = select(self.rates, rate)
            e = select(self.events, rate)
            e = e[e.kind == kind]
            if event_filter is not None:
                e = e[event_filter(e)]
            if r.empty:
                return None
            fa.append(r.test_false_alarms.sum() / r.test_minutes.sum())
            n.append(self.per_world(e, e.lead_s >= -1))
            k.append(self.per_world(e, e.lead_s >= 1.0 - 1e-9))
        return dict(fa=np.array(fa), n=np.array(n), k=np.array(k))

    def share_draws(self, curve, i):
        total = curve['n'][i][self.draws].sum(axis=1)
        return np.where(total > 0, curve['k'][i][self.draws].sum(axis=1) / np.maximum(total, 1), np.nan)

    @staticmethod
    def seeds_of(method):
        return c.SEEDS if method in c.SEEDED else [0]

    def raw(self, settings, calibration, method, kind, rate, event_filter=None):
        """share warned at the thresholds chosen for the target `rate`, with the false alarms/min really reached"""
        shares, k, n, fa, boots = [], [], [], [], []
        for seed in self.seeds_of(method):
            curve = self.curve(settings, calibration, method, seed, kind, event_filter)
            if curve is None:
                return None
            i = ev.RATES.index(rate)
            k.append(curve['k'][i].sum())
            n.append(curve['n'][i].sum())
            shares.append(k[-1] / n[-1] if n[-1] else np.nan)
            fa.append(curve['fa'][i])
            boots.append(self.share_draws(curve, i))
        return dict(mean=np.mean(shares), k=np.mean(k), n=int(n[0]), fa=np.mean(fa), boot=np.nanmean(boots, axis=0) if n[0] else None)

    def matched(self, settings, calibration, method, kind, target, event_filter=None):
        """(share, its bootstrap draws) at exactly `target` false alarms/min (interpolated against log rate);
        None if fewer than 3 seeds reach that rate"""
        values, boots = [], []
        for seed in self.seeds_of(method):
            curve = self.curve(settings, calibration, method, seed, kind, event_filter)
            if curve is None:
                continue
            order = np.argsort(curve['fa'])
            fa = curve['fa'][order]
            if target < fa.min() or target > fa.max():
                continue
            x = np.log(np.maximum(fa, 0.01))
            values.append(np.interp(np.log(target), x, [curve['k'][i].sum() / curve['n'][i].sum() for i in order]))
            boot = np.array([self.share_draws(curve, i) for i in order]).T
            boots.append(np.array([np.interp(np.log(target), x, row) for row in boot]))
        if len(values) < (3 if method in c.SEEDED else 1):
            return None
        return dict(mean=np.mean(values), boot=np.nanmean(boots, axis=0))

    def difference(self, settings, calibration, ours, other, target, kind):
        """ours minus other, paired over mazes"""
        a = self.matched(settings, calibration, ours, kind, target)
        b = self.matched(settings, calibration, other, kind, target)
        mode = 'matched'
        if a is None or b is None:
            mode = 'raw'
            a, b = (self.raw(settings, calibration, m, kind, target) for m in (ours, other))
        if a['boot'] is None or b['boot'] is None or np.isnan(a['mean']):        # no such events
            return None
        lo, hi = np.nanpercentile(a['boot'] - b['boot'], [2.5, 97.5])
        return dict(mode=mode, diff=a['mean'] - b['mean'], lo=lo, hi=hi)

    def timing_auc(self, settings, method, kind):
        """mean within-run timing AUC over events: seed mean, min-max over seeds, bootstrap over mazes"""
        means, boots = [], []
        for seed in self.seeds_of(method):
            t = self.timing[self.timing.setting.isin(settings) & (self.timing.method == method)
                            & (self.timing.seed == seed) & (self.timing.kind == kind)]
            if t.empty:
                continue
            s = t.groupby('world').auc.sum().reindex(self.worlds, fill_value=0).values
            n = t.groupby('world').size().reindex(self.worlds, fill_value=0).values.astype(float)
            means.append(s.sum() / n.sum())
            total = n[self.draws].sum(axis=1)
            boots.append(np.where(total > 0, s[self.draws].sum(axis=1) / np.maximum(total, 1), np.nan))
        if not means:
            return None
        lo, hi = np.nanpercentile(np.nanmean(boots, axis=0), [2.5, 97.5])
        return dict(mean=np.mean(means), min=min(means), max=max(means), lo=lo, hi=hi)


def share(d):
    return 'n/a' if d is None or not d['n'] else f"{100 * d['mean']:.0f}% ({d['k']:.1f}/{d['n']})"


def auc_text(d):
    if d is None:
        return '-'
    spread = f" ({d['min']:.2f}-{d['max']:.2f})" if d['min'] != d['max'] else ''
    return f"{d['mean']:.2f}{spread} [{d['lo']:.2f}-{d['hi']:.2f}]"


def difference_text(d):
    if d is None:
        return 'n/a'
    return f"{100 * d['diff']:+.0f} [{100 * d['lo']:+.0f},{100 * d['hi']:+.0f}]" + ('' if d['mode'] == 'matched' else ' raw')


def fresh_tables(t):
    """main setting: all new runs and per corruption, then paired differences"""
    out = []
    sections = [('all new runs (reduced_fov, occlusion, motion_blur at severities 4-5)', None)]
    sections += [(k, lambda e, k=k: e.corruption == k) for k in c.FRESH_CORRUPTIONS]
    for label, event_filter in sections:
        rows = [HEADER.format('close calls warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2)')]
        for method in c.METHODS:
            r = {(kind, rate): t.raw(['fresh'], 'all', method, kind, rate, event_filter)
                 for kind in ('collision', 'close_call') for rate in (1.0, 2.0)}
            auc = {kind: t.timing_auc(['fresh'], method, kind) for kind in ('collision', 'close_call')}
            cells = [share(r[(kind, rate)]) for kind in ('collision', 'close_call') for rate in (1.0, 2.0)]
            fa = f"{r[('collision', 1.0)]['fa']:.2f} / {r[('collision', 2.0)]['fa']:.2f}"
            rows.append(f"| {NAMES[method]} | " + ' | '.join(cells) + f" | {fa} | {auc_text(auc['collision'])} | {auc_text(auc['close_call'])} |")
        note = [] if event_filter is None else ['Note: the two timing AUC columns here are over ALL new runs, not only this corruption.', '']
        out += [f'## fresh test, main setting: {label}', ''] + note + ['\n'.join(rows), '']
    rows = ['| events | ours minus | 1 /min | 2 /min |\n|---|---|---|---|']
    for kind in ('collision', 'close_call'):
        for ours in c.OURS:
            for other in OTHERS:
                cells = [difference_text(t.difference(['fresh'], 'all', ours, other, target, kind)) for target in (1.0, 2.0)]
                rows.append(f'| {kind} | {NAMES[ours]} - {NAMES[other]} | ' + ' | '.join(cells) + ' |')
    out += ['## fresh test, paired differences (percentage points warned >= 1 s early; [95% over mazes])', '', '\n'.join(rows), '']
    return '\n'.join(out)


def heldout_tables(t):
    """corruptions left out of training: per corruption and pooled, both threshold rules, paired differences"""
    sets = [(k, [f'fresh_loco_{k}']) for k in c.FRESH_CORRUPTIONS]
    sets.append(('pooled over the three', [s[0] for _, s in sets]))
    out = []
    for calibration, label in [('exclude', 'A (threshold without the held-out corruption)'), ('same', 'B (threshold from the held-out corruption)')]:
        for name, settings in sets:
            rows = [HEADER.format('FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min')]
            for method in c.METHODS:
                coll = [t.raw(settings, calibration, method, 'collision', rate) for rate in (1.0, 2.0)]
                close = [t.raw(settings, calibration, method, 'close_call', rate) for rate in (1.0, 2.0)]
                rows.append(f"| {NAMES[method]} | {share(coll[0])} | {share(coll[1])} | {coll[0]['fa']:.2f} / {coll[1]['fa']:.2f} | "
                            f"{share(close[0])} | {share(close[1])} | {auc_text(t.timing_auc(settings, method, 'collision'))} | "
                            f"{auc_text(t.timing_auc(settings, method, 'close_call'))} |")
            out += [f'## {name}, calibration {label}', '', '\n'.join(rows), '']
    rows = ['| held-out | calibration | events | ours minus | 1 /min | 2 /min |\n|---|---|---|---|---|---|']
    for calibration in ('exclude', 'same'):
        for name, settings in sets:
            for kind in ('collision', 'close_call'):
                for ours in c.OURS:
                    for other in OTHERS:
                        cells = [difference_text(t.difference(settings, calibration, ours, other, target, kind)) for target in (1.0, 2.0)]
                        rows.append(f'| {name} | {calibration} | {kind} | {NAMES[ours]} - {NAMES[other]} | ' + ' | '.join(cells) + ' |')
    out += ['## paired differences (percentage points warned >= 1 s early; [95% over mazes]; raw = compared at the thresholds chosen for the target)',
            '', '\n'.join(rows), '']
    return '\n'.join(out)


def main(pickle_path=ev.EVAL_PICKLE, out=c.OUT):
    warnings.filterwarnings('ignore', category=RuntimeWarning)     # (no events in a subset: shown as n/a)
    t = Tables(pickle_path)
    for name, text in [('tables_fresh.md', fresh_tables(t)), ('tables_fresh_heldout.md', heldout_tables(t))]:
        with open(os.path.join(out, name), 'w', encoding='utf-8') as f:
            f.write(text)
        print(f'written {os.path.join(out, name)}')


if __name__ == '__main__':
    main()
