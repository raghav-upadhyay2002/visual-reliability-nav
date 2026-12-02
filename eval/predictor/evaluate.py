"""Step 3: the fresh test. Models trained only on the OLD data, evaluated only on the NEW (top-up) runs.

    python eval/predictor/evaluate.py thresholds   alarm thresholds chosen on the OLD validation folds
                                                   -> results/thresholds.json (used by the robot's monitor), .csv
    python eval/predictor/evaluate.py score        score the new pictures with the saved weights (GPU)
    python eval/predictor/evaluate.py alarms       false alarms, lead times, timing AUC -> cache/eval_fresh.pkl
    (then: python eval/predictor/tables.py)

A new run on a maze of group k is scored by the models of test fold k (the maze is unseen by them), with the threshold
chosen on the OLD validation fold of that model, for 0.25 / 0.5 / 1 / 2 / 4 false alarms per minute (alarms.py).
  setting 'fresh'             main-setting models, all new runs
  setting 'fresh_loco_<C>'    models that never saw corruption C, only the new runs of C. calibration 'exclude' (A):
                              threshold from validation runs without C; 'same' (B): from validation runs of C.
"""

import json
import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alarms as al                          # noqa: E402
import common as c                           # noqa: E402

H = c.HORIZON
RATES = [0.25, 0.5, 1.0, 2.0, 4.0]           # false alarms per minute the thresholds aim for
N_CANDIDATES = 110                           # thresholds tried
EVAL_PICKLE = os.path.join(c.CACHE, 'eval_fresh.pkl')


# ---------- pictures of one fold ----------
def fold_arrays(data, idx, drop_corruption=None, only_corruption=None):
    """the pictures of the rows idx (optionally a subset of corruptions) as arrays for alarms.py; runs stay together"""
    corruption = data.meta.corruption.values[idx]
    keep = np.ones(len(idx), bool)
    if drop_corruption:
        keep &= corruption != drop_corruption
    if only_corruption:
        keep &= corruption == only_corruption
    m = data.meta.iloc[idx[keep]]
    return dict(pos=np.where(keep)[0], run_id=pd.factorize(m.run.values)[0], run=m.run.values, time_s=m.time_s.values,
                row=m.row_in_run.values, t_coll=m.time_s.values + m.t_to_collision.values,
                corruption=m.corruption.values, world=m.world.values)


def events_in(data, a):
    """collisions and close-call events of the runs in these arrays"""
    run_to_id = {r: i for i, r in enumerate(pd.unique(a['run']))}
    first = pd.Series(np.arange(len(a['run'])), index=a['run']).groupby(level=0).first()
    rows = []
    for run, i in run_to_id.items():
        t_collision = a['t_coll'][first[run]]
        if np.isfinite(t_collision):
            rows.append(dict(run_id=i, kind='collision', time_s=t_collision, world=a['world'][first[run]],
                             corruption=a['corruption'][first[run]]))
    for e in data.events[data.events.run.isin(run_to_id)].itertuples():
        rows.append(dict(run_id=run_to_id[e.run], kind='close_call', time_s=e.start_s, world=e.world, corruption=e.corruption))
    return pd.DataFrame(rows, columns=['run_id', 'kind', 'time_s', 'world', 'corruption'])   # may be empty


def candidates_and_rates(smoothed, a):
    """the thresholds to try and the false alarms per minute each gives on these pictures"""
    candidates = np.unique(np.quantile(smoothed, 1 - np.geomspace(1e-5, 0.6, N_CANDIDATES)))
    counts = [al.false_alarm_count(smoothed, a['run_id'], a['time_s'], a['t_coll'], t, H)[0] for t in candidates]
    return candidates, np.array(counts) / al.minutes(len(smoothed))


def pick(candidates, per_minute, rate):
    """index of the lowest threshold with at most `rate` false alarms/min (the quietest one if none reaches it)"""
    ok = np.where(per_minute <= rate)[0]
    return (ok[0] if len(ok) else len(candidates) - 1), bool(len(ok))


def timing_aucs(data, rows, a, smoothed, events):
    """Within-run timing: for every event, the pictures of its run in the last H s before it against the earlier ones
    (for close calls: not near or inside any close call). One AUC per event (0.5 = no sense of timing).
    rows: the meta rows behind the arrays in `a`."""
    in_close_call = data.meta.in_close_call.values[rows]
    time_s, run_id = a['time_s'], a['run_id']
    starts = np.searchsorted(run_id, np.arange(run_id.max() + 1), side='left') if len(run_id) else []
    ends = np.searchsorted(run_id, np.arange(run_id.max() + 1), side='right') if len(run_id) else []
    close_calls = events[events.kind == 'close_call'].groupby('run_id').time_s.apply(list).to_dict()
    out = []
    for e in events.itertuples():
        lo, hi = starts[e.run_id], ends[e.run_id]
        t, s = time_s[lo:hi], smoothed[lo:hi]
        pos = (t >= e.time_s - H - 1e-9) & (t < e.time_s - 1e-9)
        neg = t < e.time_s - H - 1e-9
        if e.kind == 'close_call':
            near_any = np.zeros(len(t), bool)
            for other in close_calls.get(e.run_id, []):
                near_any |= (t >= other - H - 1e-9) & (t < other + 1e-9)
            neg &= ~near_any & ~in_close_call[lo:hi]
        if pos.sum() == 0 or neg.sum() == 0:
            continue
        ranks = rankdata(s[pos | neg])
        y = pos[pos | neg]
        auc = (ranks[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())
        out.append(dict(kind=e.kind, world=e.world, corruption=e.corruption, auc=auc))
    return out


# ---------- thresholds ----------
def make_thresholds(out=c.OUT):
    """thresholds.json[method][seed][fold] = the threshold for 1 false alarm/min (what the monitor uses)"""
    data = c.Pictures(c.OLD)
    result, rows = {}, []
    for method in c.TRAINED:
        result[method] = {}
        for seed in c.SEEDS:
            result[method][str(seed)] = {}
            for fold in range(c.FOLDS):
                path = c.score_path('main', method, seed, fold)
                if not os.path.exists(path):
                    continue
                va = fold_arrays(data, np.where(data.meta.fold.values == (fold + 1) % c.FOLDS)[0])
                smoothed = al.smooth(np.load(path)['val'][va['pos']], va['row'])
                candidates, per_minute = candidates_and_rates(smoothed, va)
                for rate in (1.0, 2.0):
                    i, reached = pick(candidates, per_minute, rate)
                    rows.append(dict(name=method, seed=seed, fold=fold, rate=rate, threshold=candidates[i],
                                     val_fa_per_min=per_minute[i], reached=reached))
                    if rate == 1.0:
                        result[method][str(seed)][str(fold)] = float(candidates[i])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'thresholds.json'), 'w') as f:
        json.dump(result, f, indent=1)
    pd.DataFrame(rows).to_csv(os.path.join(out, 'thresholds.csv'), index=False)
    print(f'thresholds written to {out}')


# ---------- scoring the new pictures ----------
def load_model(method, path, device):
    import torch

    import models as nets
    if method == 'ood_vib':
        model = nets.VIB()
    elif method == 'ood_ae':
        model = nets.AutoEncoder()
    else:
        model = nets.PictureNet(method.startswith('sig'))
    model.load_state_dict(torch.load(path, map_location=device))
    return model.to(device).eval()


def score_fresh():
    import torch

    import train as tr
    old, fresh = c.Pictures(c.OLD), c.Pictures(c.FRESH)

    def val_of(setting, method, seed, fold):                       # validation scores of the OLD data (for thresholds)
        return np.load(c.score_path(setting, method, seed, fold))['val']

    def score_with_weights(setting, method, seed, fold, part):
        name = os.path.basename(c.score_path(setting, method, seed, fold))[:-4]
        model = load_model(method, os.path.join(c.WEIGHTS, name + '.pt'), tr.DEVICE)
        return tr.score_images(model, part) if method.startswith('ood') else tr.predict(model, part, method.startswith('sig'))

    for fold in range(c.FOLDS):
        idx = np.where(fresh.meta.fold.values == fold)[0]
        part = tr.to_gpu(fresh, idx)
        # baselines without training
        rng = np.random.default_rng(500 + fold)
        train_idx = tr.split_indices(old.meta, fold)[0]
        rng.random(len(idx))                                       # (one unused draw: keeps the random scores as recorded)
        for method, test in [('random', None), ('blocked', tr.blocked_rule_scores(fresh, idx)),
                             ('corr_only', tr.corruption_only_scores(old.meta, train_idx, fresh.meta.iloc[idx]))]:
            for seed in (c.SEEDS if method == 'random' else [0]):
                scores = rng.random(len(idx)) if method == 'random' else test
                tr.save_scores(c.score_path('fresh', method, seed, fold), val_of('main', method, seed, fold), scores)
        for method in c.TRAINED:
            for seed in c.SEEDS:
                tr.save_scores(c.score_path('fresh', method, seed, fold), val_of('main', method, seed, fold),
                               score_with_weights('main', method, seed, fold, part))
        for corruption in c.FRESH_CORRUPTIONS:
            for method in c.OURS:
                for seed in c.SEEDS:
                    tr.save_scores(c.score_path(f'fresh_loco_{corruption}', method, seed, fold),
                                   val_of(f'loco_{corruption}', method, seed, fold),
                                   score_with_weights(f'loco_{corruption}', method, seed, fold, part))
        print(f'fold {fold}: {len(idx)} new pictures scored', flush=True)
        del part
        torch.cuda.empty_cache()


# ---------- alarms on the new runs ----------
_data = {}


def get_data():
    if not _data:
        _data['old'], _data['fresh'] = c.Pictures(c.OLD), c.Pictures(c.FRESH)
    return _data['old'], _data['fresh']


def alarm_job(args):
    setting, calibration, fold = args
    old, fresh = get_data()
    held_out = setting.replace('fresh_loco_', '') if setting.startswith('fresh_loco_') else None
    val_idx = np.where(old.meta.fold.values == (fold + 1) % c.FOLDS)[0]
    test_idx = np.where(fresh.meta.fold.values == fold)[0]
    va = (fold_arrays(old, val_idx, only_corruption=held_out) if calibration == 'same'
          else fold_arrays(old, val_idx, drop_corruption=held_out))
    ta = fold_arrays(fresh, test_idx, only_corruption=held_out)
    test_rows = test_idx[ta['pos']]
    events = events_in(fresh, ta)
    rate_rows, event_rows, corruption_rows, timing_rows = [], [], [], []
    for method in c.METHODS:
        for seed in (c.SEEDS if method in c.SEEDED else [0]):
            path = c.score_path(setting if method in c.OURS else 'fresh', method, seed, fold)
            if not os.path.exists(path) or len(ta['run_id']) == 0:
                continue
            z = np.load(path)
            val_s = al.smooth(z['val'][va['pos']], va['row'])
            test_s = al.smooth(z['test'][ta['pos']], ta['row'])
            if calibration in ('all', 'exclude'):              # timing does not depend on a threshold: once per setting
                timing_rows += [dict(setting=setting, method=method, seed=seed, fold=fold, **r)
                                for r in timing_aucs(fresh, test_rows, ta, test_s, events)]
            candidates, per_minute = candidates_and_rates(val_s, va)
            for rate in RATES:
                i, reached = pick(candidates, per_minute, rate)
                threshold = candidates[i]
                false_alarms, warnings = al.false_alarm_count(test_s, ta['run_id'], ta['time_s'], ta['t_coll'], threshold, H)
                key = dict(setting=setting, calibration=calibration, method=method, seed=seed, rate=rate, fold=fold)
                rate_rows.append(dict(key, threshold=threshold, val_fa_per_min=per_minute[i], reached=reached,
                                      test_false_alarms=false_alarms, test_warnings=warnings,
                                      test_minutes=al.minutes(len(test_s))))
                filled = al.alarm_state(test_s, ta['run_id'], threshold)
                for kind in ['collision', 'close_call']:
                    e = events[events.kind == kind]
                    leads = al.leads_before_events(filled, ta['run_id'], ta['time_s'], e.run_id.values, e.time_s.values, H)
                    event_rows += [dict(key, kind=kind, world=row.world, corruption=row.corruption, lead_s=lead)
                                   for row, lead in zip(e.itertuples(), leads)]
                for corruption in np.unique(ta['corruption']):
                    m = ta['corruption'] == corruption
                    fa, _ = al.false_alarm_count(test_s[m], pd.factorize(ta['run_id'][m])[0], ta['time_s'][m],
                                                 ta['t_coll'][m], threshold, H)
                    corruption_rows.append(dict(key, corruption=corruption, false_alarms=fa, minutes=al.minutes(int(m.sum()))))
    return rate_rows, event_rows, corruption_rows, timing_rows


def run_alarms(out=EVAL_PICKLE):
    jobs = [('fresh', 'all', f) for f in range(c.FOLDS)]
    for corruption in c.FRESH_CORRUPTIONS:
        jobs += [(f'fresh_loco_{corruption}', calibration, f) for calibration in ('exclude', 'same') for f in range(c.FOLDS)]
    with mp.Pool(3) as pool:
        results = pool.map(alarm_job, jobs, chunksize=1)
    tables = [pd.DataFrame([r for res in results for r in res[i]]) for i in range(4)]
    pd.to_pickle(tables, out)                # rates, events, false alarms by corruption, timing
    print([t.shape for t in tables])


if __name__ == '__main__':
    steps = {'thresholds': make_thresholds, 'score': score_fresh, 'alarms': run_alarms}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        raise SystemExit(__doc__)
    steps[sys.argv[1]]()
