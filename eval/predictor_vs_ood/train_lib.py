"""Training and scoring helpers (plain PyTorch). Inputs of every model: the robot's picture and (for one
model) the robot's own log signals. Labels come from the simulator truth and are used ONLY as training targets."""

import numpy as np
import torch
import torch.nn.functional as F
from scipy.stats import rankdata

import models as nets

DEVICE = 'cuda'
POOL_FRACTION = 0.15          # share of ordinary (mostly safe) training pictures kept in the pool; all dangerous ones are kept
BATCH = 128
EPOCHS = 12
STEPS_PER_EPOCH = 120


def labels(t_coll, t_cc, in_cc, kind, horizon):
    """y = 1 if a collision (kind 'collision') or a collision / close call (kind 'close_call') comes within `horizon` s.
    usable = False for pictures that are already inside a close call and not positive (their label is unclear)."""
    pos_coll = t_coll <= horizon
    if kind == 'collision':
        return pos_coll, np.ones(len(t_coll), bool)
    pos = pos_coll | (t_cc <= horizon)
    return pos, pos | ~in_cc


def auc(score, y):
    n_pos, n_neg = int(y.sum()), int((~y).sum())
    if n_pos == 0 or n_neg == 0:
        return float('nan')
    ranks = rankdata(score)
    return float((ranks[y].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


class FoldCache:
    """GPU copies of the pictures needed for one test fold: a training pool, the validation fold, the test fold."""

    def __init__(self, data, test_fold, seed=0):
        meta = data.meta
        self.data, self.test_fold, self.val_fold = data, test_fold, (test_fold + 1) % 5
        fold = meta.fold.values
        rng = np.random.default_rng(seed + test_fold)
        train_all = np.where((fold != test_fold) & (fold != self.val_fold))[0]
        danger = (meta.t_to_collision.values[train_all] <= 3.0) | (meta.t_to_close_call.values[train_all] <= 3.0)
        keep = danger | (rng.random(len(train_all)) < POOL_FRACTION)
        self.pool_idx = train_all[keep]
        self.train_all_idx = train_all
        self.val_idx = np.where(fold == self.val_fold)[0]
        self.test_idx = np.where(fold == test_fold)[0]
        self.parts = {}
        for name, idx in [('pool', self.pool_idx), ('val', self.val_idx), ('test', self.test_idx)]:
            self.parts[name] = dict(
                idx=idx,
                img=torch.from_numpy(np.ascontiguousarray(data.images[idx])).to(DEVICE),
                sig=nets.prepare_signals(torch.from_numpy(data.signals[idx]).to(DEVICE)),
                t_coll=meta.t_to_collision.values[idx], t_cc=meta.t_to_close_call.values[idx],
                in_cc=meta.in_close_call.values[idx], corruption=meta.corruption.values[idx])

    def free(self):
        self.parts = {}
        torch.cuda.empty_cache()


def augment(x):
    """x: N x 3 x 48 x 64 in 0..1. brightness / contrast jitter per picture and a small shift of the whole batch"""
    n = len(x)
    gain = 0.8 + 0.4 * torch.rand(n, 1, 1, 1, device=x.device)
    x = (x * gain).clamp(0, 1)
    dx, dy = np.random.randint(-3, 4), np.random.randint(-3, 4)
    return torch.roll(x, shifts=(dy, dx), dims=(2, 3))


@torch.no_grad()
def predict(model, part, use_signals):
    model.eval()
    out = []
    for i in range(0, len(part['idx']), 8192):
        x = nets.to_float(part['img'][i:i + 8192])
        s = part['sig'][i:i + 8192] if use_signals else None
        out.append(torch.sigmoid(model(x, s)).cpu())
    return torch.cat(out).numpy()


def train_predictor(fc, kind, horizon, use_signals, exclude_corruption=None, seed=0, verbose=False):
    """Train 'ours'. Returns (val scores, test scores, best validation AUC of its own label, best epoch).
    exclude_corruption: this corruption is removed from training AND validation (unseen-corruption experiment)."""
    torch.manual_seed(seed)
    np.random.seed(seed)
    pool, val = fc.parts['pool'], fc.parts['val']
    y_pool, ok_pool = labels(pool['t_coll'], pool['t_cc'], pool['in_cc'], kind, horizon)
    y_val, ok_val = labels(val['t_coll'], val['t_cc'], val['in_cc'], kind, horizon)
    if exclude_corruption:
        ok_pool = ok_pool & (pool['corruption'] != exclude_corruption)
        ok_val = ok_val & (val['corruption'] != exclude_corruption)
    pos = torch.from_numpy(np.where(y_pool & ok_pool)[0]).to(DEVICE)
    neg = torch.from_numpy(np.where(~y_pool & ok_pool)[0]).to(DEVICE)

    model = nets.PictureNet(use_signals).to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-3)
    best = (-1.0, None, 0)
    for epoch in range(EPOCHS):
        model.train()
        for _ in range(STEPS_PER_EPOCH):
            ip = pos[torch.randint(len(pos), (BATCH // 2,), device=DEVICE)]
            ineg = neg[torch.randint(len(neg), (BATCH // 2,), device=DEVICE)]
            i = torch.cat([ip, ineg])
            target = torch.cat([torch.ones(BATCH // 2), torch.zeros(BATCH // 2)]).to(DEVICE)
            x = augment(nets.to_float(pool['img'][i]))
            logit = model(x, pool['sig'][i] if use_signals else None)
            loss = F.binary_cross_entropy_with_logits(logit, target)
            opt.zero_grad()
            loss.backward()
            opt.step()
        val_score = predict(model, val, use_signals)
        a = auc(val_score[ok_val], y_val[ok_val])
        if verbose:
            print(f'    epoch {epoch} loss {loss.item():.3f} val auc {a:.3f}')
        if a > best[0]:
            best = (a, {k: v.clone() for k, v in model.state_dict().items()}, epoch)
    model.load_state_dict(best[1])
    return predict(model, val, use_signals), predict(model, fc.parts['test'], use_signals), best[0], best[2]


@torch.no_grad()
def score_images(model, part):
    model.eval()
    return torch.cat([model.score(nets.to_float(part['img'][i:i + 8192])).cpu() for i in range(0, len(part['idx']), 8192)]).numpy()


def train_ood(kind, clean_images_u8, epochs, seed=0):
    """Train the OOD model ('vib' or 'ae') ONLY on the given clean pictures (N x 48 x 64 x 3 uint8, on the GPU)."""
    torch.manual_seed(seed)
    model = (nets.VIB() if kind == 'vib' else nets.AutoEncoder()).to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    n = len(clean_images_u8)
    for epoch in range(epochs):
        model.train()
        order = torch.randperm(n, device=DEVICE)
        for i in range(0, n - BATCH + 1, BATCH):
            x = augment(nets.to_float(clean_images_u8[order[i:i + BATCH]]))
            loss = model.loss(x) if kind == 'vib' else F.mse_loss(model(x), x)
            opt.zero_grad()
            loss.backward()
            opt.step()
    return model
