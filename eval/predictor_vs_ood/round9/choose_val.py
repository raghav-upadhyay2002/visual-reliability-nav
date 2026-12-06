"""Round 9, Part A: choose on VALIDATION data only (the train mazes of the validation group of every fold; old recordings,
reduced_fov / occlusion / motion_blur, severity 4-5): (a) the best rule-based method, (b) ours: fixed or relative rule.

  python eval/predictor_vs_ood/round9/choose_val.py   -> val_table.md, choices.json

Criterion (fixed before running): for each method, a threshold per fold gives 0.75, 1.5 and 3 WARNINGS per driving minute on the
validation pictures; the score is the mean over the three rates of the percentage of all events (collisions + close calls, pooled
over the folds) warned >= 1 s early.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_eval as ev                                     # noqa: E402
import r9_methods as mt                                  # noqa: E402

RULE_BASED = ['brightness', 'blur', 'wall_share', 'wall_rise', 'lr']
OURS = ['ours_sig', 'ours_sig_rel']
OTHER = ['ours_pic', 'ours_pic_single', 'ours_sig_old', 'ours_pic_old', 'ood_kl']
KEYS = ['minutes', 'warnings', 'starts', 'false', 'cc', 'cc_early', 'coll', 'coll_early']


def main():
    data = ev.Data()
    feats = mt.features(data)
    params = mt.get_params(data, feats)
    table, score = {}, {}
    lines = ['# Validation table (train mazes of the validation group, old recordings; thresholds chosen on these same pictures)', '',
             '| method | AUROC | AUPRC | rate | warnings / driving min | starts / driving min | events warned >= 1 s early (all) | close calls | collisions | false alarms / driving min |', '|' + '---|' * 10]
    for method in RULE_BASED + OURS + OTHER:
        parts = [data.part('old', 'val', k) for k in range(5)]
        scores = [mt.final_score(data, feats, params, method, 'val', k, parts[k]) for k in range(5)]
        auc = np.mean([ev.auroc_ap(s, p)[0] for s, p in zip(scores, parts)])
        ap = np.mean([ev.auroc_ap(s, p)[1] for s, p in zip(scores, parts)])
        early = []
        for rate in ev.RATES:
            tot = dict.fromkeys(KEYS, 0)
            for s, p in zip(scores, parts):
                st = ev.maze_stats(s, p, ev.pick_threshold(s, p, rate))
                for x in st.values():
                    for key in KEYS:
                        tot[key] += x[key]
            n, e = tot['cc'] + tot['coll'], tot['cc_early'] + tot['coll_early']
            early.append(100 * e / n)
            lines.append(f'| {method} | {auc:.3f} | {ap:.4f} | {rate} | {tot["warnings"] / tot["minutes"]:.2f} | {tot["starts"] / tot["minutes"]:.2f} | {early[-1]:.0f}% ({e}/{n}) | '
                         f'{100 * tot["cc_early"] / max(tot["cc"], 1):.0f}% ({tot["cc_early"]}/{tot["cc"]}) | {100 * tot["coll_early"] / max(tot["coll"], 1):.0f}% ({tot["coll_early"]}/{tot["coll"]}) | {tot["false"] / tot["minutes"]:.2f} |')
        score[method] = float(np.mean(early))
    best_rule = max(RULE_BASED, key=score.get)
    best_ours = max(OURS, key=score.get)
    lines += ['', 'Criterion (mean over 0.75 / 1.5 / 3 warnings per driving minute of the % of all events warned >= 1 s early):', '']
    lines += [f'- {m}: {score[m]:.1f}' for m in RULE_BASED + OURS + OTHER]
    lines += ['', f'**Chosen: rule-based = {best_rule}; ours = {best_ours}.**']
    open(os.path.join(ev.r9.HERE, 'val_table.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    json.dump(dict(rule=best_rule, ours=best_ours, criterion=score), open(os.path.join(ev.r9.HERE, 'choices.json'), 'w'), indent=1)
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
