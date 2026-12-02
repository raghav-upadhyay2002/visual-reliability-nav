"""Round 3, part 2: paired differences in collisions warned >= 1 s early (round-2 scores, nothing re-trained).

  python eval/predictor_vs_ood/round3/paired.py        -> cache/paired.csv

Difference = ours minus the other method, in share of collisions warned >= 1 s early, at the SAME false-alarm rate (1 or 2 per
minute, each method's curve interpolated as in round 2), mean over the 5 seeds. 95% interval: the same bootstrap draw of mazes
(20 mazes with replacement) is used for both methods ("paired over mazes"), 2000 draws.
If the other method never reaches that rate (OOD often runs above 2 per minute) the comparison is made at the thresholds chosen
for that target instead; then the other method runs at MORE false alarms than ours, which favours it. Marked 'raw'.
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_common as r3                       # noqa: E402

r2 = r3.r2
import evaluate_round2 as e2                 # noqa: E402
import make_round2 as m2                     # noqa: E402


class Paired(m2.Tables):
    def __init__(self, pickle_path=None):
        if pickle_path:
            self.rates, self.events, self.corr, self.timing = pd.read_pickle(pickle_path)
            self.worlds = sorted(r2.pv.Data().meta.world.unique())
            self.draws = np.random.default_rng(7).integers(0, len(self.worlds), size=(m2.N_BOOT, len(self.worlds)))
            self.w_index = {w: i for i, w in enumerate(self.worlds)}
        else:
            super().__init__()

    def curve(self, settings, calibration, base, seed, kind, threshold_s, ev_filter=None):
        fa, n, k = [], [], []
        for rate in e2.RATES:
            r = self.rates[self.rates.setting.isin(settings) & (self.rates.calibration == calibration) & (self.rates.method == base)
                           & (self.rates.seed == seed) & (self.rates.rate == rate)]
            e = self.events[self.events.setting.isin(settings) & (self.events.calibration == calibration) & (self.events.method == base)
                            & (self.events.seed == seed) & (self.events.rate == rate) & (self.events.kind == kind)]
            if ev_filter is not None:
                e = e[ev_filter(e)]
            if r.empty:
                return None
            fa.append(r.test_false_alarms.sum() / r.test_minutes.sum())
            n.append(self.per_world(e, e.lead_s >= -1))
            k.append(self.per_world(e, e.lead_s >= threshold_s - 1e-9))
        return dict(fa=np.array(fa), n=np.array(n), k=np.array(k))

    def matched_boot(self, settings, calibration, base, target, ev_filter=None, kind='collision'):
        """(point, bootstrap array over the draws) at exactly `target` false alarms/min, seed mean; None if not reached by >= 3 seeds"""
        seeds = r2.SEEDS if base in e2.SEEDED else [0]
        values, boots = [], []
        for seed in seeds:
            c = self.curve(settings, calibration, base, seed, kind, 1.0, ev_filter)
            if c is None:
                continue
            order = np.argsort(c['fa'])
            fa = c['fa'][order]
            if target < fa.min() or target > fa.max():
                continue
            x = np.log(np.maximum(fa, 0.01))
            values.append(np.interp(np.log(target), x, [c['k'][i].sum() / c['n'][i].sum() for i in order]))
            boot = np.array([self.share_draws(c, i) for i in order]).T
            boots.append(np.array([np.interp(np.log(target), x, row) for row in boot]))
        if len(values) < (3 if base in e2.SEEDED else 1):
            return None
        return np.mean(values), np.nanmean(boots, axis=0), None

    def raw_boot(self, settings, calibration, base, target, ev_filter=None, kind='collision'):
        seeds = r2.SEEDS if base in e2.SEEDED else [0]
        values, boots, fas = [], [], []
        for seed in seeds:
            c = self.curve(settings, calibration, base, seed, kind, 1.0, ev_filter)
            i = e2.RATES.index(target)
            values.append(c['k'][i].sum() / c['n'][i].sum())
            boots.append(self.share_draws(c, i))
            fas.append(c['fa'][i])
        return np.mean(values), np.nanmean(boots, axis=0), np.mean(fas)

    def difference(self, settings, calibration, ours, other, target, ev_filter=None):
        a, b = self.matched_boot(settings, calibration, ours, target, ev_filter), self.matched_boot(settings, calibration, other, target, ev_filter)
        mode = 'matched'
        if a is None or b is None:
            a, b, mode = self.raw_boot(settings, calibration, ours, target, ev_filter), self.raw_boot(settings, calibration, other, target, ev_filter), 'raw'
        diff = a[1] - b[1]
        lo, hi = np.nanpercentile(diff, [2.5, 97.5])
        return dict(mode=mode, share_ours=a[0], share_other=b[0], diff=a[0] - b[0], lo=lo, hi=hi, fa_ours=a[2], fa_other=b[2])


def main():
    T = Paired()
    held = [f'loco_{c}' for c in r2.pv.DANGER_CORRUPTIONS]
    rows = []
    for ours in ['pic', 'sig']:
        for other in ['ood_vib', 'ood_ae']:
            for target in (1.0, 2.0):
                for label, settings, calibration, ev_filter in [('maze folds (31 collisions)', ['main'], 'all', None),
                                                                ('held-out A (30)', held, 'exclude', None),
                                                                ('held-out B (30)', held, 'same', None)]:
                    rows.append(dict(part='vs OOD', ours=ours, other=other, setting=label, target=target, **T.difference(settings, calibration, ours, other, target, ev_filter)))
        for target in (1.0, 2.0):          # ours minus corruption-only, 17 collisions that are not reduced_fov
            rows.append(dict(part='vs corruption-only, non-reduced_fov', ours=ours, other='corr_only', setting='maze folds (17 collisions)', target=target,
                             **T.difference(['main'], 'all', ours, 'corr_only', target, lambda e: e.corruption != 'reduced_fov')))
            rows.append(dict(part='vs corruption-only, all', ours=ours, other='corr_only', setting='maze folds (31 collisions)', target=target,
                             **T.difference(['main'], 'all', ours, 'corr_only', target, None)))
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(r3.CACHE3, 'paired.csv'), index=False, float_format='%.4f')
    pd.set_option('display.width', 250)
    print(table.round(3).to_string())


if __name__ == '__main__':
    main()
