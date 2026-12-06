"""Round 9: the cached pictures of the old sweeps and of the fresh (top-up) runs, read from the main folder (only read).

Each cache has meta (one row per picture, every 0.512 s), images (64 x 48 x 3 uint8), signals (8 samples x 4: left command,
right command, wall straight ahead, wall share of the picture, over the last 0.9 s) and events (close-call episodes).
Simulator truth (t_to_collision, t_to_close_call, clearance_m) is used for labels and evaluation only.

LABEL FIX (round 9, A1): a picture in the last H seconds of a run that ENDED BY THE TIME LIMIT (timeout) and has no collision or
close call within H seconds is not a "no event" picture: the run was cut off, the future was not seen. Such pictures are marked
`unobserved`; the training / evaluation code treats them like pictures inside a close call (not usable as negatives).
"""

import os

import numpy as np
import pandas as pd

import r9_common as r9

r8 = r9.r8
MAIN_CACHE = os.path.join(os.path.dirname(r8.PROJECT), 'visual-reliability-nav', 'eval', 'predictor', 'cache')
H = 3.0
IMG_H, IMG_W = 48, 64
DANGER = ['reduced_fov', 'occlusion', 'motion_blur']


class Cache:
    def __init__(self, name, fix_labels=True):
        d = os.path.join(MAIN_CACHE, name)
        self.name = name
        self.meta = pd.read_pickle(os.path.join(d, 'meta.pkl'))
        self.meta['fold'] = self.meta.world.map(r8.FOLD_OF)
        n = len(self.meta)
        self.images = np.memmap(os.path.join(d, 'images.u8'), dtype=np.uint8, mode='r', shape=(n, IMG_H, IMG_W, 3))
        self.signals = np.load(os.path.join(d, 'signals.npy'))
        self.events = pd.read_csv(os.path.join(d, 'events.csv'))
        self.events['fold'] = self.events.world.map(r8.FOLD_OF)
        m = self.meta
        last = m.groupby('run').time_s.transform('max')
        m['unobserved'] = (m.outcome == 'timeout') & (m.time_s > last - H) & ~np.isfinite(m.t_to_collision) & ~np.isfinite(m.t_to_close_call)
        self.original_in_close_call = m.in_close_call.values.copy()
        if fix_labels:
            m['in_close_call'] = m.in_close_call.values | m.unobserved.values

    def danger(self, severities=(4, 5)):
        return np.where(self.meta.corruption.isin(DANGER).values & self.meta.severity.isin(severities).values)[0]
