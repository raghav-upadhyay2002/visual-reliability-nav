"""Round 9: is the navigator DRIVING (explore / to ball) at each cached picture? From the step logs of the old sweeps and the top-up
sweep (read only, main folder). Cached in cache/states.pkl: {cache name: bool array per picture row (False where not read)}."""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_common as r9                                   # noqa: E402
import r9_data as rd                                     # noqa: E402

RESULTS = os.path.join(os.path.dirname(r9.r8.PROJECT), 'visual-reliability-nav', 'eval', 'results')
OLD = {False: os.path.join(RESULTS, 'nav_corruption_sweep_frozen_2026-10-29_1114', 'steps'),
       True: os.path.join(RESULTS, 'nav_reduced_fov_crop_2026-11-01_1258', 'steps')}      # key: reduced_fov?
TOPUP = os.path.join(RESULTS, 'nav_topup_2026-11-29', 'steps')
FILE = os.path.join(r9.HERE, 'cache', 'states.pkl')


def driving_of(name):
    cache = rd.Cache(name, fix_labels=False)
    m = cache.meta
    out = np.zeros(len(m), bool)
    rows = np.where(m.corruption.isin(rd.DANGER).values)[0]
    for run, x in m.iloc[rows].groupby('run', sort=False):
        folder = (OLD[x.corruption.iloc[0] == 'reduced_fov'] if name == 'old' else TOPUP)
        state = pd.read_csv(os.path.join(folder, run, 'steps.csv.gz'), usecols=['state']).state.values
        out[x.index.values] = np.isin(state[x.step.values], r9.r8.DRIVING)
    return out


def get():
    if os.path.exists(FILE):
        return pd.read_pickle(FILE)
    states = {name: driving_of(name) for name in ('old', 'fresh')}
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    pd.to_pickle(states, FILE)
    return states


if __name__ == '__main__':
    s = get()
    print({k: (len(v), int(v.sum())) for k, v in s.items()})
