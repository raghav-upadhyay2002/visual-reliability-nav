"""Round 3, part 1: placebo timing. The same within-run timing AUC as in round 2, but with a FAKE impact in runs that had no collision.

  fake impact 'random': 20 random picture times per run, at least 10 s into the run (the same times for every method)
  fake impact 'end'   : the end of the run (the run ended by reaching the ball or by the time limit)
AUC: pictures in the 2 s before the fake impact vs the earlier pictures of the same run (smoothed score, 0.5 = nothing).
Uses the round-2 scores of the main setting (maze folds); writes cache/placebo.pkl (sums per maze, for bootstrapping).

  python eval/predictor_vs_ood/round3/placebo.py
"""

import multiprocessing as mp
import os
import sys
import zlib

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_common as r3                       # noqa: E402

r2 = r3.r2
import evaluate_round2 as e2                 # noqa: E402

al, ev = e2.al, e2.ev
H = 2.0
N_DRAWS = 20
MIN_TIME_S = 10.0


def auc_of(s, pos, neg):
    sel = pos | neg
    y = pos[sel]
    ranks = rankdata(s[sel])
    return (ranks[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())


def job(fold):
    data = e2.get_data()
    meta = data.meta
    idx = np.where(meta.fold.values == fold)[0]
    a = ev.fold_arrays(data, idx)
    outcome = meta.outcome.values[idx[a['pos']]]
    run_id, time_s = a['run_id'], a['time_s']
    starts = np.searchsorted(run_id, np.arange(run_id.max() + 1), side='left')
    ends = np.searchsorted(run_id, np.arange(run_id.max() + 1), side='right')
    runs = [r for r in range(run_id.max() + 1) if not np.isfinite(a['t_coll'][starts[r]])]      # runs without a collision
    # fake impact times, the same for every method
    plan = []
    for r in runs:
        t = time_s[starts[r]:ends[r]]
        rng = np.random.default_rng(zlib.crc32(a['run'][starts[r]].encode()))
        eligible = np.where(t >= MIN_TIME_S)[0]
        draws = t[rng.choice(eligible, size=N_DRAWS, replace=True)] if len(eligible) else np.array([])
        end = t[-1] + al.PICTURE_EVERY_S if len(t) >= 6 else None
        plan.append((r, t, draws, end))
    rows = []
    for base, seed in e2.method_list():
        z = np.load(e2.score_file('main', base, seed, fold))
        smoothed = al.smooth(z['test'][a['pos']], a['row'])
        sums = {}
        for r, t, draws, end in plan:
            s = smoothed[starts[r]:ends[r]]
            key_extra = (a['world'][starts[r]], outcome[starts[r]])
            for kind, times in (('random', draws), ('end', [] if end is None else [end])):
                for tf in times:
                    pos = (t >= tf - H - 1e-9) & (t < tf - 1e-9)
                    neg = t < tf - H - 1e-9
                    if pos.sum() == 0 or neg.sum() == 0:
                        continue
                    key = (kind,) + key_extra
                    total, count = sums.get(key, (0.0, 0))
                    sums[key] = (total + auc_of(s, pos, neg), count + 1)
        for (kind, world, out), (total, count) in sums.items():
            rows.append(dict(method=base, seed=seed, fold=fold, kind=kind, world=world, outcome=out, auc_sum=total, n=count))
    return rows


def main():
    with mp.Pool(3) as pool:
        results = pool.map(job, range(5), chunksize=1)
    table = pd.DataFrame([r for res in results for r in res])
    os.makedirs(r3.CACHE3, exist_ok=True)
    table.to_pickle(os.path.join(r3.CACHE3, 'placebo.pkl'))
    print(table.groupby(['method', 'kind']).apply(lambda g: g.auc_sum.sum() / g.n.sum(), include_groups=False).round(3).to_string())


if __name__ == '__main__':
    main()
