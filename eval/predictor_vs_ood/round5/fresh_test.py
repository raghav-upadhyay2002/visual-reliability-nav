"""Round 5, fresh test (frozen setup): models trained only on the OLD sweep data, evaluated only on the NEW (top-up) runs.

  python eval/predictor_vs_ood/round5/fresh_test.py score       # score the new pictures with the saved models (needs train_main.py first)
  python eval/predictor_vs_ood/round5/fresh_test.py evaluate    # false alarms, lead times, timing AUC  -> cache/eval_fresh.pkl

A new run on a maze of group k is scored by the models of test fold k (the maze is unseen by them), with the threshold chosen
on the OLD validation fold of that model (target 0.25 / 0.5 / 1 / 2 / 4 false alarms per minute, as in round 2).
  setting 'fresh'              : main-setting models, every corruption of the new runs (calibration 'all')
  setting 'fresh_loco_<C>'     : leave-one-corruption-out models, only the new runs of the held-out corruption C
                                 (calibration 'exclude' = A, 'same' = B; B uses the OLD validation runs of C)
Random, Blocked rule and Corruption-only (training-set rates of the old runs) are included as before.
"""

import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r5_common as r5                       # noqa: E402

pv, r2, r4 = r5.pv, r5.r2, r5.r4
sys.path.insert(0, r2.PARENT)
import alarms as al                          # noqa: E402
import evaluate as ev                        # noqa: E402
import models as nets                        # noqa: E402
import run_experiments as rx                 # noqa: E402
import train_lib as tl                       # noqa: E402

sys.path.insert(0, os.path.join(r5.HERE, '..', 'round2'))
import evaluate_round2 as e2                 # noqa: E402

FRESH = os.path.join(r5.CACHE5, 'fresh')
H = r2.HORIZON
LOCO_CORRUPTIONS = ['reduced_fov', 'occlusion', 'motion_blur']       # (defocus_blur has no new runs)


class Fresh:
    """the new runs in the format of pvo_common.Data (meta, images, signals, events)"""

    def __init__(self):
        self.meta = pd.read_pickle(os.path.join(FRESH, 'meta.pkl'))
        self.images = np.memmap(os.path.join(FRESH, 'images.u8'), dtype=np.uint8, mode='r', shape=(len(self.meta), pv.IMG_H, pv.IMG_W, 3))
        self.signals = np.load(os.path.join(FRESH, 'signals.npy'))
        self.events = pd.read_csv(os.path.join(FRESH, 'events.csv'))


def score_path(setting, name, seed, fold):
    return os.path.join(r5.SCORES5, f'{setting}__{name}_s{seed}__fold{fold}.npz')


def load_model(name, path):
    if name == 'ood_vib':
        model = nets.VIB()
    elif name == 'ood_ae':
        model = nets.AutoEncoder()
    else:
        model = nets.PictureNet(name.startswith('sig'))
    model.load_state_dict(torch.load(path, map_location=tl.DEVICE))
    return model.to(tl.DEVICE).eval()


def corruption_only(old_meta, fold, part):
    """rate of runs with a collision per (corruption, severity) among the OLD training runs of this fold"""
    train = old_meta[~old_meta.fold.isin([fold, (fold + 1) % 5])]
    runs = train.groupby('run').agg(c=('t_to_collision', lambda s: bool(np.isfinite(s).any())), corruption=('corruption', 'first'), severity=('severity', 'first'))
    rate = runs.groupby(['corruption', 'severity']).c.mean()
    return np.array([rate.get((c, s), 0.0) for c, s in zip(part.corruption.values, part.severity.values)])


def do_score():
    old, fresh = r2.Data2(), Fresh()
    os.makedirs(r5.SCORES5, exist_ok=True)
    for fold in range(5):
        idx = np.where(fresh.meta.fold.values == fold)[0]
        part = dict(idx=idx, img=torch.from_numpy(np.ascontiguousarray(fresh.images[idx])).to(tl.DEVICE),
                    sig=nets.prepare_signals(torch.from_numpy(fresh.signals[idx]).to(tl.DEVICE)))
        # no training: random, blocked rule, corruption-only. 'val' = the round-2 validation scores of the old data
        rng = np.random.default_rng(500 + fold)
        for name, test in [('random', rng.random(len(idx))), ('blocked', rx.robot_rule_scores(fresh, idx)),
                           ('corr_only', corruption_only(old.meta, fold, fresh.meta.iloc[idx]))]:
            for seed in (r2.SEEDS if name == 'random' else [0]):
                val = np.load(os.path.join(r2.SCORES2, f'main__{name}_s{seed}__fold{fold}.npz'))['val']
                np.savez_compressed(score_path('fresh', name, seed, fold), val=val, test=test.astype(np.float32) if name != 'random' else rng.random(len(idx)).astype(np.float32))
        for name in r5.MAIN_NAMES:
            for seed in r5.SEEDS:
                model = load_model(name, os.path.join(r5.MODELS5, f'main__{name}_s{seed}__fold{fold}.pt'))
                val = np.load(score_path('main', name, seed, fold))['val']
                test = tl.score_images(model, part) if name.startswith('ood') else tl.predict(model, part, name.startswith('sig'))
                np.savez_compressed(score_path('fresh', name, seed, fold), val=val, test=test.astype(np.float32))
        for corruption in LOCO_CORRUPTIONS:
            for name in r4.FROZEN.values():
                for seed in r5.SEEDS:
                    tag = f'loco_{corruption}__{name}_s{seed}__fold{fold}'
                    model = load_model(name, os.path.join(r4.MODELS4, tag + '.pt'))
                    val = np.load(os.path.join(r4.SCORES4, tag + '.npz'))['val']
                    test = tl.predict(model, part, name.startswith('sig'))
                    np.savez_compressed(score_path(f'fresh_loco_{corruption}', name, seed, fold), val=val, test=test.astype(np.float32))
        print(f'fold {fold}: {len(idx)} new pictures scored', flush=True)
        del part
        torch.cuda.empty_cache()


# ---------- evaluation (the same as evaluate_round2.job, test = the new runs) ----------
_data = {}


def get_data():
    if not _data:
        _data['old'], _data['fresh'] = r2.Data2(), Fresh()
    return _data['old'], _data['fresh']


def methods():
    return [(b, s) for b in r4.BASES for s in (r2.SEEDS if b in r4.SEEDED else [0])]


def job(args):
    setting, calibration, fold = args
    old, fresh = get_data()
    held_out = setting.replace('fresh_loco_', '') if setting.startswith('fresh_loco_') else None
    val_idx = np.where(old.meta.fold.values == (fold + 1) % 5)[0]
    test_idx = np.where(fresh.meta.fold.values == fold)[0]
    va = ev.fold_arrays(old, val_idx, drop_corruption=held_out) if calibration != 'same' else ev.fold_arrays(old, val_idx, only_corruption=held_out)
    ta = ev.fold_arrays(fresh, test_idx, only_corruption=held_out)
    test_sel = test_idx[ta['pos']]
    test_events = ev.events_in(fresh, ta)
    rate_rows, event_rows, corr_rows, timing_rows = [], [], [], []
    for base, seed in methods():
        use = setting if base in r4.FROZEN.values() else 'fresh'
        path = score_path(use, base, seed, fold)
        if not os.path.exists(path) or len(ta['run_id']) == 0:
            continue
        z = np.load(path)
        val_s = al.smooth(z['val'][va['pos']], va['row'])
        test_s = al.smooth(z['test'][ta['pos']], ta['row'])
        if calibration in ('all', 'exclude'):
            for r in e2.timing_aucs(fresh, test_sel, ta, test_s, test_events):
                timing_rows.append(dict(setting=setting, method=base, seed=seed, fold=fold, **r))
        candidates = np.unique(np.quantile(val_s, 1 - np.geomspace(1e-5, 0.6, e2.N_CANDIDATES)))
        fa_val = ev.fa_curve(val_s, va, H, candidates) / al.minutes(len(val_s))
        for rate in e2.RATES:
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


def do_evaluate():
    jobs = [('fresh', 'all', f) for f in range(5)]
    for c in LOCO_CORRUPTIONS:
        jobs += [(f'fresh_loco_{c}', cal, f) for cal in ('exclude', 'same') for f in range(5)]
    with mp.Pool(3) as pool:
        results = pool.map(job, jobs, chunksize=1)
    tables = [pd.DataFrame([r for res in results for r in res[i]]) for i in range(4)]
    pd.to_pickle(tables, os.path.join(r5.CACHE5, 'eval_fresh.pkl'))
    print([t.shape for t in tables])


if __name__ == '__main__':
    {'score': do_score, 'evaluate': do_evaluate}[sys.argv[1]]()
