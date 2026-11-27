"""Shared helpers for the close-call analysis scripts (plain Python, no tricks).

NOTE: this analysis uses simulator ground truth (the true_* columns and the _true.png masks).
That is allowed here only because we are LABELLING and DIAGNOSING finished runs.
The robot never sees any of it.
"""

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
RESULTS = os.path.join(PROJECT, 'eval', 'results')

# the two sweeps (the old reduced_fov rows of the main sweep are ignored)
MAIN_SWEEP = os.path.join(RESULTS, 'nav_corruption_sweep_frozen_2026-10-29_1114')
FOV_SWEEP = os.path.join(RESULTS, 'nav_reduced_fov_crop_2026-11-01_1258')

# Other batches (e.g. the corner-start pilot): set CC_SWEEP_DIRS to the batch folder(s), separated by ';',
# and CC_OUT_DIR to the folder where the results of the scripts should go. Without them: the two old sweeps.
OUT = os.environ.get('CC_OUT_DIR', HERE)
CACHE = os.path.join(OUT, 'cache')           # per-run masks summary, written by bottom_edge_error.py

CLOSE_CALL_M = 0.06      # decision: close call = robot centre closer than 6 cm to a wall
COLLISION_M = 0.04       # collision = closer than 4 cm (COLLISION_CLEARANCE_M in controllers/maze_nav/config.py)
CAMERA_FOV = 1.4         # rad, horizontal field of view of the full 256 x 192 camera (world files)
FULL_WIDTH = 256         # camera width in pixels (the saved masks are 4 times smaller: 64 x 48)
MASK_SCALE = 4
STOP_AHEAD_M = 0.06      # navigator.py: a wall this close straight ahead blocks driving forward
STEP_S = 0.064           # one control step

CORRUPTIONS = ['low_illumination', 'motion_blur', 'defocus_blur', 'occlusion', 'noise',
               'brightness_contrast', 'reduced_fov']

# wall_scan.py lives in controllers/new_main; we reuse its row-to-distance geometry (WallScan.to_floor)
sys.path.insert(0, os.path.join(PROJECT, 'controllers', 'new_main'))
from wall_scan import WallScan, SPECK      # noqa: E402


def load_runs():
    """One row per run, both sweeps together (old reduced_fov rows dropped).
    Extra columns: run (folder name), steps_dir, sweep."""
    if os.environ.get('CC_SWEEP_DIRS'):
        parts = []
        for folder in os.environ['CC_SWEEP_DIRS'].split(';'):
            part = pd.read_csv(os.path.join(folder, 'runs_scored.csv'))
            part['sweep'] = os.path.basename(os.path.normpath(folder))
            part['root'] = folder
            parts.append(part)
        runs = pd.concat(parts, ignore_index=True)
    else:
        main = pd.read_csv(os.path.join(MAIN_SWEEP, 'runs_scored.csv'))
        main = main[main.corruption != 'reduced_fov'].copy()
        main['sweep'] = 'main'
        main['root'] = MAIN_SWEEP
        fov = pd.read_csv(os.path.join(FOV_SWEEP, 'runs_scored.csv'))
        fov['sweep'] = 'reduced_fov'
        fov['root'] = FOV_SWEEP
        runs = pd.concat([main, fov], ignore_index=True)
    runs['run'] = runs.world + '_' + runs.start + '_' + runs.walls + '_' + runs.corruption
    runs.loc[runs.corruption != 'clean', 'run'] += '_' + runs.severity.astype(str)   # clean folders have no severity
    runs['steps_dir'] = runs.root + os.sep + 'steps' + os.sep + runs.run
    return runs


def read_steps(steps_dir, columns=None):
    return pd.read_csv(os.path.join(steps_dir, 'steps.csv.gz'), usecols=columns)


# ---------- wall bottom edge and distance ----------

def bottom_rows(mask):
    """For every column: the lowest row that shows wall, or -1 if the column has no wall. mask: True = wall."""
    has_wall = mask.any(axis=0)
    lowest = mask.shape[0] - 1 - np.argmax(mask[::-1, :], axis=0)
    return np.where(has_wall, lowest, -1)


class DistanceTable:
    """Row -> distance (m) of the floor point at the bottom edge of that mask row, for one mask width.
    Uses WallScan.to_floor from controllers/new_main/wall_scan.py (the robot's own geometry).
    The saved masks are 4 times smaller than the camera picture, so we build a WallScan for a
    (width/4) x (height/4) picture with the same field of view."""

    def __init__(self, mask_width, mask_height=48):
        full_width = mask_width * MASK_SCALE
        fov = 2 * math.atan(math.tan(CAMERA_FOV / 2) * full_width / FULL_WIDTH)   # narrower in reduced_fov
        scan = WallScan(mask_width, mask_height, fov)
        v = np.arange(mask_height) + 1.0 - mask_height / 2           # bottom edge of each row
        u = np.arange(mask_width) + 0.5 - mask_width / 2
        forward, left = scan.to_floor(v[:, None], u[None, :])        # NaN above the horizon
        self.dist = np.hypot(forward, left)                          # rows x columns, metres from the camera


_tables = {}


def distance_table(mask_width):
    if mask_width not in _tables:
        _tables[mask_width] = DistanceTable(mask_width)
    return _tables[mask_width]


def row_to_distance(rows, mask_width):
    """rows: one row index per column (-1 = no wall). Returns metres (NaN if no wall or above the horizon)."""
    table = distance_table(mask_width).dist
    cols = np.arange(len(rows))
    out = np.full(len(rows), np.nan)
    ok = rows >= 0
    out[ok] = table[rows[ok], cols[ok]]
    return out


# ---------- events ----------

def close_call_events(times, clearance, min_gap_s=1.0):
    """Find close-call events in one run.
    times, clearance: arrays, one entry per step. An event is one continuous stretch below CLOSE_CALL_M.
    A new event starts only after the robot stayed above CLOSE_CALL_M for at least min_gap_s.
    Returns a list of (first_index, last_index) pairs."""
    below = np.where(clearance < CLOSE_CALL_M)[0]
    events = []
    for i in below:
        if events:
            last = events[-1][1]
            above_for = times[i] - times[last] - STEP_S          # time spent above the limit in between
            if above_for < min_gap_s:
                events[-1][1] = i                                # same event
                continue
        events.append([i, i])
    return [tuple(e) for e in events]
