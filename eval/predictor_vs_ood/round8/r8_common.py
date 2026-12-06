"""Round 8 helpers: maze folds, ours' alarm on logged runs, and the counts of warnings.

Simulator truth (clearance) is used for labels and evaluation only.
"""

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'round6'))
import closed_loop_run as cl                             # noqa: E402
import diagnose as dg                                    # noqa: E402  (puts controllers/new_main on the path)
from monitor import Alarm, DRIVING                       # noqa: E402

PROJECT = dg.PROJECT
PICTURE_S = 0.512
WARN_EVERY_S = 2.0         # as when the frozen thresholds were chosen (alarms.py): a warning every 2 s while ON, false unless a
NEAR_M = 0.10              #   collision follows within 2 s.   NEAR_M: "near a wall" in the tables
# maze groups of the frozen setup: pvo_common.make_folds() on the old sweeps; test maze k is in group k
GROUPS = [['test_maze_01', 'train_maze_01', 'train_maze_08', 'train_maze_18'],
          ['test_maze_02', 'train_maze_02', 'train_maze_04', 'train_maze_09'],
          ['test_maze_03', 'train_maze_05', 'train_maze_06', 'train_maze_10'],
          ['test_maze_04', 'train_maze_11', 'train_maze_12', 'train_maze_16'],
          ['test_maze_05', 'train_maze_13', 'train_maze_14', 'train_maze_20']]
FOLD_OF = {world: k for k, group in enumerate(GROUPS) for world in group}


def score_run(folder, corruption, world):
    """ours (picture + signals, seed 0) on a logged run, with the model of the maze's group (which never trained or validated on
    that group): step, time_s, score, smoothed, clearance, state per picture; collision time of the run"""
    model_name = f'test_maze_{FOLD_OF[world] + 1:02d}'      # (dg.offline_scores picks the model by this number)
    p = dg.offline_scores(folder, corruption, model_name, {str(k): 2.0 for k in range(5)})[['step', 'time_s', 'score', 'smoothed']]
    return with_truth(p, pd.read_csv(os.path.join(folder, 'steps.csv.gz'), usecols=['state', 'sim_time_s', 'true_clearance_m']))


def with_truth(pictures, steps):
    """add the navigator state, the true clearance (evaluation only) and the run's collision time to a run's pictures"""
    at = pictures.step.values.astype(int)
    hit = steps.sim_time_s.values[steps.true_clearance_m.values < 0.04]
    return pictures.assign(state=steps.state.values[at], clearance=steps.true_clearance_m.values[at],
                           t_collision=hit[0] if len(hit) else math.inf)


def alarm_of(pictures, threshold):
    """the monitor's alarm on a run's smoothed scores: (ON per picture, warning per picture: at the start and every 2 s while ON,
    exactly as counted when the frozen thresholds were chosen)"""
    alarm = Alarm(threshold)
    out = np.array([alarm.update(s, t) for s, t in zip(pictures.smoothed.values, pictures.time_s.values)], bool)
    return out[:, 0], out[:, 1]


def counts(pictures, alarm):
    """one run: pictures, driving pictures, warnings started (all / while driving), false warnings (all / near a wall), pictures
    with the alarm ON, pictures near a wall"""
    on, warning = alarm
    t = pictures.time_s.values
    driving = np.isin(pictures.state.values, DRIVING)
    near = pictures.clearance.values < NEAR_M
    start = on & ~np.concatenate([[False], on[:-1]])
    collision = pictures.t_collision.values[0]
    false = warning & ~((0 < collision - t) & (collision - t <= WARN_EVERY_S))
    return dict(pictures=len(t), driving=int(driving.sum()), starts=int(start.sum()), starts_driving=int((start & driving).sum()),
                false=int(false.sum()), false_near=int((false & near).sum()), on=int(on.sum()), near=int(near.sum()))


def rates(rows):
    """summed counts of many runs -> rates per minute and shares"""
    s = pd.DataFrame(rows).sum()
    minutes, driving = s.pictures * PICTURE_S / 60, s.driving * PICTURE_S / 60
    near = s.near * PICTURE_S / 60
    return dict(runs=len(rows), minutes=minutes, driving_share=s.driving / s.pictures, near_share=s.near / s.pictures,
                starts_run=s.starts / minutes, starts_driving=s.starts_driving / driving, false=s.false / minutes,
                false_near=s.false_near / near if near else math.nan, false_far=(s.false - s.false_near) / (minutes - near),
                on_share=s.on / s.pictures)
