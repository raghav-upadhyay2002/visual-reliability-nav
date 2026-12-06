"""Round 9: how many closed-loop runs per condition would be needed (all 20 mazes, fold models that never saw the maze), paired by start,
to show with 80% power (two-sided 5%) that the best setting has fewer COLLISIONS than no warning AND than random warnings, without
losing success (non-inferiority margin 3 points)?

  python eval/predictor_vs_ood/round9/r9_power.py     (needs runs.csv from r9_analysis.py)  -> power.md

Collisions are rare (a few per 100 runs), so the paired comparison is a McNemar test: only starts where exactly one of the two runs has a
collision carry information. With p10 = share of starts where only the reference has a collision and p01 = only the method:
   n = (z_a * sqrt(p10 + p01) + z_b * sqrt(p10 + p01 - (p10 - p01)^2))^2 / (p10 - p01)^2
Success non-inferiority (one-sided 2.5%): n = ((z_a + z_b) * sd / (true difference + 0.03))^2 on the paired success differences.
Scenarios: (1) the differences observed in this round (rounds 6-9 runs), (2) a method that gets 50% of the ORACLE's collision reduction
(round 7: the ORACLE removes 4 of the 5 collisions), with the same discordance as observed for the best setting against no warning.
"""

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
Z_A, Z_B, Z_A1 = 1.959964, 0.841621, 1.959964       # two-sided 5%, 80% power, one-sided 2.5%
RUNS_PER_HOUR = 126                                  # round 8: 350 runs in 2 h 46 min (5 Webots at a time)


def mcnemar_n(p10, p01):
    d = p10 - p01
    if d <= 0:
        return math.inf
    return (Z_A * math.sqrt(p10 + p01) + Z_B * math.sqrt(p10 + p01 - d * d)) ** 2 / d ** 2


def pair_stats(runs, a, b):
    key = ['world', 'start', 'corruption']
    x, y = runs[runs.condition == a].set_index(key), runs[runs.condition == b].set_index(key)
    y = y.loc[x.index]
    p10 = float(((y.collided == 1) & (x.collided == 0)).mean())       # only the reference b has a collision
    p01 = float(((y.collided == 0) & (x.collided == 1)).mean())
    ds = (x.success - y.success).values.astype(float)
    return p10, p01, float(ds.mean()), float(ds.std(ddof=1)), len(x)


def main():
    runs = pd.read_csv(os.path.join(HERE, 'runs.csv'))
    candidates = [c for c in runs.condition.unique() if c.startswith(('ours', 'rule'))]
    lines = ['# Power: runs per condition for the best setting against no warning and random (all 20 mazes, fold models)', '',
             'Best setting = the ours / rule setting with the fewest collisions among those whose success is within 3 points of no warning (paired mean), in this round\'s 150 starts.', '']
    ok = []
    for c in candidates:
        p10, p01, ds, sd, n = pair_stats(runs, c, 'none')
        ok.append((c, runs[runs.condition == c].collided.sum(), ds))
    eligible = [o for o in ok if o[2] >= -0.03] or ok
    best = min(eligible, key=lambda o: (o[1], -o[2]))[0]
    lines += ['| setting | collisions | success difference vs no warning (points) | within 3 points? |', '|---|---|---|---|']
    lines += [f'| {c} | {k} | {100 * d:+.1f} | {"yes" if d >= -0.03 else "no"} |' for c, k, d in ok]
    lines += ['', f'**Best setting: {best}.**', '', '| scenario | comparison | starts with only the reference colliding / only the method | collision difference (points) | runs per condition (collisions, McNemar) | runs per condition (success within 3 points) |', '|---|---|---|---|---|---|']
    need = {}
    for ref in ('none', 'random'):
        p10, p01, ds, sd, n = pair_stats(runs, best, ref)
        n_success = ((Z_A1 + Z_B) * sd / (0.0 + 0.03)) ** 2          # true success difference 0, margin 3 points
        n_obs = mcnemar_n(p10, p01)
        lines.append(f'| observed | {best} vs {ref} | {p10:.3f} / {p01:.3f} | {100 * (p01 - p10):+.1f} | {"not reachable (no reduction seen)" if math.isinf(n_obs) else f"{n_obs:.0f}"} | {n_success:.0f} |')
        # half of the ORACLE's reduction against no warning: ORACLE removes collisions in oracle_removed of the no-warning collisions
        p10n, p01n, _, _, _ = pair_stats(runs, 'ORACLE', 'none')
        delta = 0.5 * (p10n - p01n)
        base = pair_stats(runs, best, 'none')
        discordant = max(base[0] + base[1], p10n + p01n)
        q10, q01 = (discordant + delta) / 2, (discordant - delta) / 2
        n_half = mcnemar_n(q10, q01)
        lines.append(f'| 50% of the ORACLE\'s reduction | {best} vs {ref} | {q10:.3f} / {q01:.3f} | {100 * (q01 - q10):+.1f} | {n_half:.0f} | {n_success:.0f} |')
        need[ref] = max(n_half, n_success)
    n = int(math.ceil(max(need.values()) / 20) * 20)
    per = n / 60
    lines += ['', f'**Planning number: about {n} runs per condition** (the larger of the two comparisons in the 50% scenario, rounded up to a multiple of 20) = {n / 20:.0f} per maze = {per:.1f} starts per maze and corruption.',
              f'Conditions to run: no warning, {best}, random matched to it (and the ORACLE diagnostic if wanted) = {3 * n} runs, about {3 * n / RUNS_PER_HOUR:.1f} h at {RUNS_PER_HOUR} runs per hour (round 8 speed). '
              f'The 225 no-warning corner-start runs on the 15 train/val mazes of round 8 can be reused for no warning only if the same starts are used.']
    open(os.path.join(HERE, 'power.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
