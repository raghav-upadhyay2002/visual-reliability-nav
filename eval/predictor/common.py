"""Shared definitions of the failure-predictor experiment: folders, constants, runs, events, folds, picture tables.

The setup is frozen (FROZEN_SETUP.md): don't tune the values here.

SIMULATOR TRUTH (true_* columns of the step logs) is used only for labels and evaluation. Every model input is
something the robot has: its (corrupted) camera picture and its own log signals.
"""

import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))

# recorded runs (not in git), made with eval/nav_eval.py; see eval/README.md
RESULTS = os.path.join(PROJECT, 'eval', 'results')
MAIN_SWEEP = os.path.join(RESULTS, 'nav_corruption_sweep_frozen_2026-10-29_1114')     # its old reduced_fov rows are not used
FOV_SWEEP = os.path.join(RESULTS, 'nav_reduced_fov_crop_2026-11-01_1258')
TOPUP_SWEEP = os.path.join(RESULTS, 'nav_topup_2026-11-29')                           # the new runs of the fresh test
CLOSED_LOOP = os.path.join(RESULTS, 'nav_closed_loop_2026-11-29')

CACHE = os.path.join(HERE, 'cache')            # not in git: prepared pictures and scores
OLD = os.path.join(CACHE, 'old')               # the two old sweeps: training, validation, thresholds
FRESH = os.path.join(CACHE, 'fresh')           # the top-up sweep: the fresh test
SCORES = os.path.join(CACHE, 'scores')
WEIGHTS = os.path.join(HERE, 'weights')        # only the seed-0 main-setting weights are in git
OUT = os.path.join(HERE, 'results')            # tables and thresholds (in git)

CLOSE_CALL_M = 0.06            # robot centre closer than 6 cm to a wall
COLLISION_M = 0.04             # closer than 4 cm (COLLISION_CLEARANCE_M in controllers/maze_robot/run_judge.py)
STEP_S = 0.064                 # one control step
PICTURE_EVERY_STEPS = 8        # one picture every 8 control steps = 0.512 s
IMG_W, IMG_H = 64, 48          # picture size the models see
SIGNAL_STEPS = 8               # robot signals: the last 8 samples, 2 steps apart (= the last 0.9 s)
SIGNAL_STRIDE = 2

FOLDS = 5                      # fold k: test on maze group k, validate on group k+1, train on the other 3
SEEDS = [0, 1, 2, 3, 4]
HORIZON = 2                    # s: false-alarm and warning window
LABEL_HORIZON = 3              # s: our predictors learn "close call within 3 s"
DANGER_CORRUPTIONS = ['reduced_fov', 'occlusion', 'motion_blur', 'defocus_blur']     # held out one at a time
FRESH_CORRUPTIONS = ['reduced_fov', 'occlusion', 'motion_blur']                      # (defocus_blur has no new runs)
OURS = ['pic_cc_H3', 'sig_cc_H3']                      # picture only, picture + robot signals
TRAINED = OURS + ['ood_vib', 'ood_ae']                 # (this order is the training order)
METHODS = ['random', 'blocked', 'corr_only', 'ood_vib', 'ood_ae'] + OURS
SEEDED = ['random', 'ood_vib', 'ood_ae'] + OURS        # methods with 5 seeds; the others have one


def score_path(setting, method, seed, fold):
    """scores of one method; setting: main, loco_<corruption>, fresh or fresh_loco_<corruption>"""
    return os.path.join(SCORES, f'{setting}__{method}_s{seed}__fold{fold}.npz')


# ---------- recorded runs ----------
def load_runs(folder=None):
    """One row per run of one batch folder, or (default) of the two old sweeps together.
    Extra columns: run (name of its step-log folder), steps_dir."""
    def read(path):
        part = pd.read_csv(os.path.join(path, 'runs_scored.csv'))
        part['root'] = path
        return part
    if folder:
        runs = read(folder)
    else:
        main = read(MAIN_SWEEP)
        runs = pd.concat([main[main.corruption != 'reduced_fov'], read(FOV_SWEEP)], ignore_index=True)
    runs['run'] = runs.world + '_' + runs.start + '_' + runs.walls + '_' + runs.corruption
    runs.loc[runs.corruption != 'clean', 'run'] += '_' + runs.severity.astype(str)   # clean folders have no severity
    runs['steps_dir'] = runs.root + os.sep + 'steps' + os.sep + runs.run
    return runs


def read_steps(steps_dir, columns=None):
    return pd.read_csv(os.path.join(steps_dir, 'steps.csv.gz'), usecols=columns)


def close_call_events(times, clearance, min_gap_s=1.0):
    """Close-call events of one run (arrays with one entry per step). An event is one continuous stretch below
    CLOSE_CALL_M; a new one starts only after the robot stayed above it for at least min_gap_s.
    Returns a list of (first_index, last_index)."""
    events = []
    for i in np.where(clearance < CLOSE_CALL_M)[0]:
        if events and times[i] - times[events[-1][1]] - STEP_S < min_gap_s:
            events[-1][1] = i
            continue
        events.append([i, i])
    return [tuple(e) for e in events]


# ---------- folds ----------
def make_folds():
    """5 maze groups, each with 1 test maze and 3 train/val mazes, the latter dealt out so that the groups hold
    similar numbers of collisions (most are in a few mazes). Returns {maze: fold}."""
    runs = load_runs()
    collisions = runs[runs.outcome == 'collided'].groupby('world').size()
    tests = sorted(w for w in runs.world.unique() if w.startswith('test_'))
    others = sorted((w for w in runs.world.unique() if not w.startswith('test_')),
                    key=lambda w: (-collisions.get(w, 0), w))
    fold_of = {w: i for i, w in enumerate(tests)}
    totals = [collisions.get(w, 0) for w in tests]
    counts = [1] * FOLDS
    for w in others:
        f = min((f for f in range(FOLDS) if counts[f] < 4), key=lambda f: (totals[f], f))
        fold_of[w] = f
        totals[f] += collisions.get(w, 0)
        counts[f] += 1
    return fold_of


# ---------- picture tables (built by build_data.py) ----------
class Pictures:
    """meta (one row per picture), images, robot signals and close-call events of one data set (OLD or FRESH)"""

    def __init__(self, folder):
        self.folder = folder
        self.meta = pd.read_pickle(os.path.join(folder, 'meta.pkl'))
        self.images = np.memmap(os.path.join(folder, 'images.u8'), dtype=np.uint8, mode='r',
                                shape=(len(self.meta), IMG_H, IMG_W, 3))
        self.signals = np.load(os.path.join(folder, 'signals.npy'))            # pictures x SIGNAL_STEPS x 4
        self.events = pd.read_csv(os.path.join(folder, 'events.csv'))
        fold_of = make_folds()
        self.meta['fold'] = self.meta.world.map(fold_of)
        self.events['fold'] = self.events.world.map(fold_of)

    def clean_set(self):
        """clean pictures for the OOD models (OLD only) and a table with their maze and fold"""
        table = pd.read_pickle(os.path.join(self.folder, 'clean_meta.pkl'))
        table['fold'] = table.world.map(make_folds())
        images = np.memmap(os.path.join(self.folder, 'clean.u8'), dtype=np.uint8, mode='r',
                           shape=(len(table), IMG_H, IMG_W, 3))
        return images, table
