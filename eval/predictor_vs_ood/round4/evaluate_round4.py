"""Round 4, step 2: false alarms, lead times and timing AUC of the frozen setup on the held-out corruptions.

  python eval/predictor_vs_ood/round4/evaluate_round4.py       -> cache/eval_loco.pkl

Same code as round 2 (evaluate_round2.job): thresholds from the OLD validation fold, calibration A (validation without the
held-out corruption) and B (validation of the held-out corruption), test = only the runs of the held-out corruption.
Ours = close call within 3 s (frozen); OOD, Random, Blocked and Corruption-only = the round-2 scores.
"""

import multiprocessing as mp
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r4_common as r4                       # noqa: E402

r2 = r4.r2
import evaluate_round2 as e2                 # noqa: E402


def patch():
    e2.BASES, e2.SEEDED = r4.BASES, r4.SEEDED

    def score_file(setting, base, seed, fold):
        if base in r4.FROZEN.values():
            return os.path.join(r4.SCORES4, f'{setting}__{base}_s{seed}__fold{fold}.npz')
        return os.path.join(r2.SCORES2, f'main__{base}_s{seed}__fold{fold}.npz')
    e2.score_file = score_file


def job(args):
    patch()
    return e2.job(args)


def main():
    jobs = [(f'loco_{c}', cal, f) for c in r4.pv.DANGER_CORRUPTIONS for cal in ('exclude', 'same') for f in range(5)]
    with mp.Pool(3) as pool:
        results = pool.map(job, jobs, chunksize=1)
    tables = [pd.DataFrame([r for res in results for r in res[i]]) for i in range(4)]
    pd.to_pickle(tables, os.path.join(r4.CACHE4, 'eval_loco.pkl'))
    print([t.shape for t in tables])


if __name__ == '__main__':
    main()
