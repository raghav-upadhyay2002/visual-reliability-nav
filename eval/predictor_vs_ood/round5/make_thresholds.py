"""Round 5: the thresholds of the closed loop, chosen offline on the OLD validation fold (frozen setup).

  python eval/predictor_vs_ood/round5/make_thresholds.py      -> thresholds.json, thresholds.csv

Same rule as evaluate_round2.job: the lowest threshold whose false alarms per minute on the validation fold (all its runs) are
<= the target (1 false alarm per minute for the monitor; 2 is stored too). thresholds.json[name][seed][fold] = the 1/min threshold.
"""

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r5_common as r5                       # noqa: E402

sys.path.insert(0, r5.r2.PARENT)
import alarms as al                          # noqa: E402
import evaluate as ev                        # noqa: E402

sys.path.insert(0, os.path.join(r5.HERE, '..', 'round2'))
import evaluate_round2 as e2                 # noqa: E402

H = r5.r2.HORIZON


def choose(data, fold, val_scores, rate):
    """threshold for `rate` false alarms/min on the validation fold of test fold `fold`; returns (threshold, val FA/min, reached)"""
    val_idx = np.where(data.meta.fold.values == (fold + 1) % 5)[0]
    va = ev.fold_arrays(data, val_idx)
    val_s = al.smooth(val_scores[va['pos']], va['row'])
    candidates = np.unique(np.quantile(val_s, 1 - np.geomspace(1e-5, 0.6, e2.N_CANDIDATES)))
    fa_val = ev.fa_curve(val_s, va, H, candidates) / al.minutes(len(val_s))
    ok = np.where(fa_val <= rate)[0]
    i = ok[0] if len(ok) else len(candidates) - 1
    return candidates[i], fa_val[i], bool(len(ok))


def main():
    data = r5.r2.Data2()
    out, rows = {}, []
    for name in r5.MAIN_NAMES:
        out[name] = {}
        for seed in r5.SEEDS:
            out[name][str(seed)] = {}
            for fold in range(5):
                path = os.path.join(r5.SCORES5, f'main__{name}_s{seed}__fold{fold}.npz')
                if not os.path.exists(path):
                    continue
                z = np.load(path)
                for rate in (1.0, 2.0):
                    thr, fa, reached = choose(data, fold, z['val'], rate)
                    rows.append(dict(name=name, seed=seed, fold=fold, rate=rate, threshold=thr, val_fa_per_min=fa, reached=reached))
                    if rate == 1.0:
                        out[name][str(seed)][str(fold)] = float(thr)
    json.dump(out, open(os.path.join(r5.HERE, 'thresholds.json'), 'w'), indent=1)
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(r5.HERE, 'thresholds.csv'), index=False)
    print(table[(table.rate == 1.0) & (table.seed == 0)].to_string())


if __name__ == '__main__':
    main()
