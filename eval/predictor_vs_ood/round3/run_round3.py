"""Round 3, part 3: train the other label / horizon configurations of our two predictors (round-2 data, 5 seeds).

  python eval/predictor_vs_ood/round3/run_round3.py      (about 50 minutes on the GPU; existing files are skipped)

The two configurations of round 2 (picture-only: close call, H = 2; picture + signals: collision, H = 2) are not re-trained.
Scores: cache/scores/main__<model>_<label>_H<h>_s<seed>__fold<k>.npz  (validation and test fold, as in round 2).
Evaluation always uses H = 2 for the false-alarm rule, so configurations with different training horizons are comparable.
"""

import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_common as r3                       # noqa: E402

r2 = r3.r2
sys.path.insert(0, r2.PARENT)
import train_lib as tl                       # noqa: E402

LABEL = {'coll': 'collision', 'cc': 'close_call'}


def main():
    os.makedirs(r3.SCORES3, exist_ok=True)
    data = r2.Data2()
    for fold in range(5):
        fc = tl.FoldCache(data, fold)
        for name in r3.config_names():
            model, kind, horizon = name.split('_')
            for seed in r3.SEEDS:
                path = r3.score_path(name, seed, fold)
                if os.path.exists(path):
                    continue
                t0 = time.time()
                v, t, a, e = tl.train_predictor(fc, LABEL[kind], int(horizon[1:]), model == 'sig', seed=seed)
                np.savez_compressed(path, val=v.astype(np.float32), test=t.astype(np.float32))
                print(f'fold {fold} {name} seed {seed}: val AUC (own label) {a:.3f}, {time.time() - t0:.0f} s', flush=True)
        fc.free()


if __name__ == '__main__':
    main()
