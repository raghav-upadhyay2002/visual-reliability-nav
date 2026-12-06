"""Round 8, step 1: choose ours' closed-loop threshold on the no-warning corner-start runs of the TRAIN/VAL mazes (calib_run.py).

  python eval/predictor_vs_ood/round8/calib_threshold.py   -> thresholds_closed_loop.json, calibration.md

Rule (chosen before any round-8 test run): one threshold per model (fold k), from the runs on the 3 train/val mazes of maze group
k, which that model never trained or validated on (as in the fresh test). The score is computed as the monitor computes it
(every 0.512 s, 4-picture average, the monitor's alarm rule). Target: 1.5 warnings STARTED per minute of DRIVING (a start = the
alarm switching on at a picture where the navigator is driving; driving = explore or to ball). The rate falls to zero at very
high thresholds and falls again at very low ones (alarm stuck on), so: come down from the top and take the first threshold at
which the rate reaches 1.5, or the one just above it if that is closer to 1.5.
"""

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r8_common as r8                                   # noqa: E402
import calib_run as cr                                   # noqa: E402

TARGET = 1.5
CACHE = os.path.join(r8.PROJECT, 'eval', 'results', 'r8_calib_scores.pkl')


def read_runs():
    if os.path.exists(CACHE):
        return pd.read_pickle(CACHE)
    out = []
    for corruption in r8.cl.DANGER:
        runs = pd.read_csv(os.path.join(cr.folder_of(corruption), 'runs_scored.csv'))
        print(corruption, len(runs), 'runs', flush=True)
        assert len(runs) == len(cr.MAZES) * r8.cl.CORNER_COUNT and (runs.outcome != 'crashed').all()
        for r in runs.itertuples():
            out.append(dict(corruption=corruption, world=r.world, start=r.start,
                            pictures=r8.score_run(cr.run_folder(corruption, r.world, r.start), corruption, r.world)))
    pd.to_pickle(out, CACHE)
    return out


def rates_at(runs, threshold):
    return r8.rates([r8.counts(x['pictures'], r8.alarm_of(x['pictures'], threshold)) for x in runs])


def choose(runs):
    scores = np.concatenate([x['pictures'].smoothed.values for x in runs])
    candidates = np.unique(np.quantile(scores, 1 - np.geomspace(1e-4, 0.9, 300)))[::-1]     # from the top down
    above = None
    for threshold in candidates:
        rate = rates_at(runs, threshold)['starts_driving']
        if rate >= TARGET:
            if above is not None and TARGET - above[1] < rate - TARGET:
                return above
            return float(threshold), rate
        above = (float(threshold), rate)
    raise SystemExit(f'the rate never reaches {TARGET} per driving minute (highest seen at the lowest threshold: {above})')


def main():
    runs = read_runs()
    frozen = json.load(open(os.path.join(r8.dg.PVO, 'round5', 'thresholds.json')))['sig_cc_H3']['0']
    chosen = {}
    lines = ['| model (fold) | mazes | runs | run min | driving min | threshold | starts per driving min | starts per run min | false warnings per run min | alarm on |',
             '|' + '---|' * 10]
    total = {'frozen': [], 'new': []}
    for k in range(5):
        mine = [x for x in runs if r8.FOLD_OF[x['world']] == k]
        chosen[str(k)] = choose(mine)[0]
        for name, threshold in (('frozen', frozen[str(k)]), ('new', chosen[str(k)])):
            rows = [r8.counts(x['pictures'], r8.alarm_of(x['pictures'], threshold)) for x in mine]
            total[name] += rows
            v = r8.rates(rows)
            lines.append(f'| {k} {name} | {", ".join(w[-2:] for w in r8.GROUPS[k][1:])} | {v["runs"]} | {v["minutes"]:.0f} | {v["minutes"] * v["driving_share"]:.0f} | '
                         f'{threshold:.4f} | {v["starts_driving"]:.2f} | {v["starts_run"]:.2f} | {v["false"]:.2f} | {100 * v["on_share"]:.0f}% |')
    for name in ('frozen', 'new'):
        v = r8.rates(total[name])
        lines.append(f'| all, {name} | 15 mazes | {v["runs"]} | {v["minutes"]:.0f} | {v["minutes"] * v["driving_share"]:.0f} | - | {v["starts_driving"]:.2f} | '
                     f'{v["starts_run"]:.2f} | {v["false"]:.2f} | {100 * v["on_share"]:.0f}% |')
    # not used, for the record: ONE threshold for all five models gives very unequal rates, because their scores differ in scale
    one = choose(runs)[0]
    each = [rates_at([x for x in runs if r8.FOLD_OF[x['world']] == k], one)['starts_driving'] for k in range(5)]
    lines += ['', f'Not used: one threshold for all models ({one:.4f}) would give, model 0 to 4, ' + ', '.join(f'{v:.2f}' for v in each) + ' starts per driving min.']
    json.dump({'sig_cc_H3': {'0': chosen}}, open(os.path.join(r8.HERE, 'thresholds_closed_loop.json'), 'w'), indent=1)
    text = '\n'.join(lines)
    open(os.path.join(r8.HERE, 'calibration.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
