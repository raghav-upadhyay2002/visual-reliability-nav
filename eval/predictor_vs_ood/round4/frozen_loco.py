"""Round 4, step 2: leave-one-corruption-out with the FROZEN setup (close call within 3 s), 5 seeds, weights kept.

  python eval/predictor_vs_ood/round4/frozen_loco.py        (about 45 minutes on the GPU; existing files are skipped)

For each held-out corruption C (reduced_fov, occlusion, motion_blur, defocus_blur), each test fold and seed: train both
predictors without C (training AND validation), save the scores of the validation and test fold (cache/scores/) and the
weights (models/, small) so the same models can score the fresh runs later.
OOD models, Random, Blocked and Corruption-only never see a corruption: their round-2 scores are used.
"""

import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r4_common as r4                       # noqa: E402

sys.path.insert(0, r4.r2.PARENT)
import models as nets                        # noqa: E402
import train_lib as tl                       # noqa: E402


def train_keep(fc, use_signals, exclude_corruption, seed):
    """the same training as train_lib.train_predictor (label close call, H = 3 s), but also returns the best model"""
    torch.manual_seed(seed)
    np.random.seed(seed)
    pool, val = fc.parts['pool'], fc.parts['val']
    y_pool, ok_pool = tl.labels(pool['t_coll'], pool['t_cc'], pool['in_cc'], 'close_call', r4.LABEL_HORIZON)
    y_val, ok_val = tl.labels(val['t_coll'], val['t_cc'], val['in_cc'], 'close_call', r4.LABEL_HORIZON)
    if exclude_corruption:
        ok_pool = ok_pool & (pool['corruption'] != exclude_corruption)
        ok_val = ok_val & (val['corruption'] != exclude_corruption)
    pos = torch.from_numpy(np.where(y_pool & ok_pool)[0]).to(tl.DEVICE)
    neg = torch.from_numpy(np.where(~y_pool & ok_pool)[0]).to(tl.DEVICE)
    model = nets.PictureNet(use_signals).to(tl.DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-3)
    best = (-1.0, None, 0)
    for epoch in range(tl.EPOCHS):
        model.train()
        for _ in range(tl.STEPS_PER_EPOCH):
            ip = pos[torch.randint(len(pos), (tl.BATCH // 2,), device=tl.DEVICE)]
            ineg = neg[torch.randint(len(neg), (tl.BATCH // 2,), device=tl.DEVICE)]
            i = torch.cat([ip, ineg])
            target = torch.cat([torch.ones(tl.BATCH // 2), torch.zeros(tl.BATCH // 2)]).to(tl.DEVICE)
            x = tl.augment(nets.to_float(pool['img'][i]))
            loss = F.binary_cross_entropy_with_logits(model(x, pool['sig'][i] if use_signals else None), target)
            opt.zero_grad()
            loss.backward()
            opt.step()
        a = tl.auc(tl.predict(model, val, use_signals)[ok_val], y_val[ok_val])
        if a > best[0]:
            best = (a, {k: v.clone() for k, v in model.state_dict().items()}, epoch)
    model.load_state_dict(best[1])
    return model, best[0], best[2]


def main():
    os.makedirs(r4.SCORES4, exist_ok=True)
    data = r4.r2.Data2()
    for fold in range(5):
        fc = tl.FoldCache(data, fold)
        for corruption in r4.pv.DANGER_CORRUPTIONS:
            for seed in r4.SEEDS:
                for name, use_signals in [('pic_cc_H3', False), ('sig_cc_H3', True)]:
                    tag = f'loco_{corruption}__{name}_s{seed}__fold{fold}'
                    path = os.path.join(r4.SCORES4, tag + '.npz')
                    if os.path.exists(path):
                        continue
                    t0 = time.time()
                    model, a, epoch = train_keep(fc, use_signals, corruption, seed)
                    np.savez_compressed(path, val=tl.predict(model, fc.parts['val'], use_signals).astype(np.float32),
                                        test=tl.predict(model, fc.parts['test'], use_signals).astype(np.float32))
                    torch.save(model.state_dict(), os.path.join(r4.MODELS4, tag + '.pt'))
                    print(f'{tag}: val AUC {a:.3f}, epoch {epoch}, {time.time() - t0:.0f} s', flush=True)
        fc.free()


if __name__ == '__main__':
    main()
