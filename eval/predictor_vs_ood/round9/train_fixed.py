"""Round 9, A1: train ours (picture only / picture + signals) again with the label fix of r9_data.py (the last H seconds of a run that
ended by the time limit are not "no event"), same code, data, folds, pool, epochs as the frozen setup (train_lib.train_predictor).

  python eval/predictor_vs_ood/round9/train_fixed.py [seeds]   -> models/ (weights), cache/ (scores), train_fixed.log
Scores of fold k's model: old validation and test pictures, and the fresh (top-up) pictures of the maze group k.
"""

import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_common as r9                                   # noqa: E402
import r9_data as rd                                     # noqa: E402

PVO = r9.r8.dg.PVO
sys.path.insert(0, PVO)
import models as nets                                    # noqa: E402
import train_lib as tl                                   # noqa: E402

MODELS = os.path.join(r9.HERE, 'models')
CACHE = os.path.join(r9.HERE, 'cache')
NAMES = {'pic_cc_H3': False, 'sig_cc_H3': True}


def train_one(fc, use_signals, seed):
    """tl.train_predictor, but returning the model too"""
    torch.manual_seed(seed)
    np.random.seed(seed)
    pool, val = fc.parts['pool'], fc.parts['val']
    y_pool, ok_pool = tl.labels(pool['t_coll'], pool['t_cc'], pool['in_cc'], 'close_call', rd.H)
    y_val, ok_val = tl.labels(val['t_coll'], val['t_cc'], val['in_cc'], 'close_call', rd.H)
    pos = torch.from_numpy(np.where(y_pool & ok_pool)[0]).to(tl.DEVICE)
    neg = torch.from_numpy(np.where(~y_pool & ok_pool)[0]).to(tl.DEVICE)
    model = nets.PictureNet(use_signals).to(tl.DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-3)
    best = (-1.0, None, 0)
    for epoch in range(tl.EPOCHS):
        model.train()
        for _ in range(tl.STEPS_PER_EPOCH):
            i = torch.cat([pos[torch.randint(len(pos), (tl.BATCH // 2,), device=tl.DEVICE)], neg[torch.randint(len(neg), (tl.BATCH // 2,), device=tl.DEVICE)]])
            target = torch.cat([torch.ones(tl.BATCH // 2), torch.zeros(tl.BATCH // 2)]).to(tl.DEVICE)
            logit = model(tl.augment(nets.to_float(pool['img'][i])), pool['sig'][i] if use_signals else None)
            loss = torch.nn.functional.binary_cross_entropy_with_logits(logit, target)
            opt.zero_grad()
            loss.backward()
            opt.step()
        a = tl.auc(tl.predict(model, val, use_signals)[ok_val], y_val[ok_val])
        if a > best[0]:
            best = (a, {k: v.clone() for k, v in model.state_dict().items()}, epoch)
    model.load_state_dict(best[1])
    return model, best[0], best[2]


def main():
    seeds = [int(s) for s in sys.argv[1:]] or list(range(5))
    os.makedirs(MODELS, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    old, fresh = rd.Cache('old'), rd.Cache('fresh')
    for fold in range(5):
        fc = tl.FoldCache(old, fold)
        idx = np.where(fresh.meta.fold.values == fold)[0]
        part = dict(idx=idx, img=torch.from_numpy(np.ascontiguousarray(fresh.images[idx])).to(tl.DEVICE),
                    sig=nets.prepare_signals(torch.from_numpy(fresh.signals[idx]).to(tl.DEVICE)))
        for name, use_signals in NAMES.items():
            for seed in seeds:
                model, a, epoch = train_one(fc, use_signals, seed)
                torch.save(model.state_dict(), os.path.join(MODELS, f'fixed__{name}_s{seed}__fold{fold}.pt'))
                np.savez_compressed(os.path.join(CACHE, f'fixed__{name}_s{seed}__fold{fold}.npz'),
                                    val=tl.predict(model, fc.parts['val'], use_signals), test=tl.predict(model, fc.parts['test'], use_signals),
                                    fresh=tl.predict(model, part, use_signals))
                print(f'fixed__{name}_s{seed}__fold{fold}, val AUC {a:.3f}, epoch {epoch}', flush=True)
        fc.free()
        del part
        torch.cuda.empty_cache()


if __name__ == '__main__':
    main()
