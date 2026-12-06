"""Round 9: per-picture inputs of every warning method, computed from the cached pictures / signals (offline) - the SAME formulas
are used by the monitor online (controllers/new_main/monitor.py), which computes them from the robot's own picture and signals.

  brightness   mean of the 64 x 48 picture (0..255)
  blur         sharpness = variance of the Laplacian of the grey 64 x 48 picture (a blurred picture has a LOW value)
  wall_share   share of the picture the navigator's wall detector marks as wall (signal 3, latest sample)
  wall_rise    wall_share now minus wall_share 4 pictures (2.05 s) ago (0 at the start of a run)
  lr           logistic regression on the 32 robot signals (8 samples: left command, right command, wall ahead, wall share)
All scores are oriented so that a HIGHER score means more danger (the sign of each simple rule is chosen on training pictures).
"""

import os
import sys

import cv2
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_common as r9                                   # noqa: E402
import r9_data as rd                                     # noqa: E402

RISE_PICTURES = 4


def brightness_of(pictures):
    return pictures.reshape(len(pictures), -1).mean(axis=1).astype(np.float64)


def blur_of(pictures):
    """variance of the Laplacian of the grey picture (the same call online)"""
    return np.array([cv2.Laplacian(cv2.cvtColor(np.ascontiguousarray(p), cv2.COLOR_RGB2GRAY), cv2.CV_64F).var() for p in pictures])


def rise_of(share, row_in_run):
    """wall share now minus the wall share RISE_PICTURES pictures earlier of the same run (rows of a run are consecutive)"""
    before = np.concatenate([np.zeros(RISE_PICTURES), share[:-RISE_PICTURES]]) if len(share) > RISE_PICTURES else np.zeros(len(share))
    return np.where(row_in_run >= RISE_PICTURES, share - before, 0.0)


def raw_features(cache, idx):
    """dict name -> value per picture of rows idx (sorted, runs contiguous) of a cache"""
    m = cache.meta.iloc[idx]
    sig = cache.signals[idx]
    share = sig[:, 0, 3].astype(np.float64)
    return dict(brightness=brightness_of(cache.images[idx]), blur=blur_of(cache.images[idx]), wall_share=share,
                wall_rise=rise_of(share, m.row_in_run.values), signals=sig.reshape(len(idx), -1).astype(np.float64))
