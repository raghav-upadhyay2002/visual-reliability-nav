"""Checks of the round-3 numbers with slow code.   python eval/predictor_vs_ood/round3/check_round3.py
  1. placebo: one method / seed / fold recomputed with an all-pairs AUC loop (same fake impact times) = cache/placebo.pkl
  2. selection: warned collisions of one configuration on a validation fold recomputed with the picture-by-picture loop of round 1
  3. the 20 fake times per run are >= 10 s into the run and lie on picture times; runs with a collision are never used"""

import os
import sys
import zlib

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_common as r3                       # noqa: E402

r2 = r3.r2
import evaluate_round2 as e2                 # noqa: E402
import check_alarms_bruteforce as slowcheck  # noqa: E402

al, ev = e2.al, e2.ev
H = 2.0


def main():
    data = e2.get_data()
    meta = data.meta
    # 1 ----
    fold, base, seed = 2, 'sig', 3
    idx = np.where(meta.fold.values == fold)[0]
    a = ev.fold_arrays(data, idx)
    z = np.load(e2.score_file('main', base, seed, fold))
    smoothed = al.smooth(z['test'][a['pos']], a['row'])
    total, count, used_runs = 0.0, 0, 0
    for r in range(a['run_id'].max() + 1):
        sel = np.where(a['run_id'] == r)[0]
        if np.isfinite(a['t_coll'][sel[0]]):
            continue                                                  # collided runs are not placebo runs
        t, s = a['time_s'][sel], smoothed[sel]
        eligible = np.where(t >= 10.0)[0]
        if not len(eligible):
            continue
        used_runs += 1
        rng = np.random.default_rng(zlib.crc32(a['run'][sel[0]].encode()))
        for tf in t[rng.choice(eligible, size=20, replace=True)]:
            assert tf >= 10.0
            pos, neg = s[(t >= tf - H - 1e-9) & (t < tf - 1e-9)], s[t < tf - H - 1e-9]
            if len(pos) and len(neg):
                total += sum((p > q) + 0.5 * (p == q) for p in pos for q in neg) / (len(pos) * len(neg))
                count += 1
    table = pd.read_pickle(os.path.join(r3.CACHE3, 'placebo.pkl'))
    t = table[(table.method == base) & (table.seed == seed) & (table.fold == fold) & (table.kind == 'random')]
    assert count == t.n.sum() and abs(total - t.auc_sum.sum()) < 1e-6, (count, t.n.sum(), total, t.auc_sum.sum())
    print(f'1. placebo, {base} seed {seed} fold {fold}: {count} fake impacts in {used_runs} runs, mean AUC {total / count:.3f} (all-pairs loop = table)')
    # 2 ----
    name, seed, fold = 'pic_cc_H3', 2, 1
    val_idx = np.where(meta.fold.values == (fold + 1) % 5)[0]
    va = ev.fold_arrays(data, val_idx)
    events = ev.events_in(data, va)
    coll = events[events.kind == 'collision']
    z = np.load(r3.score_path(name, seed, fold))
    s = al.smooth(z['val'][va['pos']], va['row'])
    runs = pd.read_csv(os.path.join(r3.CACHE3, 'selection_runs.csv'))
    row = runs[(runs.config == name) & (runs.seed == seed) & (runs.fold == fold)].iloc[0]
    for rate in (1.0, 2.0):
        candidates = np.unique(np.quantile(s, 1 - np.geomspace(1e-5, 0.6, e2.N_CANDIDATES)))
        fa = np.array([slowcheck.slow(s, va, thr, H)[0] for thr in candidates[::1]]) / al.minutes(len(s))
        ok = np.where(fa <= rate)[0]
        i = ok[0] if len(ok) else len(candidates) - 1
        leads = slowcheck.slow(s, va, candidates[i], H)[1]
        mine = sum(1 for v in leads.values() if v >= 1.0 - 1e-9)
        assert mine == row[f'warned_{rate:g}'], (rate, mine, row[f'warned_{rate:g}'])
        print(f'2. {name} seed {seed} validation fold {(fold + 1) % 5}, {rate:g} /min: {mine} of {len(coll)} collisions warned >= 1 s (slow loop = table)')
    print('all checks passed')


if __name__ == '__main__':
    main()
