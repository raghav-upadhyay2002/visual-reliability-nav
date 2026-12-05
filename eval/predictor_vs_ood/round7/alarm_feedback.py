"""Round 7, part 1 (round-6 logs only, no new runs).

  python eval/predictor_vs_ood/round7/alarm_feedback.py      -> alarm_feedback.md

a) How often do warnings start, per condition and corruption, against the target of 1 false alarm per minute?
   A "start" = the alarm switching on. "False warnings per minute" is counted as when the thresholds were chosen (alarms.py): one
   warning at the start and one every 2 s while the alarm stays on, false unless a collision follows within 2 s, per minute of
   run time. "ours, recomputed on no-warning runs" = what ours' alarm does on the same starts when nothing reacts to it.
b) Does the response feed back into the predictor (picture + signals)?
   - which wheel commands does it read? (the live score is recomputed from the logged navigator commands)
   - score in the 2 s after a look against normal driving, and (the fair comparison) after the FIRST look of a run against the
     same moments of the no-warning run from the same start, which is identical up to that look.
"""

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'round6'))
import closed_loop_run as cl                             # noqa: E402
import diagnose as dg                                    # noqa: E402
import json                                              # noqa: E402
from monitor import DRIVING                              # noqa: E402

CORRUPTIONS = cl.CORRUPTIONS
H = 2.0                        # s, as when the thresholds were chosen: a warning every H s, false unless a collision within H s
PICTURE_S = 0.512


def runs_of(condition, corruption):
    r = pd.read_csv(os.path.join(cl.OUT, f'{condition}__{corruption}', 'runs_scored.csv'))
    return r[r.outcome != 'crashed']


def counts(pictures, steps):
    """one run: pictures (step, time_s, alarm) and its step log"""
    t, on = pictures.time_s.values, pictures.alarm.values.astype(bool)
    state = steps.state.values[pictures.step.values.astype(int)]
    driving = np.isin(state, DRIVING)
    start = on & ~np.concatenate([[False], on[:-1]])
    hit = steps.sim_time_s.values[steps.true_clearance_m.values < 0.04]
    collision = hit[0] if len(hit) else math.inf
    false = 0
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    for a, b in zip(edges[::2], edges[1::2] - 1):
        warnings = t[a] + H * np.arange(int((t[b] - t[a]) / H + 1e-9) + 1)
        false += len(warnings) - int(((collision - warnings > 0) & (collision - warnings <= H)).any())
    return dict(pictures=len(t), driving=int(driving.sum()), starts=int(start.sum()), starts_driving=int((start & driving).sum()),
                on=int(on.sum()), on_first=int(on[:3].any()), false=false)


def part_a(offline_none):
    rows = []
    for condition in ('ours', 'ood', 'random', 'ours, recomputed on no-warning runs'):
        for corruption in CORRUPTIONS:
            base = 'none' if 'recomputed' in condition else condition
            for r in runs_of(base, corruption).itertuples():
                folder = cl.run_folder(base, corruption, r)
                steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'), usecols=['state', 'sim_time_s', 'true_clearance_m'])
                pictures = offline_none[corruption, r.world, r.start] if base == 'none' else pd.read_csv(os.path.join(folder, 'monitor.csv'))
                rows.append(dict(condition=condition, corruption=corruption, **counts(pictures, steps)))
    d = pd.DataFrame(rows)
    lines = ['| condition | corruption | runs | run min | driving min | alarm starts | starts per run min | starts while driving per driving min | false warnings per run min (target 1) | time with alarm on | runs with alarm on from the start |',
             '|' + '---|' * 11]
    for condition in d.condition.unique():
        for corruption in CORRUPTIONS + ['danger']:
            x = d[(d.condition == condition) & d.corruption.isin(cl.DANGER if corruption == 'danger' else [corruption])]
            minutes, driving = x.pictures.sum() * PICTURE_S / 60, x.driving.sum() * PICTURE_S / 60
            lines.append(f'| {condition} | {corruption} | {len(x)} | {minutes:.1f} | {driving:.1f} | {x.starts.sum()} | {x.starts.sum() / minutes:.2f} | '
                         f'{x.starts_driving.sum() / driving:.2f} | {x.false.sum() / minutes:.2f} | {100 * x.on.sum() / x.pictures.sum():.0f}% | {x.on_first.sum()} |')
    return '\n'.join(lines)


def part_paired(offline_none):
    """whole runs, same starts: ours live (with the response) against ours recomputed on the no-warning run (without)"""
    rows = []
    for corruption in CORRUPTIONS:
        for r in runs_of('ours', corruption).itertuples():
            row = dict(corruption=corruption)
            for name, condition in (('with', 'ours'), ('without', 'none')):
                folder = cl.run_folder(condition, corruption, r)
                steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'), usecols=['state', 'sim_time_s', 'true_clearance_m'])
                pictures = offline_none[corruption, r.world, r.start] if condition == 'none' else pd.read_csv(os.path.join(folder, 'monitor.csv'))
                row.update({f'{k}_{name}': v for k, v in counts(pictures, steps).items()})
            rows.append(row)
    d = pd.DataFrame(rows)
    lines = ['| corruption | measure | with the response | without | difference [95% over starts] |', '|---|---|---|---|---|']
    rng = np.random.default_rng(7)
    for corruption in CORRUPTIONS + ['danger']:
        x = d[d.corruption.isin(cl.DANGER if corruption == 'danger' else [corruption])]
        draws = rng.integers(0, len(x), (4000, len(x)))
        for measure, column, scale in (('alarm starts per run min', 'starts', 60 / PICTURE_S), ('false warnings per run min', 'false', 60 / PICTURE_S),
                                       ('% of time alarm on', 'on', 100)):
            value = {}
            for name in ('with', 'without'):
                top, bottom = x[f'{column}_{name}'].values, x[f'pictures_{name}'].values
                value[name] = (scale * top.sum() / bottom.sum(), scale * top[draws].sum(axis=1) / bottom[draws].sum(axis=1))
            lo, hi = np.percentile(value['with'][1] - value['without'][1], [2.5, 97.5])
            lines.append(f'| {corruption} | {measure} | {value["with"][0]:.2f} | {value["without"][0]:.2f} | '
                         f'{value["with"][0] - value["without"][0]:+.2f} [{lo:+.2f}, {hi:+.2f}] |')
    return '\n'.join(lines)


def interval(d):
    rng = np.random.default_rng(7)
    lo, hi = np.percentile(d[rng.integers(0, len(d), (4000, len(d)))].mean(axis=1), [2.5, 97.5])
    return f'{d.mean():+.3f} [{lo:+.3f}, {hi:+.3f}]'


def part_b(offline_none, offline_ours):
    thresholds = json.load(open(os.path.join(dg.PVO, 'round5', 'thresholds.json')))['sig_cc_H3']['0']
    match = {'during a look': [], 'warning on, no look': [], 'warning off': []}
    commands = []
    after, normal, pairs, before_gap, capped_first = [], [], [], [], 0
    for corruption in CORRUPTIONS:
        for r in runs_of('ours', corruption).itertuples():
            folder = cl.run_folder('ours', corruption, r)
            live = pd.read_csv(os.path.join(folder, 'monitor.csv'))
            looks = pd.read_csv(os.path.join(folder, 'looks.csv'))
            steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'), usecols=['sim_time_s', 'left_cmd', 'right_cmd', 'true_x', 'true_y'])
            t = live.time_s.values
            looking, recent = np.zeros(len(t), bool), np.zeros(len(t), bool)
            for k in looks.itertuples():
                looking |= (t >= k.start_s) & (t <= k.end_s)
                recent |= (t > k.end_s) & (t <= k.end_s + 2.0)
                s = steps[(steps.sim_time_s > k.start_s) & (steps.sim_time_s <= k.end_s)]
                commands.append(s[['left_cmd', 'right_cmd']].values)
            both = live.merge(offline_ours[corruption, r.world, r.start], on='step', suffixes=('', '_log'))
            gap = (both.score - both.score_log).abs().values
            m_looking = np.isin(both.step, live.step[looking])
            for name, mask in (('during a look', m_looking), ('warning on, no look', ~m_looking & (both.alarm == 1).values),
                               ('warning off', ~m_looking & (both.alarm == 0).values)):
                match[name] += list(gap[mask])
            recent &= ~looking
            driving = np.isin(live.state.values, DRIVING) & ~looking & ~recent
            for mask, where in ((recent, after), (driving, normal)):
                where += [dict(corruption=corruption, score=s, on=a) for s, a in zip(live.smoothed.values[mask], live.alarm.values[mask])]
            # the first look of the run against the same moments without any response
            if len(looks) == 0:
                continue
            k = looks.iloc[0]
            none = offline_none[corruption, r.world, r.start]
            path = pd.read_csv(os.path.join(cl.run_folder('none', corruption, r), 'steps.csv.gz'), usecols=['true_x', 'true_y'])
            upto = int((steps.sim_time_s <= k.start_s + 1e-6).sum())
            if upto > len(path) or np.abs(steps[['true_x', 'true_y']].values[:upto] - path.values[:upto]).max() > 0:
                capped_first += 1               # the speed cap had already changed the run before its first look
                continue
            same = live[live.time_s <= k.start_s + 1e-6].merge(none, on='step', suffixes=('', '_none'))
            before_gap.append(float((same.score - same.score_none).abs().max()))
            if none.time_s.max() < k.end_s + 5 or t.max() < k.end_s + 5:
                continue
            row = dict(corruption=corruption)
            for name, p in (('look', live), ('none', none)):
                window = p[(p.time_s > k.end_s) & (p.time_s <= k.end_s + 2.0)]
                on = p.alarm.values.astype(bool)
                start = on & ~np.concatenate([[False], on[:-1]])
                row[f'score_{name}'] = window.smoothed.mean()
                row[f'on_{name}'] = window.alarm.mean()
                row[f'starts_{name}'] = int((start & (p.time_s.values > k.start_s + 1e-6) & (p.time_s.values <= k.end_s + 5.0)).sum())
            pairs.append(row)
    threshold = np.mean(list(thresholds.values()))
    out = ['### which wheel commands does the predictor read?',
           'Live score against the score recomputed from the logged NAVIGATOR commands (ours runs of round 6):', '',
           '| pictures | n | largest difference |', '|---|---|---|']
    out += [f'| {name} | {len(v)} | {max(v):.5f} |' for name, v in match.items()]
    c = np.concatenate(commands)
    stopped = np.mean((np.abs(c) < 0.05).all(axis=1))
    forward = np.mean((c > 0).all(axis=1))
    spot = np.mean(c[:, 0] * c[:, 1] < 0)
    out += ['', f'Navigator commands during the looks ({len(c)} steps; the motors meanwhile got 0 or +-1 rad/s): driving forward {100 * forward:.0f}%, '
            f'turning on the spot {100 * spot:.0f}%, both zero {100 * stopped:.0f}%; median |left| {np.median(np.abs(c[:, 0])):.1f}, |right| {np.median(np.abs(c[:, 1])):.1f} rad/s.']
    out += ['', '### score in the 2 s after a look against normal driving (ours runs; NOT a fair comparison: looks start when the score is high)',
            f'(mean threshold of the 5 folds: {threshold:.3f})', '',
            '| corruption | pictures after a look | mean score | alarm on | pictures of normal driving | mean score | alarm on |', '|' + '---|' * 7]
    a, n = pd.DataFrame(after), pd.DataFrame(normal)
    for corruption in CORRUPTIONS + ['danger']:
        names = cl.DANGER if corruption == 'danger' else [corruption]
        x, y = a[a.corruption.isin(names)], n[n.corruption.isin(names)]
        out.append(f'| {corruption} | {len(x)} | {x.score.mean():.3f} | {100 * x.on.mean():.0f}% | {len(y)} | {y.score.mean():.3f} | {100 * y.on.mean():.0f}% |')
    p = pd.DataFrame(pairs)
    out += ['', '### first look of an ours run against the same moments of the no-warning run (only runs identical until that look)',
            f'Runs with a look: {len(before_gap) + capped_first}; left out because the speed cap had changed the run before the first look: {capped_first}; '
            f'identical until the look: {len(before_gap)} (largest score difference up to it {max(before_gap):.5f}). '
            f'Of these, both runs still going 5 s after the look: {len(p)}.', '',
            '| corruption | pairs | score 2 s after: look / none / difference [95%] | alarm on in those 2 s: look / none | alarm starts from look start to 5 s after: look / none | pairs with more / fewer starts |',
            '|' + '---|' * 6]
    for corruption in CORRUPTIONS + ['danger']:
        x = p[p.corruption.isin(cl.DANGER if corruption == 'danger' else [corruption])]
        if len(x) == 0:
            continue
        d = x.starts_look - x.starts_none
        out.append(f'| {corruption} | {len(x)} | {x.score_look.mean():.3f} / {x.score_none.mean():.3f} / {interval((x.score_look - x.score_none).values)} | '
                   f'{100 * x.on_look.mean():.0f}% / {100 * x.on_none.mean():.0f}% | {x.starts_look.sum()} / {x.starts_none.sum()} (diff per pair {interval(d.values.astype(float))}) | '
                   f'{(d > 0).sum()} / {(d < 0).sum()} |')
    return '\n'.join(out)


def main():
    thresholds = json.load(open(os.path.join(dg.PVO, 'round5', 'thresholds.json')))['sig_cc_H3']['0']
    cache = os.path.join(dg.PROJECT, 'eval', 'results', 'r7_offline_scores.pkl')       # (scoring takes ~10 min; delete to redo)
    offline = pd.read_pickle(cache) if os.path.exists(cache) else {}
    if not offline:
        for condition in ('none', 'ours'):
            offline[condition] = {}
            for corruption in CORRUPTIONS:
                for r in runs_of(condition, corruption).itertuples():
                    offline[condition][corruption, r.world, r.start] = dg.offline_scores(cl.run_folder(condition, corruption, r), corruption, r.world, thresholds)
                print(condition, corruption, 'scored', flush=True)
        pd.to_pickle(offline, cache)
    text = '\n'.join(['# Round 7, part 1 (round-6 logs)', '', '## a) warnings per minute', part_a(offline['none']),
                      '', '## b) feedback from the response into the predictor', part_b(offline['none'], offline['ours']),
                      '', '### whole runs from the same starts, with and without the response (they differ after the first intervention)',
                      part_paired(offline['none'])])
    open(os.path.join(HERE, 'alarm_feedback.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
