"""Round 3, part 3: re-choose the label type (collision / close call) and the training horizon H (1, 2, 3 s) of our two predictors.

  python eval/predictor_vs_ood/round3/select_labels.py select    # chooses with VALIDATION folds only -> cache/selection.csv
  python eval/predictor_vs_ood/round3/select_labels.py test      # then looks at the test folds of all 12 configurations -> cache/eval_configs.pkl

Selection rule (validation data only, 5 seeds): for every configuration, pool the 5 validation folds (each maze group is the
validation fold once; 31 collisions), choose the threshold on that validation fold for 1 and for 2 false alarms per minute
(false-alarm rule with H = 2 s for every configuration, so they are comparable), and count the collisions warned >= 1 s early.
Score = mean of the two shares, averaged over the 5 seeds. Tie-break / second number: validation AUC for "collision within 2 s".
The test folds are NOT used for the choice.
"""

import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_common as r3                       # noqa: E402

r2 = r3.r2
import evaluate_round2 as e2                 # noqa: E402

al, ev = e2.al, e2.ev
H = r2.HORIZON


def val_job(fold):
    """validation fold = fold+1 of the maze groups, as in round 2: scores of the models trained for test fold `fold`"""
    data = e2.get_data()
    meta = data.meta
    val_idx = np.where(meta.fold.values == (fold + 1) % 5)[0]
    va = ev.fold_arrays(data, val_idx)
    events = ev.events_in(data, va)
    coll = events[events.kind == 'collision']
    t_to_coll = meta.t_to_collision.values[val_idx[va['pos']]]
    pos_label = t_to_coll <= 2.0
    rows = []
    for name in r3.config_names():
        for seed in r3.SEEDS:
            z = np.load(r3.score_path(name, seed, fold))
            raw = z['val'][va['pos']]
            s = al.smooth(raw, va['row'])
            candidates = np.unique(np.quantile(s, 1 - np.geomspace(1e-5, 0.6, e2.N_CANDIDATES)))
            fa = ev.fa_curve(s, va, H, candidates) / al.minutes(len(s))
            row = dict(config=name, seed=seed, fold=fold, n_collisions=len(coll))
            ranks = rankdata(raw)
            row['val_auc_coll2s'] = (ranks[pos_label].sum() - pos_label.sum() * (pos_label.sum() + 1) / 2) / (pos_label.sum() * (~pos_label).sum())
            for rate in (1.0, 2.0):
                ok = np.where(fa <= rate)[0]
                i = ok[0] if len(ok) else len(candidates) - 1
                filled = al.alarm_state(s, va['run_id'], candidates[i])
                leads = al.leads_before_events(filled, va['run_id'], va['time_s'], coll.run_id.values, coll.time_s.values, H)
                row[f'warned_{rate:g}'] = int((leads >= 1.0 - 1e-9).sum())
                row[f'fa_{rate:g}'] = fa[i]
            rows.append(row)
    return rows


def test_job(fold):
    names = r3.config_names()
    e2.BASES, e2.SEEDED = names, names
    e2.score_file = lambda setting, base, seed, f: r3.score_path(base, seed, f)
    return e2.job(('main', 'all', fold))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'select'
    with mp.Pool(3) as pool:
        if mode == 'select':
            res = pool.map(val_job, range(5), chunksize=1)
            t = pd.DataFrame([r for x in res for r in x])
            t.to_csv(os.path.join(r3.CACHE3, 'selection_runs.csv'), index=False)
            g = t.groupby(['config', 'seed']).agg(w1=('warned_1', 'sum'), w2=('warned_2', 'sum'), n=('n_collisions', 'sum'), auc=('val_auc_coll2s', 'mean'),
                                                  fa1=('fa_1', 'mean'), fa2=('fa_2', 'mean')).reset_index()
            g['score'] = (g.w1 + g.w2) / 2 / g.n
            out = g.groupby('config').agg(score=('score', 'mean'), score_min=('score', 'min'), score_max=('score', 'max'), warned_at_1=('w1', 'mean'),
                                          warned_at_2=('w2', 'mean'), n=('n', 'first'), val_auc=('auc', 'mean'), fa1=('fa1', 'mean'), fa2=('fa2', 'mean')).reset_index()
            out['model'] = out.config.str.split('_').str[0]
            out = out.sort_values(['model', 'score'], ascending=[True, False])
            out.to_csv(os.path.join(r3.CACHE3, 'selection.csv'), index=False, float_format='%.4f')
            pd.set_option('display.width', 250)
            print(out.round(3).to_string(index=False))
        else:
            res = pool.map(test_job, range(5), chunksize=1)
            tables = [pd.DataFrame([r for x in res for r in x[i]]) for i in range(4)]
            pd.to_pickle(tables, os.path.join(r3.CACHE3, 'eval_configs.pkl'))
            print([t.shape for t in tables])


if __name__ == '__main__':
    main()
