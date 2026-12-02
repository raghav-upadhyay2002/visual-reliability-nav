"""Step 2: train everything on the OLD data and keep scores and weights. Needs a GPU. Existing files are skipped.

    python eval/predictor/train.py main       our two predictors, OOD-KL, OOD-AE (5 folds x 5 seeds, about 1 hour),
                                              plus the baselines that need no training
    python eval/predictor/train.py heldout    our two predictors without one danger corruption (about 45 minutes)

Fold k: test on maze group k, validate on group k+1, train on the other 3 (common.make_folds).
Writes cache/scores/<setting>__<method>_s<seed>__fold<k>.npz (val = validation fold, test = test fold) and
weights/<same name>.pt. Labels come from the simulator truth and are used ONLY as training targets.
"""

import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c                           # noqa: E402
import models as nets                        # noqa: E402

DEVICE = 'cuda'
POOL_FRACTION = 0.15          # share of ordinary (mostly safe) training pictures kept in the pool; all dangerous ones are kept
BATCH = 128
EPOCHS = 12
STEPS_PER_EPOCH = 120
OOD_EPOCHS = 12
CLEAN_TRAIN_MAX = 50000       # clean pictures the OOD models learn from


def labels(t_collision, t_close_call, in_close_call, horizon):
    """y = a collision or close call comes within `horizon` s. usable = False for pictures that are already inside a
    close call and not positive (their label is unclear)."""
    positive = (t_collision <= horizon) | (t_close_call <= horizon)
    return positive, positive | ~in_close_call


def auc(score, y):
    n_pos, n_neg = int(y.sum()), int((~y).sum())
    if n_pos == 0 or n_neg == 0:
        return float('nan')
    ranks = rankdata(score)
    return float((ranks[y].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def to_gpu(data, idx):
    """the pictures and signals of the rows idx, on the GPU"""
    return dict(idx=idx, img=torch.from_numpy(np.ascontiguousarray(data.images[idx])).to(DEVICE),
                sig=nets.prepare_signals(torch.from_numpy(data.signals[idx]).to(DEVICE)))


def split_indices(meta, test_fold):
    """(training rows, validation rows, test rows) of one test fold"""
    fold = meta.fold.values
    val_fold = (test_fold + 1) % c.FOLDS
    return (np.where((fold != test_fold) & (fold != val_fold))[0], np.where(fold == val_fold)[0],
            np.where(fold == test_fold)[0])


class FoldData:
    """GPU copies of what one test fold needs: a training pool, the validation fold, the test fold."""

    def __init__(self, data, test_fold):
        meta = data.meta
        self.train_all_idx, val_idx, test_idx = split_indices(meta, test_fold)
        rng = np.random.default_rng(test_fold)
        danger = ((meta.t_to_collision.values[self.train_all_idx] <= 3.0)
                  | (meta.t_to_close_call.values[self.train_all_idx] <= 3.0))
        pool_idx = self.train_all_idx[danger | (rng.random(len(self.train_all_idx)) < POOL_FRACTION)]
        self.parts = {}
        for name, idx in [('pool', pool_idx), ('val', val_idx), ('test', test_idx)]:
            self.parts[name] = dict(to_gpu(data, idx), t_coll=meta.t_to_collision.values[idx],
                                    t_cc=meta.t_to_close_call.values[idx], in_cc=meta.in_close_call.values[idx],
                                    corruption=meta.corruption.values[idx])

    def free(self):
        self.parts = {}
        torch.cuda.empty_cache()


def augment(x):
    """x: N x 3 x 48 x 64 in 0..1. brightness jitter per picture and a small shift of the whole batch"""
    gain = 0.8 + 0.4 * torch.rand(len(x), 1, 1, 1, device=x.device)
    x = (x * gain).clamp(0, 1)
    dx, dy = np.random.randint(-3, 4), np.random.randint(-3, 4)
    return torch.roll(x, shifts=(dy, dx), dims=(2, 3))


@torch.no_grad()
def predict(model, part, use_signals):
    model.eval()
    out = []
    for i in range(0, len(part['idx']), 8192):
        x = nets.to_float(part['img'][i:i + 8192])
        out.append(torch.sigmoid(model(x, part['sig'][i:i + 8192] if use_signals else None)).cpu())
    return torch.cat(out).numpy()


@torch.no_grad()
def score_images(model, part):
    """OOD score of every picture"""
    model.eval()
    return torch.cat([model.score(nets.to_float(part['img'][i:i + 8192])).cpu()
                      for i in range(0, len(part['idx']), 8192)]).numpy()


def train_predictor(fold_data, use_signals, seed, exclude_corruption=None):
    """'Ours' (label: close call within 3 s). Returns (model at its best validation epoch, that AUC, the epoch).
    exclude_corruption: removed from training AND validation (held-out corruption)."""
    torch.manual_seed(seed)
    np.random.seed(seed)
    pool, val = fold_data.parts['pool'], fold_data.parts['val']
    y_pool, ok_pool = labels(pool['t_coll'], pool['t_cc'], pool['in_cc'], c.LABEL_HORIZON)
    y_val, ok_val = labels(val['t_coll'], val['t_cc'], val['in_cc'], c.LABEL_HORIZON)
    if exclude_corruption:
        ok_pool = ok_pool & (pool['corruption'] != exclude_corruption)
        ok_val = ok_val & (val['corruption'] != exclude_corruption)
    pos = torch.from_numpy(np.where(y_pool & ok_pool)[0]).to(DEVICE)
    neg = torch.from_numpy(np.where(~y_pool & ok_pool)[0]).to(DEVICE)

    model = nets.PictureNet(use_signals).to(DEVICE)
    optimiser = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-3)
    best = (-1.0, None, 0)
    for epoch in range(EPOCHS):
        model.train()
        for _ in range(STEPS_PER_EPOCH):
            i = torch.cat([pos[torch.randint(len(pos), (BATCH // 2,), device=DEVICE)],
                           neg[torch.randint(len(neg), (BATCH // 2,), device=DEVICE)]])
            target = torch.cat([torch.ones(BATCH // 2), torch.zeros(BATCH // 2)]).to(DEVICE)
            x = augment(nets.to_float(pool['img'][i]))
            loss = F.binary_cross_entropy_with_logits(model(x, pool['sig'][i] if use_signals else None), target)
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
        a = auc(predict(model, val, use_signals)[ok_val], y_val[ok_val])
        if a > best[0]:
            best = (a, {k: v.clone() for k, v in model.state_dict().items()}, epoch)
    model.load_state_dict(best[1])
    return model, best[0], best[2]


def train_ood(kind, clean_pictures, seed):
    """an OOD model ('vib' or 'ae'), trained ONLY on the given clean pictures (on the GPU)"""
    torch.manual_seed(seed)
    model = (nets.VIB() if kind == 'vib' else nets.AutoEncoder()).to(DEVICE)
    optimiser = torch.optim.Adam(model.parameters(), lr=1e-3)
    n = len(clean_pictures)
    for _ in range(OOD_EPOCHS):
        model.train()
        order = torch.randperm(n, device=DEVICE)
        for i in range(0, n - BATCH + 1, BATCH):
            x = augment(nets.to_float(clean_pictures[order[i:i + BATCH]]))
            loss = model.loss(x) if kind == 'vib' else F.mse_loss(model(x), x)
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
    return model


# ---------- baselines without training ----------
def blocked_rule_scores(data, idx):
    """the navigator's own wall-ahead signal (smallest value since the last picture): near wall = high score"""
    ahead = data.meta.wall_ahead_min.values[idx]
    return np.clip((0.5 - np.nan_to_num(ahead, nan=0.5)) / 0.5, 0, 1)


def corruption_only_scores(meta, train_idx, part):
    """oracle: every picture gets the share of TRAINING runs with its corruption and severity that collided"""
    runs = meta.iloc[train_idx].groupby('run').agg(c=('t_to_collision', lambda s: bool(np.isfinite(s).any())),
                                                   corruption=('corruption', 'first'), severity=('severity', 'first'))
    rate = runs.groupby(['corruption', 'severity']).c.mean()
    return np.array([rate.get((k, s), 0.0) for k, s in zip(part.corruption.values, part.severity.values)])


def save_scores(path, val, test):
    np.savez_compressed(path, val=val.astype(np.float32), test=test.astype(np.float32))


def save_baselines(data):
    meta = data.meta
    for fold in range(c.FOLDS):
        train_idx, val_idx, test_idx = split_indices(meta, fold)
        for seed in c.SEEDS:
            rng = np.random.default_rng(1000 * seed + fold)
            save_scores(c.score_path('main', 'random', seed, fold), rng.random(len(val_idx)), rng.random(len(test_idx)))
        save_scores(c.score_path('main', 'blocked', 0, fold), blocked_rule_scores(data, val_idx), blocked_rule_scores(data, test_idx))
        save_scores(c.score_path('main', 'corr_only', 0, fold), corruption_only_scores(meta, train_idx, meta.iloc[val_idx]),
                    corruption_only_scores(meta, train_idx, meta.iloc[test_idx]))


# ---------- the two trainings ----------
def train_one(fold_data, clean_train, setting, method, seed, fold, held_out=None):
    path = c.score_path(setting, method, seed, fold)
    if os.path.exists(path):
        return
    start = time.time()
    val, test = fold_data.parts['val'], fold_data.parts['test']
    if method.startswith('ood'):
        model = train_ood(method.split('_')[1], clean_train, seed)
        save_scores(path, score_images(model, val), score_images(model, test))
        note = ''
    else:
        use_signals = method.startswith('sig')
        model, a, epoch = train_predictor(fold_data, use_signals, seed, held_out)
        save_scores(path, predict(model, val, use_signals), predict(model, test, use_signals))
        note = f', val AUC {a:.3f}, epoch {epoch}'
    torch.save(model.state_dict(), os.path.join(c.WEIGHTS, os.path.basename(path)[:-4] + '.pt'))
    print(f'{os.path.basename(path)[:-4]}{note}, {time.time() - start:.0f} s', flush=True)


def main(which):
    if which not in ('main', 'heldout'):
        raise SystemExit(__doc__)
    os.makedirs(c.SCORES, exist_ok=True)
    os.makedirs(c.WEIGHTS, exist_ok=True)
    data = c.Pictures(c.OLD)
    if which == 'main':
        save_baselines(data)
        clean_images, clean_table = data.clean_set()
    for fold in range(c.FOLDS):
        fold_data = FoldData(data, fold)
        if which == 'main':
            rng = np.random.default_rng(fold)
            rows = np.where(~clean_table.fold.isin([fold, (fold + 1) % c.FOLDS]))[0]
            rows = np.sort(rng.choice(rows, size=min(CLEAN_TRAIN_MAX, len(rows)), replace=False))
            clean_train = torch.from_numpy(np.ascontiguousarray(clean_images[rows])).to(DEVICE)
            for seed in c.SEEDS:
                for method in c.TRAINED:
                    train_one(fold_data, clean_train, 'main', method, seed, fold)
            del clean_train
        else:
            for corruption in c.DANGER_CORRUPTIONS:
                for seed in c.SEEDS:
                    for method in c.OURS:
                        train_one(fold_data, None, f'loco_{corruption}', method, seed, fold, held_out=corruption)
        fold_data.free()


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
