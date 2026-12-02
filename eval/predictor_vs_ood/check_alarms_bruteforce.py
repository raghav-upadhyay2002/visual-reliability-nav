"""Check: the vectorised false-alarm / lead-time code (alarms.py) against a slow, obvious picture-by-picture loop,
on real scores (fold 0 test pictures, a few methods and thresholds).   python eval/predictor_vs_ood/check_alarms_bruteforce.py"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alarms as al                          # noqa: E402
import evaluate as ev                        # noqa: E402
import pvo_common as pv                      # noqa: E402


def slow(smoothed, a, threshold, horizon):
    """loop over runs and pictures; returns (false alarms, collision leads)"""
    false_alarms, leads = 0, {}
    for run in np.unique(a['run_id']):
        idx = np.where(a['run_id'] == run)[0]
        t, s = a['time_s'][idx], smoothed[idx]
        tc = a['t_coll'][idx[0]]
        on = [x >= threshold for x in s]
        filled = [on[i] or (0 < i < len(on) - 1 and on[i - 1] and on[i + 1]) for i in range(len(on))]
        warning_times, i = [], 0
        while i < len(filled):                                   # one warning at the start of an ON stretch, then every H s
            if filled[i]:
                j = i
                while j + 1 < len(filled) and filled[j + 1]:
                    j += 1
                w = t[i]
                while w <= t[j] + 1e-9:
                    warning_times.append(w)
                    w += horizon
                if np.isfinite(tc):                              # lead of the collision, if the alarm is ON in the last H seconds
                    in_window = [k for k in range(i, j + 1) if tc - horizon - 1e-9 <= t[k] < tc - 1e-9]
                    if in_window and run not in leads:
                        leads[run] = tc - max(t[i], tc - al.MAX_LEAD_S)
                i = j + 1
            else:
                i += 1
        for w in warning_times:
            if not (np.isfinite(tc) and 0 < tc - w <= horizon + 1e-9):
                false_alarms += 1
    return false_alarms, leads


def main():
    data = pv.Data()
    meta = data.meta
    test_idx = np.where(meta.fold.values == 0)[0]
    a = ev.fold_arrays(data, test_idx)
    events = ev.events_in(data, a)
    coll = events[events.kind == 'collision']
    for method in ['pic_cc_H2', 'sig_coll_H2', 'ood_vib', 'random']:
        z = np.load(os.path.join(pv.CACHE, 'scores', f'main__{method}__fold0.npz'))
        smoothed = al.smooth(z['test'][a['pos']], a['row'])
        for quantile in [0.9, 0.99, 0.999]:
            thr = np.quantile(smoothed, quantile)
            for horizon in [1, 2, 3]:
                fast_fa, _ = al.false_alarm_count(smoothed, a['run_id'], a['time_s'], a['t_coll'], thr, horizon)
                slow_fa, slow_leads = slow(smoothed, a, thr, horizon)
                filled = al.alarm_state(smoothed, a['run_id'], thr)
                fast_leads = al.leads_before_events(filled, a['run_id'], a['time_s'], coll.run_id.values, coll.time_s.values, horizon)
                slow_lead_arr = np.array([slow_leads.get(r, 0.0) for r in coll.run_id.values])
                assert fast_fa == slow_fa, (method, quantile, horizon, fast_fa, slow_fa)
                assert np.allclose(fast_leads, slow_lead_arr), (method, quantile, horizon, fast_leads, slow_lead_arr)
        print(method, 'OK')
    print('vectorised and slow versions agree')

    # the numbers of the results tables: recompute with the slow loop from the saved thresholds (all 5 folds)
    import pandas as pd
    rates, events, _ = pd.read_pickle(os.path.join(pv.CACHE, 'eval_main.pkl'))
    for method in ['ood_vib', 'sig_coll_H2', 'pic_cc_H2']:
        total_fa, total_min, caught = 0, 0.0, 0
        for fold in range(5):
            idx = np.where(meta.fold.values == fold)[0]
            a = ev.fold_arrays(data, idx)
            z = np.load(os.path.join(pv.CACHE, 'scores', f'main__{method}__fold{fold}.npz'))
            smoothed = al.smooth(z['test'][a['pos']], a['row'])
            thr = rates[(rates.method == method) & (rates.horizon == 2) & (rates.rate == 1.0) & (rates.fold == fold)].threshold.iloc[0]
            fa, leads = slow(smoothed, a, thr, 2)
            total_fa += fa
            total_min += al.minutes(len(smoothed))
            caught += sum(1 for v in leads.values() if v >= 1.0 - 1e-9)
        table = events[(events.method == method) & (events.horizon == 2) & (events.rate == 1.0) & (events.kind == 'collision')]
        table_rates = rates[(rates.method == method) & (rates.horizon == 2) & (rates.rate == 1.0)]
        assert caught == (table.lead_s >= 1.0 - 1e-9).sum(), (method, caught)
        assert total_fa == table_rates.test_false_alarms.sum()
        print(f'{method}: {caught}/{len(table)} collisions warned >= 1 s early, {total_fa / total_min:.2f} false alarms / min  (slow loop = table)')


if __name__ == '__main__':
    main()
