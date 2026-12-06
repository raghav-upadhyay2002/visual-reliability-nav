"""Round 9, Part A report: every method on the test folds of the old recordings and on the fresh-test runs (models / rules that never
saw the maze), thresholds from the validation data (train mazes of the validation group) for 0.75 / 1.5 / 3 warnings per driving minute.

  python eval/predictor_vs_ood/round9/offline_report.py   -> offline_tables.md

Unit of resampling = the maze (20 mazes per set, 2,000 draws, the same draws for every method). AUROC / AUPRC = mean over the mazes
that have a positive picture of the per-maze value (scale-free across models). Percent of events warned >= 1 s early = pooled over the
mazes drawn. Timing AUC = mean over the events of the mazes drawn.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_eval as ev                                     # noqa: E402
import r9_methods as mt                                  # noqa: E402

KEYS = ['minutes', 'warnings', 'starts', 'false', 'cc', 'cc_early', 'coll', 'coll_early']
N_DRAWS = 2000
MODES = ('val', 'matched')      # threshold from the validation pictures / from the test pictures themselves (diagnostic: the same rate for every method)
SHOWN = [('ours_sig_rel', 'ours (relative rule; chosen)'), ('ours_sig', 'ours, fixed rule'), ('ours_pic', 'ours without action history (picture only)'),
         ('ours_pic_single', 'ours without temporal information (single picture)'), ('brightness', 'brightness rule'), ('blur', 'blur rule'),
         ('wall_share', 'wall-share rule'), ('wall_rise', 'wall-share-rise rule'), ('lr', 'logistic regression (signals)'),
         ('ood_kl', 'OOD-KL'), ('ours_sig_old', 'ours, frozen round-5 model (old labels)')]


def collect(data, feats, params, which):
    """per method: per-maze stats at each rate, per-maze AUROC / AUPRC, timing AUCs"""
    out = {}
    for method, _ in SHOWN:
        stats = {(mode, r): {} for mode in MODES for r in ev.RATES}
        auc, ap, timing = {}, {}, []
        for fold in range(5):
            val = data.part('old', 'val', fold)
            thr = {r: ev.pick_threshold(mt.final_score(data, feats, params, method, 'val', fold, val), val, r) for r in ev.RATES}
            part = data.part('old', 'test', fold) if which == 'folds' else data.part('fresh', 'fresh', fold)
            score = mt.final_score(data, feats, params, method, 'test' if which == 'folds' else 'fresh', fold, part)
            for r in ev.RATES:
                stats['val', r].update(ev.maze_stats(score, part, thr[r]))
                stats['matched', r].update(ev.maze_stats(score, part, ev.pick_threshold(score, part, r)))
            for world in np.unique(part['world']):
                m = part['world'] == world
                y, ok = part['y'][m], part['ok'][m]
                if y[ok].sum() > 0:
                    auc[world] = ev.tl.auc(score[m][ok], y[ok])
                    ap[world] = ev.average_precision(score[m][ok], y[ok])
            timing += ev.timing_aucs(score, part)
        out[method] = dict(stats=stats, auc=auc, ap=ap, timing=timing)
    return out


def summary(res, mazes, draw):
    """metrics of one resample (indices into mazes, with repeats)"""
    w = np.bincount(draw, minlength=len(mazes))
    out = {}
    for key, name in (('auc', 'auroc'), ('ap', 'auprc')):
        v = np.array([res[key].get(m, 0.0) for m in mazes])
        use = w * np.array([m in res[key] for m in mazes])
        out[name] = float((v * use).sum() / use.sum()) if use.sum() else np.nan
    for mode in MODES:
        early = []
        for r in ev.RATES:
            tot = {k: sum(w[i] * res['stats'][mode, r][mazes[i]][k] for i in range(len(mazes))) for k in KEYS}
            out[f'{mode}_warn{r}'] = tot['warnings'] / tot['minutes']
            out[f'{mode}_false{r}'] = tot['false'] / tot['minutes']
            out[f'{mode}_coll{r}'] = 100 * tot['coll_early'] / tot['coll'] if tot['coll'] else np.nan
            out[f'{mode}_cc{r}'] = 100 * tot['cc_early'] / tot['cc'] if tot['cc'] else np.nan
            early.append(100 * (tot['cc_early'] + tot['coll_early']) / (tot['cc'] + tot['coll']))
        out[f'{mode}_early_mean'] = float(np.mean(early))
    index = {m: i for i, m in enumerate(mazes)}
    for kind in ('collision', 'close_call'):
        v = np.array([(w[index[m]], a) for m, k, a in res['timing'] if k == kind])
        out[f'timing_{kind}'] = float((v[:, 0] * v[:, 1]).sum() / v[:, 0].sum()) if len(v) and v[:, 0].sum() else np.nan
    return out


def table(results, which, mazes, draws):
    lines = [f'### {which}', '', '| method | AUROC | AUPRC | timing AUC collisions | timing AUC close calls |', '|---|---|---|---|---|']
    boots = {m: [summary(results[m], mazes, d) for d in draws] for m, _ in SHOWN}
    point = {m: summary(results[m], mazes, np.arange(len(mazes))) for m, _ in SHOWN}

    def ci(m, key, fmt='{:.3f}'):
        v = np.array([b[key] for b in boots[m]], float)
        v = v[~np.isnan(v)]
        return (fmt + ' [' + fmt + ', ' + fmt + ']').format(point[m][key], *np.percentile(v, [2.5, 97.5])) if len(v) else 'n/a'
    for m, label in SHOWN:
        lines.append(f'| {label} | {ci(m, "auroc")} | {ci(m, "auprc", "{:.4f}")} | {ci(m, "timing_collision", "{:.2f}")} | {ci(m, "timing_close_call", "{:.2f}")} |')
    for mode, what in (('val', 'threshold from the validation pictures (the achieved rate on the test pictures is shown)'),
                       ('matched', 'DIAGNOSTIC: threshold set on the test pictures themselves, so every method has the same rate')):
        for r in ev.RATES:
            lines += ['', f'**{r} warnings per driving minute, {what}**', '',
                      '| method | warnings / driving min | false alarms / driving min | collisions warned >= 1 s early | close calls warned >= 1 s early |', '|---|---|---|---|---|']
            for m, label in SHOWN:
                lines.append(f'| {label} | {ci(m, f"{mode}_warn{r}", "{:.2f}")} | {ci(m, f"{mode}_false{r}", "{:.2f}")} | {ci(m, f"{mode}_coll{r}", "{:.0f}")} | {ci(m, f"{mode}_cc{r}", "{:.0f}")} |')
    lines += ['', '**Ours (relative rule) minus each other method** (paired over the same mazes): mean over the three rates of the % of all events warned >= 1 s early, validation thresholds / same-rate thresholds, and AUROC:', '',
              '| other method | early, points (validation thresholds) | early, points (same rate) | AUROC |', '|---|---|---|---|']

    def diff(m, key, fmt):
        d = np.array([a[key] - b[key] for a, b in zip(boots['ours_sig_rel'], boots[m])], float)
        d = d[~np.isnan(d)]
        return (fmt + ' [' + fmt + ', ' + fmt + ']').format(point['ours_sig_rel'][key] - point[m][key], *np.percentile(d, [2.5, 97.5])) if len(d) else 'n/a'
    for m, label in SHOWN[1:]:
        lines.append(f'| {label} | {diff(m, "val_early_mean", "{:+.1f}")} | {diff(m, "matched_early_mean", "{:+.1f}")} | {diff(m, "auroc", "{:+.3f}")} |')
    return lines, point


def main():
    data = ev.Data()
    feats = mt.features(data)
    params = mt.get_params(data, feats)
    rng = np.random.default_rng(9)
    lines = ['# Round 9, Part A: offline comparison', '',
             'Danger corruptions only (reduced_fov, occlusion, motion_blur), severity 4-5. Thresholds: validation data (train mazes), 0.75 / 1.5 / 3 warnings per driving minute. Intervals: 95% over 20 mazes.', '']
    for which, name in (('folds', 'Test folds of the old recordings (models and rules never saw the maze)'), ('fresh', 'Fresh-test runs (top-up sweep, models and rules never saw the maze)')):
        res = collect(data, feats, params, which)
        mazes = sorted({w for m in res.values() for w in m['stats']['val', ev.RATES[0]]})
        draws = rng.integers(0, len(mazes), (N_DRAWS, len(mazes)))
        text, point = table(res, name, mazes, draws)
        n = {r: {k: sum(res['ours_sig_rel']['stats']['val', r][m][k] for m in mazes) for k in KEYS} for r in ev.RATES}
        lines += text + ['', f'Events in this set: {n[1.5]["cc"]} close calls (of which {n[1.5]["coll"]} collisions counted again as collisions), {n[1.5]["minutes"]:.0f} driving minutes.', '']
    open(os.path.join(ev.r9.HERE, 'offline_tables.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
