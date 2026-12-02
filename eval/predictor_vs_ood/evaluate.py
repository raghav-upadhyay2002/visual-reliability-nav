"""Step 3: from the saved scores to false alarms and lead times (see alarms.py for the exact definitions).

For every method, horizon H, fold and false-alarm rate r in {0.5, 1, 2} per minute:
  1. the threshold is chosen on the VALIDATION fold so that its false alarms per minute are <= r,
  2. that threshold is applied to the TEST fold: false alarms, and the lead time before every collision / close call.

  python eval/predictor_vs_ood/evaluate.py main
  python eval/predictor_vs_ood/evaluate.py loco
  python eval/predictor_vs_ood/evaluate.py seeds

Writes cache/eval_<main|loco>.pkl (three tables: rates, events, false alarms by corruption).
Unseen-corruption setting, two ways to choose the threshold (column 'calibration'); test numbers use ONLY the runs of
the held-out corruption in both:
  exclude: validation runs WITHOUT the held-out corruption (you would not know it in advance)
  same:    validation runs OF the held-out corruption (only the threshold sees them, never the training) = false alarms matched on it
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alarms as al                          # noqa: E402
import pvo_common as pv                      # noqa: E402
import run_experiments as rx                 # noqa: E402

RATES = [0.25, 0.5, 1.0, 2.0, 4.0]          # the table uses 0.5, 1, 2; the plot uses all five
NO_DANGER = ['noise', 'brightness_contrast', 'low_illumination']


def fold_arrays(data, idx, drop_corruption=None, only_corruption=None):
    """The pictures of one fold (optionally a subset of corruptions) as arrays for alarms.py. Runs stay contiguous."""
    meta = data.meta
    keep = np.ones(len(idx), bool)
    corruption = meta.corruption.values[idx]
    if drop_corruption:
        keep &= corruption != drop_corruption
    if only_corruption:
        keep &= corruption == only_corruption
    sel = idx[keep]
    m = meta.iloc[sel]
    run_id = pd.factorize(m.run.values)[0]
    return dict(pos=np.where(keep)[0], run_id=run_id, run=m.run.values, time_s=m.time_s.values, row=m.row_in_run.values,
                t_coll=m.time_s.values + m.t_to_collision.values, corruption=m.corruption.values, world=m.world.values)


def fa_curve(smoothed, a, horizon, candidates):
    return np.array([al.false_alarm_count(smoothed, a['run_id'], a['time_s'], a['t_coll'], thr, horizon)[0] for thr in candidates])


def events_in(data, a):
    """collisions and close-call events of the runs in these arrays: dataframe(run_id, kind, time_s, world, corruption)"""
    run_to_id = {r: i for i, r in enumerate(pd.unique(a['run']))}
    rows = []
    first = pd.Series(np.arange(len(a['run'])), index=a['run']).groupby(level=0).first()
    for run, i in run_to_id.items():
        tc = a['t_coll'][first[run]]
        if np.isfinite(tc):
            rows.append(dict(run_id=i, kind='collision', time_s=tc, world=a['world'][first[run]], corruption=a['corruption'][first[run]]))
    ev = data.events[data.events.run.isin(run_to_id)]
    for e in ev.itertuples():
        rows.append(dict(run_id=run_to_id[e.run], kind='close_call', time_s=e.start_s, world=e.world, corruption=e.corruption))
    return pd.DataFrame(rows, columns=['run_id', 'kind', 'time_s', 'world', 'corruption'])   # may be empty


def evaluate_setting(data, setting, methods, held_out=None, calibration='exclude'):
    meta = data.meta
    rate_rows, event_rows, corruption_rows = [], [], []
    for fold in range(5):
        val_idx = np.where(meta.fold.values == (fold + 1) % 5)[0]
        test_idx = np.where(meta.fold.values == fold)[0]
        if calibration == 'same':        # threshold from the validation runs of the held-out corruption itself (false alarms matched on it)
            va = fold_arrays(data, val_idx, only_corruption=held_out)
        else:                            # 'exclude': validation runs WITHOUT the held-out corruption (not known in advance)
            va = fold_arrays(data, val_idx, drop_corruption=held_out)
        ta = fold_arrays(data, test_idx, only_corruption=held_out)
        test_events = events_in(data, ta)
        for method in methods:
            path = rx.score_path(setting if not method.startswith(('ood_', 'random', 'blocked')) else 'main', method, fold)
            if not os.path.exists(path):
                continue
            z = np.load(path)
            horizons = [int(method.split('_H')[1])] if '_H' in method else rx.HORIZONS
            val_s = al.smooth(z['val'][va['pos']], va['row'])
            test_s = al.smooth(z['test'][ta['pos']], ta['row'])
            for horizon in horizons:
                quantiles = 1 - np.geomspace(1e-5, 0.6, 160)
                candidates = np.unique(np.quantile(val_s, quantiles))
                fa_val = fa_curve(val_s, va, horizon, candidates) / al.minutes(len(val_s))
                for rate in RATES:
                    ok = np.where(fa_val <= rate)[0]
                    chosen_i = ok[0] if len(ok) else len(candidates) - 1      # target not reachable: the quietest threshold there is
                    thr = candidates[chosen_i]
                    fa_test, warnings = al.false_alarm_count(test_s, ta['run_id'], ta['time_s'], ta['t_coll'], thr, horizon)
                    key = dict(setting=setting, calibration=calibration if held_out else 'all', method=method, horizon=horizon, rate=rate, fold=fold)
                    rate_rows.append(dict(key, threshold=thr, val_fa_per_min=fa_val[chosen_i], reached=bool(len(ok)),
                                          test_false_alarms=fa_test, test_warnings=warnings, test_minutes=al.minutes(len(test_s))))
                    filled = al.alarm_state(test_s, ta['run_id'], thr)
                    for kind in ['collision', 'close_call']:
                        ev = test_events[test_events.kind == kind]
                        leads = al.leads_before_events(filled, ta['run_id'], ta['time_s'], ev.run_id.values, ev.time_s.values, horizon)
                        for e, lead in zip(ev.itertuples(), leads):
                            event_rows.append(dict(key, kind=kind, world=e.world, corruption=e.corruption, lead_s=lead))
                    for corruption in np.unique(ta['corruption']):          # false alarms per corruption
                        m = ta['corruption'] == corruption
                        sub = dict(run_id=pd.factorize(ta['run_id'][m])[0], time_s=ta['time_s'][m], t_coll=ta['t_coll'][m])
                        fa_c, _ = al.false_alarm_count(test_s[m], sub['run_id'], sub['time_s'], sub['t_coll'], thr, horizon)
                        corruption_rows.append(dict(key, corruption=corruption, false_alarms=fa_c, minutes=al.minutes(int(m.sum()))))
        print(f'{setting} fold {fold} done', flush=True)
    return pd.DataFrame(rate_rows), pd.DataFrame(event_rows), pd.DataFrame(corruption_rows)


def main():
    data = pv.Data()
    which = sys.argv[1] if len(sys.argv) > 1 else 'main'
    if which == 'main':
        methods = ['random', 'blocked', 'ood_vib', 'ood_ae'] + [f'{m}_{k}_H{h}' for m in ['pic', 'sig'] for k in ['coll', 'cc'] for h in rx.HORIZONS]
        tables = evaluate_setting(data, 'main', methods)
    elif which == 'seeds':
        methods = [f'{m}_{k}_H{rx.MAIN_H}' for m in ['pic', 'sig'] for k in ['coll', 'cc']]
        parts = [evaluate_setting(data, f'seed{s}', methods) for s in (1, 2)]
        tables = [pd.concat([p[i] for p in parts], ignore_index=True) for i in range(3)]
    else:
        parts = []
        for corruption in pv.DANGER_CORRUPTIONS:
            methods = ['random', 'blocked', 'ood_vib', 'ood_ae'] + [f'{m}_{k}_H{rx.MAIN_H}' for m in ['pic', 'sig'] for k in ['coll', 'cc']]
            for calibration in ['exclude', 'same']:
                parts.append(evaluate_setting(data, f'loco_{corruption}', methods, held_out=corruption, calibration=calibration))
        tables = [pd.concat([p[i] for p in parts], ignore_index=True) for i in range(3)]
    pd.to_pickle(tables, os.path.join(pv.CACHE, f'eval_{which}.pkl'))
    for t in tables:
        print(t.shape)


if __name__ == '__main__':
    main()
