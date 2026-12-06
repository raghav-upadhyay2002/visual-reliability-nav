"""Round 9, step A1: threshold of the RELATIVE rule, from the train/val corner-start runs without warnings of round 8 only
(calib_run.py; no test maze is read).  python eval/predictor_vs_ood/round9/relative_threshold.py -> thresholds_relative.json,
calibration.md.   Same procedure as round 8: one threshold per model (fold) from the 3 train/val mazes of its group, the first
threshold from the top that reaches 1.5 warnings started per driving minute (or the one above it if closer)."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_common as r9                                   # noqa: E402

r8, ct = r9.r8, r9.ct


def rate_of(runs, rule, threshold):
    return r8.rates([r8.counts(x['p'], r8.alarm_of(r9.as_score(x['p'], rule), threshold)) for x in runs])


def main():
    runs = ct.read_runs()                                # the 225 train/val runs (pictures: smoothed score, state, ...)
    assert all(x['world'].startswith('train_') for x in runs) and len(runs) == 225
    for x in runs:
        x['p'] = r9.with_relative(x['pictures'])
    fixed = json.load(open(os.path.join(r8.HERE, 'thresholds_closed_loop.json')))['sig_cc_H3']['0']
    chosen = {}
    for k in range(5):
        mine = [dict(x, pictures=r9.as_score(x['p'], 'relative')) for x in runs if r8.FOLD_OF[x['world']] == k]
        chosen[str(k)] = ct.choose(mine)[0]
    lines = ['| model (fold) | mazes | relative threshold | starts per driving min, relative | alarm on | round-8 fixed threshold | starts per driving min, fixed | alarm on |', '|' + '---|' * 8]
    per_maze = {'relative': {}, 'fixed': {}}
    for k in range(5):
        mine = [x for x in runs if r8.FOLD_OF[x['world']] == k]
        a, b = rate_of(mine, 'relative', chosen[str(k)]), rate_of(mine, 'fixed', fixed[str(k)])
        lines.append(f'| {k} | {", ".join(w[-2:] for w in r8.GROUPS[k][1:])} | {chosen[str(k)]:.4f} | {a["starts_driving"]:.2f} | {100 * a["on_share"]:.0f}% | '
                     f'{fixed[str(k)]:.4f} | {b["starts_driving"]:.2f} | {100 * b["on_share"]:.0f}% |')
        for w in r8.GROUPS[k][1:]:
            m = [x for x in mine if x['world'] == w]
            per_maze['relative'][w] = rate_of(m, 'relative', chosen[str(k)])['starts_driving']
            per_maze['fixed'][w] = rate_of(m, 'fixed', fixed[str(k)])['starts_driving']
    a = r8.rates([r8.counts(x['p'], r8.alarm_of(r9.as_score(x['p'], 'relative'), chosen[str(r8.FOLD_OF[x['world']])])) for x in runs])
    b = r8.rates([r8.counts(x['p'], r8.alarm_of(x['p'], fixed[str(r8.FOLD_OF[x['world']])])) for x in runs])
    lines.append(f'| all | 15 mazes | - | {a["starts_driving"]:.2f} | {100 * a["on_share"]:.0f}% | - | {b["starts_driving"]:.2f} | {100 * b["on_share"]:.0f}% |')
    lines += ['', 'Warnings started per driving minute on each of the 15 train/val mazes (5 runs x 3 corruptions each); spread = max / min over the mazes:', '',
              '| rule | ' + ' | '.join(w.replace('train_maze_', '') for w in per_maze['fixed']) + ' | max / min |', '|' + '---|' * 17]
    for rule in ('relative', 'fixed'):
        v = list(per_maze[rule].values())
        lines.append(f'| {rule} | ' + ' | '.join(f'{x:.1f}' for x in v) + f' | {max(v) / min(v) if min(v) > 0 else float("inf"):.1f} |')
    text = '\n'.join(lines)
    json.dump({'sig_cc_H3': {'0': chosen}}, open(r9.THRESHOLDS, 'w'), indent=1)
    open(os.path.join(r9.HERE, 'calibration.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
