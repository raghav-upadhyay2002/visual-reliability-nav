"""Shared helpers for round 3 (re-uses the round-2 data, models and code; nothing outside round3/ is changed)."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROUND2 = os.path.join(os.path.dirname(HERE), 'round2')
sys.path.insert(0, ROUND2)
import r2_common as r2                       # noqa: E402  (also puts the round-1 folder on the path)

pv = r2.pv
CACHE3 = os.path.join(HERE, 'cache')
SCORES3 = os.path.join(CACHE3, 'scores')
SEEDS = r2.SEEDS
MODELS = ['pic', 'sig']                       # picture only, picture + robot signals
KINDS = ['coll', 'cc']                        # label: collision / close call within H seconds
HORIZONS = [1, 2, 3]
ROUND2_CONFIG = {'pic': ('cc', 2), 'sig': ('coll', 2)}      # what round 2 used (chosen in round 1)


def config_names():
    return [f'{m}_{k}_H{h}' for m in MODELS for k in KINDS for h in HORIZONS]


def score_path(name, seed, fold):
    """scores of one predictor configuration; the two round-2 configurations live in the round-2 cache"""
    model, kind, horizon = name.split('_')
    if ROUND2_CONFIG[model] == (kind, int(horizon[1:])):
        return os.path.join(r2.SCORES2, f'main__{model}_s{seed}__fold{fold}.npz')
    return os.path.join(SCORES3, f'main__{name}_s{seed}__fold{fold}.npz')
