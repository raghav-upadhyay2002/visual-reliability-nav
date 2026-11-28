"""Round 4 tables (held-out corruptions with the frozen setup).   python eval/predictor_vs_ood/round4/make_round4.py -> tables.md

Per corruption and pooled over the four; collisions and close calls; paired differences (ours minus OOD-KL / OOD-AE /
Corruption-only) with a bootstrap over mazes (same draw for both methods). 'matched' = both at exactly the same false-alarm
rate (interpolated); 'raw' = the other method never reaches that rate, compared at the thresholds chosen for it (it then runs
at MORE false alarms, which favours it).
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r4_common as r4                       # noqa: E402

r2 = r4.r2
import evaluate_round2 as e2                 # noqa: E402
import make_round2 as m2                     # noqa: E402
import paired as pr                          # noqa: E402

OURS = ['pic_cc_H3', 'sig_cc_H3']
NAMES = dict(m2.NAMES, **r4.NAME)
ORDER = ['random', 'blocked', 'corr_only', 'ood_vib', 'ood_ae'] + OURS


class Paired4(pr.Paired):
    def difference(self, settings, calibration, ours, other, target, ev_filter=None, kind='collision'):
        a = self.matched_boot(settings, calibration, ours, target, ev_filter, kind)
        b = self.matched_boot(settings, calibration, other, target, ev_filter, kind)
        mode = 'matched'
        if a is None or b is None:
            a, b, mode = self.raw_boot(settings, calibration, ours, target, ev_filter, kind), self.raw_boot(settings, calibration, other, target, ev_filter, kind), 'raw'
        lo, hi = np.nanpercentile(a[1] - b[1], [2.5, 97.5])
        return dict(mode=mode, share_ours=a[0], share_other=b[0], diff=a[0] - b[0], lo=lo, hi=hi, fa_ours=a[2], fa_other=b[2])


def cell(d):
    return f"{100 * d['mean']:.0f}% ({d['k']:.1f}/{d['n']})"


def main(pickle_path=None, out_name='tables.md', settings_sets=None):
    e2.SEEDED = r4.SEEDED
    T = Paired4(pickle_path or os.path.join(r4.CACHE4, 'eval_loco.pkl'))
    sets = settings_sets or [(c, [f'loco_{c}']) for c in r4.pv.DANGER_CORRUPTIONS] + [('pooled over the four', [f'loco_{c}' for c in r4.pv.DANGER_CORRUPTIONS])]
    out = []
    for calibration, label in [('exclude', 'A (threshold without the held-out corruption)'), ('same', 'B (threshold from the held-out corruption)')]:
        for name, settings in sets:
            rows = ['| method | collisions warned >= 1 s at 1 /min | at 2 /min | FA/min reached (1 / 2) | close calls warned at 1 /min | at 2 /min | timing AUC collisions | timing AUC close calls |', '|---|---|---|---|---|---|---|---|']
            for base in ORDER:
                c1, c2 = T.raw(settings, calibration, base, 'collision', 1.0, 1.0), T.raw(settings, calibration, base, 'collision', 1.0, 2.0)
                k1, k2 = T.raw(settings, calibration, base, 'close_call', 1.0, 1.0), T.raw(settings, calibration, base, 'close_call', 1.0, 2.0)
                ta, tb = T.timing_auc(settings, base, 'collision'), T.timing_auc(settings, base, 'close_call')
                rows.append(f"| {NAMES[base]} | {cell(c1)} | {cell(c2)} | {c1['fa']:.2f} / {c2['fa']:.2f} | {cell(k1)} | {cell(k2)} | {m2.num(ta)} | {m2.num(tb)} |")
            out += [f'## {name}, calibration {label}', '\n'.join(rows), '']
    # paired differences
    rows = ['| held-out | calibration | events | ours minus | 1 /min | 2 /min |', '|---|---|---|---|---|---|']
    for calibration in ('exclude', 'same'):
        for name, settings in sets:
            for kind in ('collision', 'close_call'):
                for ours in OURS:
                    for other in ['ood_vib', 'ood_ae', 'corr_only']:
                        cells = []
                        for target in (1.0, 2.0):
                            d = T.difference(settings, calibration, ours, other, target, None, kind)
                            cells.append(f"{100 * d['diff']:+.0f} [{100 * d['lo']:+.0f},{100 * d['hi']:+.0f}]" + ('' if d['mode'] == 'matched' else ' raw'))
                        rows.append(f"| {name} | {calibration} | {kind} | {NAMES[ours]} - {NAMES[other]} | {cells[0]} | {cells[1]} |")
    out += ['## paired differences (percentage points warned >= 1 s early; [95% over mazes]; raw = compared at the thresholds chosen for the target)', '\n'.join(rows), '']
    text = '\n'.join(out)
    open(os.path.join(r4.HERE, out_name), 'w', encoding='utf-8').write(text)
    print(text)


if __name__ == '__main__':
    main()
