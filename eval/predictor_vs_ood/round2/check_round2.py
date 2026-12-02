"""Checks of the round-2 numbers with slow, obvious code.   python eval/predictor_vs_ood/round2/check_round2.py
  1. collisions warned and false alarms of three methods (all 5 folds, target 1/min) recomputed with a picture-by-picture loop
     (the loop from round 1, check_alarms_bruteforce.py) from the saved scores and thresholds
  2. the within-run timing AUC of every collision of two methods recomputed by comparing all pairs (no ranking tricks)
  3. the corruption-only score really is the training-set collision rate of the run's corruption and severity
  4. the stretched reduced_fov pictures have no black columns"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_common as r2                       # noqa: E402

pv = r2.pv
import alarms as al                          # noqa: E402
import check_alarms_bruteforce as slowcheck  # noqa: E402
import evaluate as ev                        # noqa: E402

H = 2


def main():
    data = r2.Data2()
    meta = data.meta
    rates, events, corr, timing = pd.read_pickle(os.path.join(r2.CACHE2, 'eval_round2.pkl'))
    # 1 ----
    for base, seed in [('pic', 3), ('ood_vib', 1), ('corr_only', 0)]:
        total_fa, caught, minutes = 0, 0, 0.0
        for fold in range(5):
            a = ev.fold_arrays(data, np.where(meta.fold.values == fold)[0])
            z = np.load(os.path.join(r2.SCORES2, f'main__{base}_s{seed}__fold{fold}.npz'))
            smoothed = al.smooth(z['test'][a['pos']], a['row'])
            thr = rates[(rates.setting == 'main') & (rates.method == base) & (rates.seed == seed) & (rates.rate == 1.0) & (rates.fold == fold)].threshold.iloc[0]
            fa, leads = slowcheck.slow(smoothed, a, thr, H)
            total_fa += fa
            minutes += al.minutes(len(smoothed))
            caught += sum(1 for v in leads.values() if v >= 1.0 - 1e-9)
        r = rates[(rates.setting == 'main') & (rates.method == base) & (rates.seed == seed) & (rates.rate == 1.0)]
        e = events[(events.setting == 'main') & (events.method == base) & (events.seed == seed) & (events.rate == 1.0) & (events.kind == 'collision')]
        assert total_fa == r.test_false_alarms.sum() and caught == (e.lead_s >= 1.0 - 1e-9).sum(), (base, total_fa, caught)
        print(f'1. {base} seed {seed}: {caught}/{len(e)} collisions warned >= 1 s early, {total_fa / minutes:.2f} false alarms/min (slow loop = table)')
    # 2 ----
    for base, seed in [('pic', 0), ('sig', 2)]:
        mine = []
        for fold in range(5):
            idx = np.where(meta.fold.values == fold)[0]
            a = ev.fold_arrays(data, idx)
            z = np.load(os.path.join(r2.SCORES2, f'main__{base}_s{seed}__fold{fold}.npz'))
            smoothed = al.smooth(z['test'][a['pos']], a['row'])
            for run_id in np.unique(a['run_id']):
                sel = a['run_id'] == run_id
                tc = a['t_coll'][sel][0]
                if not np.isfinite(tc):
                    continue
                t, s = a['time_s'][sel], smoothed[sel]
                pos, neg = s[(t >= tc - H - 1e-9)], s[t < tc - H - 1e-9]
                if len(pos) and len(neg):
                    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
                    mine.append(wins / (len(pos) * len(neg)))
        t = timing[(timing.setting == 'main') & (timing.method == base) & (timing.seed == seed) & (timing.kind == 'collision')]
        assert len(t) == len(mine) and abs(np.mean(mine) - t.auc.mean()) < 1e-9, (base, np.mean(mine), t.auc.mean())
        print(f'2. {base} seed {seed}: timing AUC over {len(mine)} collisions = {np.mean(mine):.3f} (all-pairs loop = table)')
    # 3 ----
    z = np.load(os.path.join(r2.SCORES2, 'main__corr_only_s0__fold0.npz'))['test']
    test_idx = np.where(meta.fold.values == 0)[0]
    train_runs = meta[~meta.fold.isin([0, 1])].groupby('run').agg(c=('t_to_collision', lambda s: bool(np.isfinite(s).any())), corruption=('corruption', 'first'), severity=('severity', 'first'))
    for c, s in [('reduced_fov', 5), ('occlusion', 4), ('clean', 0)]:
        runs = train_runs[(train_runs.corruption == c) & (train_runs.severity == s)]
        picture = test_idx[(meta.corruption.values[test_idx] == c) & (meta.severity.values[test_idx] == s)][0]
        score = z[np.where(test_idx == picture)[0][0]]
        assert abs(score - runs.c.mean()) < 1e-6, (c, s, score, runs.c.mean())
        print(f'3. corruption-only score for {c} {s}: {score:.4f} = {int(runs.c.sum())} collided of {len(runs)} training runs')
    # 4 ----
    rf = np.where((meta.corruption.values == 'reduced_fov'))[0][::500]
    dark = [(data.images[i].sum(axis=(0, 2)) == 0).sum() for i in rf]
    print(f'4. black columns in {len(rf)} sampled reduced_fov pictures: max {max(dark)}')
    assert max(dark) == 0
    print('all checks passed')


if __name__ == '__main__':
    main()
