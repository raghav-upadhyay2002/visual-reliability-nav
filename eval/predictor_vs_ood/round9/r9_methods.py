"""Round 9, Part A: the warning methods. Each gives a raw score per picture (HIGHER = more danger); r9_eval smooths it (4-picture
moving average) and applies the same alarm / warning rules to all.

  ours_sig / ours_pic   picture + robot signals / picture only, re-trained with the label fix (round 9, seed 0)
  ours_sig_old / _pic_old  the frozen round-5 models (old labels), for the effect of the label fix
  ours_pic_single       picture only, NO moving average (a single picture: no temporal information, no command history)
  ours_sig_rel          ours_sig with the relative rule: smoothed score minus the median of the run's own smoothed scores over
                        the previous 20 s
  ood_kl                OOD-KL (VIB trained on clean pictures), frozen
  brightness, blur, wall_share, wall_rise, lr   simple rules / logistic regression (r9_features.py); the sign of each simple
                        rule is chosen on the training pictures of the fold
"""

import json
import os

import numpy as np
import torch

import r9_eval as ev
import r9_features as rf

tl = ev.tl
FILE = os.path.join(ev.CACHE, 'simple_params.json')

MODEL = {'ours_sig': 'fixed__sig_cc_H3', 'ours_pic': 'fixed__pic_cc_H3', 'ours_sig_old': 'main__sig_cc_H3', 'ours_pic_old': 'main__pic_cc_H3',
         'ours_pic_single': 'fixed__pic_cc_H3', 'ours_sig_rel': 'fixed__sig_cc_H3', 'ood_kl': 'main__ood_vib'}
SIMPLE = ['brightness', 'blur', 'wall_share', 'wall_rise', 'lr']
NAMES = list(MODEL) + SIMPLE


def features(data):
    """simple-rule inputs for the danger rows of both caches (and the signals of ALL old rows, for the logistic regression)"""
    out = {}
    for name in ('old', 'fresh'):
        f = rf.raw_features(data.caches[name], data.rows[name])
        out[name] = f
    return out


def fit_logistic(x, y, l2=1e-3):
    """logistic regression (class-balanced, small L2) on standardized inputs, by L-BFGS; returns (coefficients, intercept)"""
    x, y = torch.tensor(x, dtype=torch.float64), torch.tensor(y, dtype=torch.float64)
    weight = torch.where(y > 0, 0.5 / y.mean(), 0.5 / (1 - y.mean()))
    w, b = torch.zeros(x.shape[1], dtype=torch.float64, requires_grad=True), torch.zeros(1, dtype=torch.float64, requires_grad=True)
    opt = torch.optim.LBFGS([w, b], max_iter=200, line_search_fn='strong_wolfe')

    def closure():
        opt.zero_grad()
        loss = (weight * torch.nn.functional.binary_cross_entropy_with_logits(x @ w + b, y, reduction='none')).mean() + l2 * (w ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    return w.detach().numpy(), b.item()


def fit_simple(data, feats):
    """per fold: orientation of each simple rule and the logistic regression, from the TRAINING pictures of the fold"""
    old = data.caches['old']
    meta = old.meta
    params = {}
    for fold in range(5):
        a = data.arr['old']
        train = ~np.isin(a['fold'], [fold, (fold + 1) % 5]) & a['ok']
        p = {}
        for name in ('brightness', 'blur', 'wall_share', 'wall_rise'):
            auc = tl.auc(feats['old'][name][train], a['y'][train])
            p[name] = 1.0 if auc >= 0.5 else -1.0
        # logistic regression: the pool of the frozen setup (all dangerous pictures + 15% of the others, all corruptions), signals only
        fold_of = meta.fold.values
        train_all = np.where(~np.isin(fold_of, [fold, (fold + 1) % 5]))[0]
        rng = np.random.default_rng(fold)
        danger = (meta.t_to_collision.values[train_all] <= 3.0) | (meta.t_to_close_call.values[train_all] <= 3.0)
        pool = train_all[danger | (rng.random(len(train_all)) < tl.POOL_FRACTION)]
        pos = (meta.t_to_collision.values[pool] <= 3.0) | (meta.t_to_close_call.values[pool] <= 3.0)
        ok = pos | ~meta.in_close_call.values[pool]
        x = old.signals[pool][ok].reshape(ok.sum(), -1).astype(np.float64)
        mean, std = x.mean(axis=0), x.std(axis=0) + 1e-6
        coef, intercept = fit_logistic((x - mean) / std, pos[ok])
        p['lr'] = dict(mean=mean.tolist(), std=std.tolist(), coef=coef.tolist(), intercept=float(intercept))
        params[str(fold)] = p
    json.dump(params, open(FILE, 'w'))
    return params


def get_params(data, feats):
    return json.load(open(FILE)) if os.path.exists(FILE) else fit_simple(data, feats)


def final_score(data, feats, params, method, which, fold, part):
    """the score the alarm sees (smoothed, or relative) for a method on a part; part from Data.part"""
    name = part['name']
    if method in MODEL:
        raw = ev.part_scores(data, part, which, fold, ev.model_raw(data, which, fold, MODEL[method]))
    elif method == 'lr':
        p = params[str(fold)]['lr']
        x = feats[name]['signals'][part['mask']]
        raw = ((x - np.array(p['mean'])) / np.array(p['std'])) @ np.array(p['coef']) + p['intercept']
    else:
        raw = params[str(fold)][method] * feats[name][method][part['mask']]
    score = ev.smooth(raw, part, 1 if method == 'ours_pic_single' else 4)
    return ev.relative_score(score, part) if method == 'ours_sig_rel' else score
