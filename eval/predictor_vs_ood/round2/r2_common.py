"""Shared helpers for round 2. Round 2 reuses the round-1 code (one folder up) and changes three things:
  1. reduced_fov pictures are STRETCHED to 64 x 48 (no black borders)
  2. OOD models train on ~50,000 clean pictures (the _clean.jpg frames of all runs of the training mazes + the clean runs)
  3. new baseline 'corruption-only', within-run timing check, 5 seeds, false alarms per corruption
Simulator truth is used only for labels and evaluation, as in round 1.
"""

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, PARENT)
import pvo_common as pv                      # noqa: E402  (round 1)

CACHE2 = os.path.join(HERE, 'cache')
SCORES2 = os.path.join(CACHE2, 'scores')
LOG2 = os.path.join(CACHE2, 'training_log.csv')
SEEDS = [0, 1, 2, 3, 4]
HORIZON = 2
CLEAN_STRIDE = 6             # every 6th picture of every run -> about 117,000 clean pictures; ~50,000 are used per fold
CLEAN_TRAIN_MAX = 50000


class Data2(pv.Data):
    """Round-1 table / signals / events, but with the round-2 pictures (reduced_fov stretched) and the clean-picture set."""

    def __init__(self):
        super().__init__()
        n = len(self.meta)
        self.images = np.memmap(os.path.join(CACHE2, 'images.u8'), dtype=np.uint8, mode='r', shape=(n, pv.IMG_H, pv.IMG_W, 3))

    def clean_set(self):
        """clean pictures (N x 48 x 64 x 3 uint8) and a table with their maze and fold"""
        table = pd.read_pickle(os.path.join(CACHE2, 'clean_meta.pkl'))
        table['fold'] = table.world.map(pv.make_folds())
        images = np.memmap(os.path.join(CACHE2, 'clean.u8'), dtype=np.uint8, mode='r', shape=(len(table), pv.IMG_H, pv.IMG_W, 3))
        return images, table
