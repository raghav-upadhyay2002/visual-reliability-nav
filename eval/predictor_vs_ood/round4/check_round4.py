"""Checks of the round-4 held-out numbers with the slow picture-by-picture loop of round 1.   python eval/predictor_vs_ood/round4/check_round4.py
For two methods, calibration A and B, target 2/min: collisions and close calls warned >= 1 s early and false alarms on the held-out
corruption, recomputed from the saved scores and thresholds, over the 5 folds, = the table."""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r4_common as r4                       # noqa: E402

r2 = r4.r2
sys.path.insert(0, r4.r2.PARENT)
import alarms as al                          # noqa: E402
import check_alarms_bruteforce as slowcheck  # noqa: E402
import evaluate as ev                        # noqa: E402
import evaluate_round4 as e4                 # noqa: E402

e4.patch()
import evaluate_round2 as e2                 # noqa: E402


def main():
    data = r2.Data2()
    meta = data.meta
    rates, events, _, _ = pd.read_pickle(os.path.join(r4.CACHE4, 'eval_loco.pkl'))
    for corruption, base, seed in [('motion_blur', 'sig_cc_H3', 1), ('reduced_fov', 'pic_cc_H3', 3), ('occlusion', 'ood_vib', 0)]:
        setting = f'loco_{corruption}'
        fa_total, minutes, caught, caught_cc, n_cc = 0, 0.0, 0, 0, 0
        for fold in range(5):
            a = ev.fold_arrays(data, np.where(meta.fold.values == fold)[0], only_corruption=corruption)
            z = np.load(e2.score_file(setting, base, seed, fold))
            s = al.smooth(z['test'][a['pos']], a['row'])
            thr = rates[(rates.setting == setting) & (rates.calibration == 'exclude') & (rates.method == base) & (rates.seed == seed)
                        & (rates.rate == 2.0) & (rates.fold == fold)].threshold.iloc[0]
            fa, leads = slowcheck.slow(s, a, thr, 2.0)
            fa_total += fa
            minutes += al.minutes(len(s))
            caught += sum(1 for v in leads.values() if v >= 1.0 - 1e-9)
            filled = al.alarm_state(s, a['run_id'], thr)                  # close calls with the plain definition (fast code, checked in round 1)
            e = ev.events_in(data, a)
            cc = e[e.kind == 'close_call']
            caught_cc += int((al.leads_before_events(filled, a['run_id'], a['time_s'], cc.run_id.values, cc.time_s.values, 2.0) >= 1.0 - 1e-9).sum())
            n_cc += len(cc)
        r = rates[(rates.setting == setting) & (rates.calibration == 'exclude') & (rates.method == base) & (rates.seed == seed) & (rates.rate == 2.0)]
        e = events[(events.setting == setting) & (events.calibration == 'exclude') & (events.method == base) & (events.seed == seed) & (events.rate == 2.0)]
        coll, ccs = e[e.kind == 'collision'], e[e.kind == 'close_call']
        assert fa_total == r.test_false_alarms.sum() and caught == (coll.lead_s >= 1.0 - 1e-9).sum() and caught_cc == (ccs.lead_s >= 1.0 - 1e-9).sum() and n_cc == len(ccs)
        print(f'{corruption} {base} seed {seed}: collisions {caught}/{len(coll)}, close calls {caught_cc}/{n_cc}, {fa_total / minutes:.2f} false alarms/min (slow loop = table)')
    print('all checks passed')


if __name__ == '__main__':
    main()
