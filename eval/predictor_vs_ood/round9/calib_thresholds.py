"""Round 9: closed-loop thresholds of the CHOSEN methods (choices.json) at 0.75 / 1.5 / 3 warnings per driving minute, from the 225
train/val corner-start runs without warnings (r9_calib.py): one threshold per model (fold), from the 3 train/val mazes of its group.
  python eval/predictor_vs_ood/round9/calib_thresholds.py -> thresholds_closed_loop.json, calibration_closed_loop.md
"""

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_eval as ev                                     # noqa: E402
import r9_calib as rc                                    # noqa: E402

r9, r8 = ev.r9, ev.r9.r8
AS_SCORE = {'ours_sig': 'ours_sig', 'ours_sig_rel': 'ours_sig'}      # the raw column a method is computed from


def part_of(runs):
    """the calibration runs of some mazes as one 'part' for r9_eval"""
    p = pd.concat([x['p'].assign(run=i, world=x['world'], corruption=x['corruption']) for i, x in enumerate(runs)], ignore_index=True)
    return dict(run_id=p.run.values, run=p.run.values.astype(str), time_s=p.time_s.values, world=p.world.values,
                driving=np.isin(p.state.values, r8.DRIVING), t_collision=p.t_collision.values, row=p.groupby('run').cumcount().values,
                clearance=p.clearance.values), p


def score_of(method, part, p):
    s = ev.smooth(p[AS_SCORE.get(method, method)].values, part)
    return ev.relative_score(s, part) if method.endswith('_rel') else s


def main():
    choices = json.load(open(os.path.join(r9.HERE, 'choices.json')))
    methods = {'ours': choices['ours'], 'rule': choices['rule']}
    runs = pd.read_pickle(rc.FILE)
    out, lines = {}, ['| method | rate (warnings per driving min) | fold | threshold | warnings / driving min | starts / driving min | alarm on |', '|' + '---|' * 7]
    for label, method in methods.items():
        out[label] = {'method': method}
        for rate in ev.RATES:
            out[label][str(rate)] = {}
            for fold in range(5):
                part, p = part_of([x for x in runs if r8.FOLD_OF[x['world']] == fold])
                score = score_of(method, part, p)
                thr = ev.pick_threshold(score, part, rate)
                out[label][str(rate)][str(fold)] = thr
                n, s, minutes = ev.rates(score, part, thr)
                on = ev.al.alarm_state(score, part['run_id'], thr).mean()
                lines.append(f'| {label} ({method}) | {rate} | {fold} | {thr:.4f} | {n / minutes:.2f} | {s / minutes:.2f} | {100 * on:.0f}% |')
    json.dump(out, open(os.path.join(r9.HERE, 'thresholds_closed_loop.json'), 'w'), indent=1)
    open(os.path.join(r9.HERE, 'calibration_closed_loop.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
