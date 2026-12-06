"""Round 9, A1: the label check and its effect.  python eval/predictor_vs_ood/round9/a1_label_effect.py -> a1_label_effect.md

Question: does a picture in the last 3 s of a run that ended by the TIME LIMIT get the label "no close call within 3 s" although the
run was cut off (the future was not observed)?  Answer from the cached labels: yes (r9_data.Cache marks those pictures `unobserved`).
Fix: they are neither training negatives nor evaluation negatives (usable = False, as pictures inside a close call).
Effect, measured on the old recordings (test folds, models never saw the maze): AUROC of the frozen round-5 models (old labels)
and of the models re-trained with the fix (seeds 0-4), each scored with the old and with the fixed evaluation mask.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_eval as ev                                     # noqa: E402
import r9_data as rd                                     # noqa: E402

tl = ev.tl


def main():
    cache = rd.Cache('old')
    m = cache.meta
    pos = (m.t_to_collision.values <= rd.H) | (m.t_to_close_call.values <= rd.H)
    ok_old = pos | ~cache.original_in_close_call
    ok_new = pos | ~m.in_close_call.values
    danger = np.zeros(len(m), bool)
    danger[cache.danger()] = True
    lines = ['# A1: labels at the end of runs that hit the time limit', '',
             f'- Old recordings: {len(m)} pictures, {int((m.outcome == "timeout").sum())} of them in {m[m.outcome == "timeout"].run.nunique()} runs that ended by the time limit (all {m[m.outcome == "timeout"].time_s.max():.0f} s).',
             f'- Pictures in the last 3 s of those runs with no event seen: **{int(m.unobserved.sum())}** ({100 * m.unobserved.mean():.2f}% of all pictures; {int((m.unobserved & danger).sum())} in the three danger corruptions at severity 4-5, {100 * (m.unobserved & danger).sum() / danger.sum():.2f}% of them). '
             f'They were labelled "no close call", and {int((m.unobserved & ~cache.original_in_close_call).sum())} of them were used as negatives. Fixed: they are now unusable (like pictures inside a close call).',
             f'- Events with a collision / close call in those last 3 s were seen, so their positive labels stay.', '',
             '| models | evaluation | pictures | AUROC old mask | AUROC fixed mask | AUPRC old mask | AUPRC fixed mask |', '|' + '---|' * 7]
    for tag, label in (('main__sig_cc_H3', 'picture + signals, frozen (old labels)'), ('fixed__sig_cc_H3', 'picture + signals, re-trained (fixed labels)'),
                       ('main__pic_cc_H3', 'picture only, frozen (old labels)'), ('fixed__pic_cc_H3', 'picture only, re-trained (fixed labels)')):
        for scope, scope_mask in (('all corruptions', np.ones(len(m), bool)), ('3 danger corruptions, severity 4-5', danger)):
            res = []
            for seed in range(5):
                row = []
                for ok in (ok_old, ok_new):
                    a, p, n = [], [], 0
                    for fold in range(5):
                        rows = np.where(m.fold.values == fold)[0]
                        z = ev.model_raw(None, 'test', fold, tag, seed)
                        keep = (scope_mask & ok)[rows]
                        s = z[keep]
                        # smoothed as in the frozen setup (4-picture moving average)
                        sm = ev.al.smooth(z, m.row_in_run.values[rows])[keep]
                        y = pos[rows][keep]
                        a.append(tl.auc(sm, y))
                        p.append(ev.average_precision(sm, y))
                        n += keep.sum()
                    row += [float(np.mean(a)), float(np.mean(p)), n]
                res.append(row)
            r = np.array(res)
            fmt = lambda col: f'{r[:, col].mean():.3f} ({r[:, col].min():.3f}-{r[:, col].max():.3f})'
            fmt4 = lambda col: f'{r[:, col].mean():.4f} ({r[:, col].min():.4f}-{r[:, col].max():.4f})'
            lines.append(f'| {label} | {scope} | {int(r[0, 2])} / {int(r[0, 5])} | {fmt(0)} | {fmt(3)} | {fmt4(1)} | {fmt4(4)} |')
    lines += ['', 'AUROC / AUPRC: mean over the 5 test folds, then mean (min-max) over 5 seeds; picture score = 4-picture moving average, label = close call or collision within 3 s.']
    open(os.path.join(ev.r9.HERE, 'a1_label_effect.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
