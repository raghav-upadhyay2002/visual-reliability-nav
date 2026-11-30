"""Round 5: tables of the fresh test.   python eval/predictor_vs_ood/round5/make_fresh.py     -> tables_fresh.md

Reads cache/eval_fresh.pkl (fresh_test.py evaluate). Collisions and close calls next to each other, false alarms per minute reached,
paired differences (ours minus OOD-KL / OOD-AE / Corruption-only; bootstrap over the 20 mazes, same draw for both methods).
'matched' = both methods at exactly the same false-alarm rate (interpolated); 'raw' = the other method never reaches that rate, so it
is compared at the thresholds chosen for it, which lets it run at MORE false alarms (favours it).
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r5_common as r5                       # noqa: E402

r2, r4 = r5.r2, r5.r4
sys.path.insert(0, os.path.join(r5.HERE, '..', 'round4'))
import make_round4 as m4                     # noqa: E402

import evaluate_round2 as e2                 # noqa: E402
import make_round2 as m2                     # noqa: E402

PICKLE = os.path.join(r5.CACHE5, 'eval_fresh.pkl')
CORRUPTIONS = ['reduced_fov', 'occlusion', 'motion_blur']


class Fresh4(m4.Paired4):
    def raw_ev(self, settings, calibration, base, kind, rate, ev_filter=None):
        """share warned >= 1 s early at the thresholds chosen for `rate` (seed mean), k and n of the events, false alarms/min reached"""
        seeds = r2.SEEDS if base in e2.SEEDED else [0]
        shares, fas, ks, ns = [], [], [], []
        for seed in seeds:
            c = self.curve(settings, calibration, base, seed, kind, 1.0, ev_filter)
            if c is None:
                return None
            i = e2.RATES.index(rate)
            ks.append(c['k'][i].sum())
            ns.append(c['n'][i].sum())
            shares.append(ks[-1] / ns[-1] if ns[-1] else np.nan)
            fas.append(c['fa'][i])
        return dict(mean=np.mean(shares), k=np.mean(ks), n=int(ns[0]), fa=np.mean(fas))


def cell(d):
    return 'n/a' if d is None or not d['n'] else f"{100 * d['mean']:.0f}% ({d['k']:.1f}/{d['n']})"


def main():
    e2.SEEDED = r4.SEEDED
    T = Fresh4(PICKLE)
    out = []
    # ---- main table, all corruptions of the new runs, and per corruption ----
    for label, ev_filter in [('all new runs (reduced_fov, occlusion, motion_blur at severities 4-5)', None)] + \
            [(c, (lambda c: lambda e: e.corruption == c)(c)) for c in CORRUPTIONS]:
        rows = ['| method | collisions warned >= 1 s at 1 /min | at 2 /min | close calls warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | timing AUC collisions | timing AUC close calls |', '|---|---|---|---|---|---|---|---|']
        for base in m4.ORDER:
            r = {(k, rate): T.raw_ev(['fresh'], 'all', base, k, rate, ev_filter) for k in ('collision', 'close_call') for rate in (1.0, 2.0)}
            t = {k: T.timing_auc(['fresh'], base, k) for k in ('collision', 'close_call')}
            f1, f2 = r[('collision', 1.0)], r[('collision', 2.0)]
            rows.append(f"| {m4.NAMES[base]} | {cell(r[('collision', 1.0)])} | {cell(r[('collision', 2.0)])} | {cell(r[('close_call', 1.0)])} | {cell(r[('close_call', 2.0)])} | "
                        f"{f1['fa']:.2f} / {f2['fa']:.2f} | {m2.num(t['collision'])} | {m2.num(t['close_call'])} |")
        out += [f'## fresh test, main setting: {label}', '\n'.join(rows), '']
    # ---- paired differences ----
    rows = ['| events | ours minus | 1 /min | 2 /min |', '|---|---|---|---|']
    for kind in ('collision', 'close_call'):
        for ours in m4.OURS:
            for other in ['ood_vib', 'ood_ae', 'corr_only']:
                cells = []
                for target in (1.0, 2.0):
                    d = T.difference(['fresh'], 'all', ours, other, target, None, kind)
                    cells.append(f"{100 * d['diff']:+.0f} [{100 * d['lo']:+.0f},{100 * d['hi']:+.0f}]" + ('' if d['mode'] == 'matched' else ' raw'))
                rows.append(f"| {kind} | {m4.NAMES[ours]} - {m4.NAMES[other]} | {cells[0]} | {cells[1]} |")
    out += ['## fresh test, paired differences (percentage points warned >= 1 s early; [95% over mazes])', '\n'.join(rows), '']
    text = '\n'.join(out)
    open(os.path.join(r5.HERE, 'tables_fresh.md'), 'w', encoding='utf-8').write(text)
    print(text)
    # ---- held-out corruptions, pooled and per corruption (make_round4 tables on the new runs) ----
    sets = [(c, [f'fresh_loco_{c}']) for c in CORRUPTIONS] + [('pooled over the three', [f'fresh_loco_{c}' for c in CORRUPTIONS])]
    r4.HERE = r5.HERE                                  # (make_round4 writes next to r4.HERE)
    m4.main(PICKLE, 'tables_fresh_heldout.md', sets)


if __name__ == '__main__':
    main()
