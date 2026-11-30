"""Round 5 check of the fresh test, written separately from fresh_test.py: single seed (0), threshold of the 1 false-alarm/min
rule (thresholds.json), plain loops. Prints per corruption: warnings, false alarms per minute, collisions / close calls warned >= 1 s
early. These single-seed numbers should lie near the seed means of the table (tables_fresh.md, raw thresholds, not interpolated)."""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import alarms as al
meta = pd.read_pickle(os.path.join(HERE, 'cache', 'fresh', 'meta.pkl')); ev = pd.read_csv(os.path.join(HERE, 'cache', 'fresh', 'events.csv'))
thr = json.load(open(os.path.join(HERE, 'thresholds.json')))
print(ev.columns.tolist())
for name in ['sig_cc_H3', 'pic_cc_H3', 'ood_vib']:
    smoothed = np.zeros(len(meta)); filled = np.zeros(len(meta), bool)
    for k in range(5):
        idx = np.where(meta.fold.values == k)[0]
        s = np.load(os.path.join(HERE, 'cache', 'scores', f'fresh__{name}_s0__fold{k}.npz'))['test']
        assert len(s) == len(idx), (len(s), len(idx))
        sm = al.smooth(s, meta.row_in_run.values[idx])
        smoothed[idx] = sm
        filled[idx] = al.alarm_state(sm, meta.run.values[idx], thr[name]['0'][str(k)])
    t = meta.time_s.values; run = meta.run.values
    mins = al.minutes(len(meta))
    print(name, 'alarm ON share of pictures %.3f' % filled.mean())
    for kind, col in [('collision', 'collided'), ('close_call', None)]:
        pass
    for c in ['all', 'reduced_fov', 'occlusion', 'motion_blur']:
        sub = ev if c == 'all' else ev[ev.corruption == c]
        for label, e in [('collisions', sub[sub.collision == 1]), ('close calls', sub)]:
            hit = 0
            for r in e.itertuples():
                m = (run == r.run) & (t >= r.start_s - 2.0 - 1e-9) & (t < r.start_s - 1e-9) & filled
                if m.any():
                    i = np.where(m)[0][0]
                    on = i
                    while on > 0 and filled[on - 1] and run[on - 1] == run[i]:
                        on -= 1
                    hit += (r.start_s - t[on]) >= 1.0
            print(f'  {c:12s} {label:12s} warned >= 1 s early: {hit}/{len(e)}')
