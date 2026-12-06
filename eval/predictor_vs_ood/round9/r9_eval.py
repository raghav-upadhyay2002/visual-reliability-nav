"""Round 9, Part A: every warning method on the same pictures, with the same 4-picture moving average, alarm and warning rules.

Data: the old sweeps ('old': 20 mazes in 5 groups; the model / rule of fold k is tested on group k, validated on group k+1) and the
fresh top-up runs ('fresh': scored by the models of the maze's group). Only reduced_fov, occlusion, motion_blur at severity 4-5.
Validation data for every choice = the TRAIN mazes of the validation group only (no test maze).

Rates are "warnings STARTED per DRIVING minute" (alarm onsets while the navigator is driving / driving minutes); "false alarms per
driving minute" count the warnings (at the start and every 2 s while the alarm is on, while driving) that no collision follows
within 2 s (as alarms.py).
"""

import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_common as r9                                   # noqa: E402
import r9_data as rd                                     # noqa: E402
import r9_features as rf                                 # noqa: E402
import r9_states as rs                                   # noqa: E402

sys.path.insert(0, r9.r8.dg.PVO)
import alarms as al                                      # noqa: E402
import train_lib as tl                                   # noqa: E402

CACHE = os.path.join(r9.HERE, 'cache')
RATES = (0.75, 1.5, 3.0)
HORIZON = 2.0


class Data:
    """old and fresh pictures of the three danger corruptions at severity 4-5, with labels and the driving flag"""

    def __init__(self):
        states = rs.get()
        self.caches = {'old': rd.Cache('old'), 'fresh': rd.Cache('fresh')}
        self.rows, self.arr = {}, {}
        for name, c in self.caches.items():
            rows = c.danger()
            m = c.meta.iloc[rows]
            assert (m.index.values == rows).all()
            collision = (m.time_s + m.t_to_collision).groupby(m.run.values).transform('min').values
            pos = (m.t_to_collision.values <= rd.H) | (m.t_to_close_call.values <= rd.H)
            self.rows[name] = rows
            self.arr[name] = dict(run_id=pd.factorize(m.run.values)[0], run=m.run.values, time_s=m.time_s.values, row=m.row_in_run.values,
                                  world=m.world.values, fold=m.fold.values, corruption=m.corruption.values, y=pos,
                                  ok=pos | ~m.in_close_call.values, in_cc=m.in_close_call.values, driving=states[name][rows],
                                  t_collision=np.where(np.isfinite(collision), collision, np.inf), clearance=m.clearance_m.values)
            ev = c.events[c.events.run.isin(set(m.run.values))]
            self.arr[name]['events'] = ev
            assert (np.diff(self.arr[name]['run_id']) >= 0).all()

    def subset(self, name, mask):
        """arrays of the pictures where mask (over the danger rows) is true (whole runs; run ids are renumbered)"""
        a = self.arr[name]
        out = {k: v[mask] for k, v in a.items() if k != 'events'}
        out['run_id'] = pd.factorize(out['run'])[0]
        out['events'] = a['events']
        out['name'], out['mask'] = name, mask
        return out

    def part(self, name, which, fold):
        """which: 'val' (train mazes of group fold+1, old), 'test' (group fold, old) or 'fresh' (maze group fold, fresh runs)"""
        a = self.arr[name]
        if which == 'val':
            mask = (a['fold'] == (fold + 1) % 5) & np.char.startswith(a['world'].astype(str), 'train_')
        else:
            mask = a['fold'] == fold
        return self.subset(name, mask)


# ---------- scores ----------
def model_raw(data, which, fold, tag, seed=0):
    """raw (unsmoothed) score of a trained model on a part: tag 'fixed__pic_cc_H3' (round 9), 'main__sig_cc_H3' (frozen, round 5) or
    'main__ood_vib'; the saved arrays cover all pictures of the fold, the part keeps the danger rows (and train mazes for 'val')"""
    name = 'fresh' if which == 'fresh' else 'old'
    main = os.path.join(rd.MAIN_CACHE, 'scores')
    if tag.startswith('fixed__'):
        z = np.load(os.path.join(CACHE, f'{tag}_s{seed}__fold{fold}.npz'))
    elif which == 'fresh':
        z = np.load(os.path.join(main, tag.replace('main__', 'fresh__') + f'_s{seed}__fold{fold}.npz'))
    else:
        z = np.load(os.path.join(main, f'{tag}_s{seed}__fold{fold}.npz'))
    key = {'val': 'val', 'test': 'test', 'fresh': 'fresh' if tag.startswith('fixed__') else 'test'}[which]
    return z[key]


def rows_of_fold(cache, fold):
    return np.where(cache.meta.fold.values == fold)[0]


def part_scores(data, part, which, fold, raw_all):
    """pick the part's pictures out of an array that covers all pictures of the fold's val / test / fresh part"""
    cache = data.caches[part['name']]
    group = (fold + 1) % 5 if which == 'val' else fold
    rows_group = rows_of_fold(cache, group)
    part_rows = data.rows[part['name']][part['mask']]
    return raw_all[np.searchsorted(rows_group, part_rows)]


def smooth(score, part, window=al.SMOOTH_PICTURES):
    if window == 1:
        return score.astype(np.float64)
    return al.smooth(score, part['row'])


def relative_score(smoothed, part):
    out = np.zeros(len(smoothed))
    starts = np.searchsorted(part['run_id'], np.arange(part['run_id'].max() + 1))
    ends = np.append(starts[1:], len(smoothed))
    for a, b in zip(starts, ends):
        out[a:b] = r9.relative(smoothed[a:b], part['time_s'][a:b])
    return out


# ---------- thresholds and metrics ----------
def alarm_stats(score, part, threshold):
    filled = al.alarm_state(score, part['run_id'], threshold)
    run, onset, end = al.stretches(filled, part['run_id'], part['time_s'])
    return filled, run, onset, end


def warning_list(score, part, threshold):
    """the warnings of an alarm rule (alarms.py): one when an ON stretch starts, then one every 2 s while it stays on.
    returns the alarm state per picture and, per warning: run, time, the picture it falls on, driving there?, first of its stretch?"""
    filled, run, onset, end = alarm_stats(score, part, threshold)
    n = np.floor((end - onset) / HORIZON + 1e-9).astype(int) + 1
    stretch = np.repeat(np.arange(len(run)), n)
    k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    time = onset[stretch] + HORIZON * k
    key = part['run_id'] * 1e5 + part['time_s']
    idx = np.minimum(np.searchsorted(key, run[stretch] * 1e5 + time - 1e-6), len(key) - 1)
    return filled, dict(run=run[stretch], time=time, idx=idx, driving=part['driving'][idx], first=k == 0)


def rates(score, part, threshold):
    """warnings (every 2 s while on) and alarm starts per driving minute, as numbers of warnings / driving minutes"""
    _, w = warning_list(score, part, threshold)
    return (w['driving']).sum(), (w['driving'] & w['first']).sum(), part['driving'].sum() * r9.r8.PICTURE_S / 60


def pick_threshold(score, part, target):
    """from the top down: the first threshold that reaches `target` WARNINGS per driving minute, or the one above it if closer"""
    candidates = np.unique(np.quantile(score, 1 - np.geomspace(1e-4, 0.9, 200)))[::-1]
    above = None
    for thr in candidates:
        n, _, minutes = rates(score, part, thr)
        rate = n / minutes
        if rate >= target:
            if above is not None and target - above[1] < rate - target:
                return above[0]
            return float(thr)
        above = (float(thr), rate)
    return above[0]


def maze_stats(score, part, threshold):
    """per maze: driving minutes, warnings and starts while driving, false warnings, events and events warned >= 1 s early"""
    filled, w = warning_list(score, part, threshold)
    rid, t = part['run_id'], part['time_s']
    first = np.searchsorted(rid, np.arange(rid.max() + 1))
    world_of_run = part['world'][first]
    tc_of_run = part['t_collision'][first]
    stats = {x: dict(minutes=0.0, warnings=0, starts=0, false=0, cc=0, cc_early=0, coll=0, coll_early=0) for x in np.unique(part['world'])}
    for x in stats:
        stats[x]['minutes'] = (part['driving'] & (part['world'] == x)).sum() * r9.r8.PICTURE_S / 60
    true = (tc_of_run[w['run']] - w['time'] > 0) & (tc_of_run[w['run']] - w['time'] <= HORIZON)
    for x in stats:
        mine = (world_of_run[w['run']] == x) & w['driving']
        stats[x]['warnings'] = int(mine.sum())
        stats[x]['starts'] = int((mine & w['first']).sum())
        stats[x]['false'] = int((mine & ~true).sum())
    ev = part['events']
    run_ids = {run: i for i, run in enumerate(pd.unique(part['run']))}
    e = ev[ev.run.isin(run_ids)]
    er = np.array([run_ids[x] for x in e.run])
    lead = al.leads_before_events(filled, rid, t, er, e.start_s.values, HORIZON) if len(e) else np.zeros(0)
    for w, l in zip(world_of_run[er], lead):
        stats[w]['cc'] += 1
        stats[w]['cc_early'] += int(l >= 1.0)
    coll_runs = np.where(np.isfinite(tc_of_run))[0]
    lead = al.leads_before_events(filled, rid, t, coll_runs, tc_of_run[coll_runs], HORIZON) if len(coll_runs) else np.zeros(0)
    for r, l in zip(coll_runs, lead):
        stats[world_of_run[r]]['coll'] += 1
        stats[world_of_run[r]]['coll_early'] += int(l >= 1.0)
    return stats


def timing_aucs(score, part):
    """one AUC per event: score in the 2 s before it against the earlier pictures of the same run (not near another event, not in a
    close call); returns (world, kind, auc)"""
    rid, t = part['run_id'], part['time_s']
    first = np.searchsorted(rid, np.arange(rid.max() + 1))
    ends = np.append(first[1:], len(rid))
    run_ids = {run: i for i, run in enumerate(pd.unique(part['run']))}
    ev = part['events']
    ev = ev[ev.run.isin(run_ids)]
    by_run = ev.groupby('run').start_s.apply(list).to_dict()
    todo = [(run_ids[r], s, 'close_call') for r, s in zip(ev.run, ev.start_s)]
    todo += [(r, part['t_collision'][first[r]], 'collision') for r in np.where(np.isfinite(part['t_collision'][first]))[0]]
    inv = {i: r for r, i in run_ids.items()}
    out = []
    for r, T, kind in todo:
        a, b = first[r], ends[r]
        tt, ss = t[a:b], score[a:b]
        pos = (tt >= T - HORIZON - 1e-9) & (tt < T - 1e-9)
        neg = (tt < T - HORIZON - 1e-9) & ~part['in_cc'][a:b]
        for other in by_run.get(inv[r], []):
            neg &= ~((tt >= other - HORIZON - 1e-9) & (tt < other + 1e-9))
        if pos.sum() == 0 or neg.sum() == 0:
            continue
        sel = pos | neg
        ranks = rankdata(ss[sel])
        y = pos[sel]
        out.append((part['world'][a], kind, (ranks[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())))
    return out


def average_precision(score, y):
    """area under the precision-recall curve (mean of the precision at each positive picture, best score first)"""
    order = np.argsort(-score, kind='stable')
    hit = y[order]
    return float((np.cumsum(hit)[hit] / (np.flatnonzero(hit) + 1)).mean())


def auroc_ap(score, part):
    ok = part['ok']
    y, s = part['y'][ok], score[ok]
    return tl.auc(s, y), average_precision(s, y)
