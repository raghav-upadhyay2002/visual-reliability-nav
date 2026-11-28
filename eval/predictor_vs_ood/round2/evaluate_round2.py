"""Round 2, step 3: false alarms, lead times and the within-run timing check, for every method and seed.

  python eval/predictor_vs_ood/round2/evaluate_round2.py          -> cache/eval_round2.pkl (a few tables); add the word 'main' for the maze-fold setting only

Same rules as round 1 (alarms.py): threshold chosen on the validation fold for 0.25 / 0.5 / 1 / 2 / 4 false alarms per minute,
applied to the test fold. Unseen corruptions: calibration 'exclude' (validation runs without the held-out corruption) or
'same' (validation runs of the held-out corruption; training stays blind to it); test = only the held-out corruption's runs.

NEW: within-run TIMING AUC. For every collision (and every close call): the pictures of its run in the last 2 s before it
against the earlier pictures of the same run (not within 2 s before any close call, not inside a close call);
AUC of the smoothed score (0.5 = no sense of timing, 1 = always higher just before the event).
"""

import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_common as r2                       # noqa: E402

pv = r2.pv
sys.path.insert(0, r2.PARENT)
import alarms as al                          # noqa: E402
import evaluate as ev                        # noqa: E402  (round 1: fold_arrays, events_in)

RATES = [0.25, 0.5, 1.0, 2.0, 4.0]
H = r2.HORIZON
N_CANDIDATES = 110
BASES = ['random', 'blocked', 'corr_only', 'ood_vib', 'ood_ae', 'pic', 'sig']
SEEDED = ['random', 'ood_vib', 'ood_ae', 'pic', 'sig']
LEARNED_FROM_LOCO = ['pic', 'sig']
_data = None


def get_data():
    global _data
    if _data is None:
        _data = r2.Data2()
    return _data


def method_list():
    return [(b, s) for b in BASES for s in (r2.SEEDS if b in SEEDED else [0])]


def score_file(setting, base, seed, fold):
    use = setting if base in LEARNED_FROM_LOCO else 'main'       # OOD, random, blocked, corruption-only never see a corruption
    return os.path.join(r2.SCORES2, f'{use}__{base}_s{seed}__fold{fold}.npz')


def timing_aucs(data, idx_sel, a, smoothed, test_events):
    """one AUC per collision and per close call (see the module text). idx_sel: meta rows of the arrays in `a`."""
    meta = data.meta
    in_cc = meta.in_close_call.values[idx_sel]
    time_s, run_id = a['time_s'], a['run_id']
    starts = np.searchsorted(run_id, np.arange(run_id.max() + 1), side='left') if len(run_id) else []
    ends = np.searchsorted(run_id, np.arange(run_id.max() + 1), side='right') if len(run_id) else []
    cc_by_run = test_events[test_events.kind == 'close_call'].groupby('run_id').time_s.apply(list).to_dict()
    rows = []
    for e in test_events.itertuples():
        lo, hi = starts[e.run_id], ends[e.run_id]
        t, s = time_s[lo:hi], smoothed[lo:hi]
        pos = (t >= e.time_s - H - 1e-9) & (t < e.time_s - 1e-9)
        neg = t < e.time_s - H - 1e-9
        if e.kind == 'close_call':
            near_any = np.zeros(len(t), bool)
            for other in cc_by_run.get(e.run_id, []):
                near_any |= (t >= other - H - 1e-9) & (t < other + 1e-9)
            neg &= ~near_any & ~in_cc[lo:hi]
        if pos.sum() == 0 or neg.sum() == 0:
            continue
        sel = pos | neg
        ranks = rankdata(s[sel])
        y = pos[sel]
        auc = (ranks[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())
        rows.append(dict(kind=e.kind, world=e.world, corruption=e.corruption, auc=auc))
    return rows


def job(args):
    setting, calibration, fold = args
    data = get_data()
    meta = data.meta
    held_out = setting.replace('loco_', '') if setting.startswith('loco_') else None
    val_idx = np.where(meta.fold.values == (fold + 1) % 5)[0]
    test_idx = np.where(meta.fold.values == fold)[0]
    va = ev.fold_arrays(data, val_idx, drop_corruption=held_out) if calibration != 'same' else ev.fold_arrays(data, val_idx, only_corruption=held_out)
    ta = ev.fold_arrays(data, test_idx, only_corruption=held_out)
    test_sel = test_idx[ta['pos']]
    test_events = ev.events_in(data, ta)
    rate_rows, event_rows, corr_rows, timing_rows = [], [], [], []
    for base, seed in method_list():
        path = score_file(setting, base, seed, fold)
        if not os.path.exists(path):
            continue
        z = np.load(path)
        val_s = al.smooth(z['val'][va['pos']], va['row'])
        test_s = al.smooth(z['test'][ta['pos']], ta['row'])
        if calibration in ('all', 'exclude'):                  # timing does not depend on a threshold: compute it once per setting
            for r in timing_aucs(data, test_sel, ta, test_s, test_events):
                timing_rows.append(dict(setting=setting, method=base, seed=seed, fold=fold, **r))
        candidates = np.unique(np.quantile(val_s, 1 - np.geomspace(1e-5, 0.6, N_CANDIDATES)))
        fa_val = ev.fa_curve(val_s, va, H, candidates) / al.minutes(len(val_s))
        for rate in RATES:
            ok = np.where(fa_val <= rate)[0]
            i = ok[0] if len(ok) else len(candidates) - 1
            thr = candidates[i]
            fa, warnings = al.false_alarm_count(test_s, ta['run_id'], ta['time_s'], ta['t_coll'], thr, H)
            key = dict(setting=setting, calibration=calibration, method=base, seed=seed, rate=rate, fold=fold)
            rate_rows.append(dict(key, threshold=thr, val_fa_per_min=fa_val[i], reached=bool(len(ok)), test_false_alarms=fa,
                                  test_warnings=warnings, test_minutes=al.minutes(len(test_s))))
            filled = al.alarm_state(test_s, ta['run_id'], thr)
            for kind in ['collision', 'close_call']:
                e = test_events[test_events.kind == kind]
                leads = al.leads_before_events(filled, ta['run_id'], ta['time_s'], e.run_id.values, e.time_s.values, H)
                for row, lead in zip(e.itertuples(), leads):
                    event_rows.append(dict(key, kind=kind, world=row.world, corruption=row.corruption, lead_s=lead))
            for corruption in np.unique(ta['corruption']):
                m = ta['corruption'] == corruption
                fa_c, _ = al.false_alarm_count(test_s[m], pd.factorize(ta['run_id'][m])[0], ta['time_s'][m], ta['t_coll'][m], thr, H)
                corr_rows.append(dict(key, corruption=corruption, false_alarms=fa_c, minutes=al.minutes(int(m.sum()))))
    return rate_rows, event_rows, corr_rows, timing_rows


def main():
    jobs = [('main', 'all', f) for f in range(5)]
    if 'main' not in sys.argv[1:]:                 # 'main' = only the maze-fold setting (a quick look); default = everything
        for c in pv.DANGER_CORRUPTIONS:
            jobs += [(f'loco_{c}', cal, f) for cal in ('exclude', 'same') for f in range(5)]
    with mp.Pool(4) as pool:
        results = pool.map(job, jobs, chunksize=1)
    tables = [pd.DataFrame([r for res in results for r in res[i]]) for i in range(4)]
    pd.to_pickle(tables, os.path.join(r2.CACHE2, 'eval_round2.pkl'))
    for t in tables:
        print(t.shape)


if __name__ == '__main__':
    main()
