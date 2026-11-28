"""Shared helpers for the predictor-vs-OOD comparison (plain Python).

NOTE ON GROUND TRUTH: the simulator truth (true_* columns) is used ONLY to build labels
(time to the next collision / close call) and to evaluate. Every model input is something
the robot has: its (corrupted) camera picture and its own log signals.
"""

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(HERE, 'cache')
sys.path.insert(0, os.path.join(PROJECT, 'eval', 'close_call_analysis'))
import common as cc                                  # noqa: E402  (existing helpers, only imported)

PICTURE_EVERY_S = 0.512      # one picture every 8 control steps of 64 ms
IMG_W, IMG_H = 64, 48        # pictures are stored at this size (the saved ones are 128 x 96)
SIGNAL_STEPS = 8             # robot signals: the last 8 samples, 2 steps apart (= the last 0.9 s)
SIGNAL_STRIDE = 2
DANGER_CORRUPTIONS = ['reduced_fov', 'occlusion', 'motion_blur', 'defocus_blur']


def make_folds():
    """5 maze groups: each has 1 original test maze and 3 train/val mazes.
    The train/val mazes are dealt out so that the groups hold similar numbers of collisions
    (most collisions are in a few mazes). Returns {maze: fold 0..4}."""
    runs = cc.load_runs()
    collisions = runs[runs.outcome == 'collided'].groupby('world').size()
    tests = sorted(w for w in runs.world.unique() if w.startswith('test_'))
    others = sorted((w for w in runs.world.unique() if not w.startswith('test_')),
                    key=lambda w: (-collisions.get(w, 0), w))
    fold_of = {w: i for i, w in enumerate(tests)}
    totals = [collisions.get(w, 0) for w in tests]
    counts = [1] * 5
    for w in others:
        open_folds = [f for f in range(5) if counts[f] < 4]
        f = min(open_folds, key=lambda f: (totals[f], f))
        fold_of[w] = f
        totals[f] += collisions.get(w, 0)
        counts[f] += 1
    return fold_of


class Data:
    """Everything the experiments need, loaded from cache/ (built by build_dataset.py)."""

    def __init__(self):
        self.meta = pd.read_pickle(os.path.join(CACHE, 'meta.pkl'))
        n = len(self.meta)
        self.images = np.memmap(os.path.join(CACHE, 'images.u8'), dtype=np.uint8, mode='r', shape=(n, IMG_H, IMG_W, 3))
        self.signals = np.load(os.path.join(CACHE, 'signals.npy'))            # n x SIGNAL_STEPS x 4
        self.events = pd.read_csv(os.path.join(CACHE, 'events.csv'))
        fold_of = make_folds()
        self.meta['fold'] = self.meta.world.map(fold_of)
        self.events['fold'] = self.events.world.map(fold_of)
