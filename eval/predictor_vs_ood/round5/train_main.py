"""Round 5, part A: train the main-setting models of the frozen setup on ALL old data and KEEP the weights.

  python eval/predictor_vs_ood/round5/train_main.py        (about 1 hour on the GPU; existing files are skipped)

For each test fold k (maze group k), seed 0-4: ours (picture; picture + signals; close call within 3 s), OOD-KL (VIB) and OOD-AE
(12 epochs on about 50,000 clean pictures of the 3 training maze groups, as in round 2). Model for test fold k trains on 3 maze
groups and validates on group k+1. Saves cache/scores/main__<name>_s<seed>__fold<k>.npz (val = old validation fold, test = old test
fold) and models/main__<name>_s<seed>__fold<k>.pt. The monitor of the closed loop and the fresh test use these weights.
"""

import os
import sys
import time

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r5_common as r5                       # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(r5.HERE), 'round4'))
import frozen_loco as fl                     # noqa: E402  (train_keep)

sys.path.insert(0, r5.r2.PARENT)
import train_lib as tl                       # noqa: E402

OOD_EPOCHS = 12


def main():
    os.makedirs(r5.SCORES5, exist_ok=True)
    os.makedirs(r5.MODELS5, exist_ok=True)
    data = r5.r2.Data2()
    clean_images, clean_table = data.clean_set()
    for fold in range(5):
        fc = tl.FoldCache(data, fold)
        val, test = fc.parts['val'], fc.parts['test']
        rng = np.random.default_rng(fold)                                          # the same clean pictures as in round 2
        train_rows = np.where(~clean_table.fold.isin([fold, fc.val_fold]))[0]
        train_rows = np.sort(rng.choice(train_rows, size=min(r5.r2.CLEAN_TRAIN_MAX, len(train_rows)), replace=False))
        clean_train = torch.from_numpy(np.ascontiguousarray(clean_images[train_rows])).to(tl.DEVICE)
        for seed in r5.SEEDS:
            for name in r5.MAIN_NAMES:
                tag = f'main__{name}_s{seed}__fold{fold}'
                path = os.path.join(r5.SCORES5, tag + '.npz')
                if os.path.exists(path):
                    continue
                t0 = time.time()
                if name.startswith('ood'):
                    kind = name.split('_')[1]
                    model = tl.train_ood(kind, clean_train, OOD_EPOCHS, seed=seed)
                    v, t, note = tl.score_images(model, val), tl.score_images(model, test), ''
                else:
                    model, a, epoch = fl.train_keep(fc, name.startswith('sig'), None, seed)
                    v, t = tl.predict(model, val, name.startswith('sig')), tl.predict(model, test, name.startswith('sig'))
                    note = f', val AUC {a:.3f}, epoch {epoch}'
                np.savez_compressed(path, val=v.astype(np.float32), test=t.astype(np.float32))
                torch.save(model.state_dict(), os.path.join(r5.MODELS5, tag + '.pt'))
                print(f'{tag}{note}, {time.time() - t0:.0f} s', flush=True)
        fc.free()
        del clean_train


if __name__ == '__main__':
    main()
