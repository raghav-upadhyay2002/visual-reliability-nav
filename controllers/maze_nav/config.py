"""Tunable constants for the maze_nav controller."""

import os

BLUR_ENABLED = False
BLUR_SIZE = 9

# Trial termination (eval-only, never fed into navigation)
TARGET_RADIUS = 0.1
COLLISION_THRESHOLD = 250
# A proximity-sensor reading above COLLISION_THRESHOLD only counts as a collision when the ground-truth
# distance to the nearest real wall is also under this (E-puck body radius is 3.7 cm, so physical contact
# reads about 4 cm). Decorative props do not block the robot but spike the sensors (see
# eval/diagnostics/prop_collision_check), and would otherwise end trials on a non-event.
# Eval-only ground truth: never a controller input.
COLLISION_CONTACT_CLEARANCE_M = 0.08

# Front-camera wall detection (edge-density based)
WALL_DENSITY_EPSILON = 0.005
WALL_CONSECUTIVE_FRAMES = 3
WALL_AHEAD_CONSECUTIVE_FRAMES = 2
WALL_TURN_HOLD_FRAMES = 9

# Right-camera wall detection (brightness based)
RIGHT_CAMERA_SPLIT_RATIO = 0.4
RIGHT_WALL_BRIGHTNESS_THRESHOLD = 195.0

# Navigation
WHEEL_SPEED = 5.0
WALL_FOLLOW_CURVE_FACTOR = 0.85

# Reliability dataset image sampling -- overridable for one-off dense/full-res
# captures (e.g. showcase video recording) without touching normal sweep runs.
IMAGE_SAMPLE_INTERVAL_S = float(os.environ.get('MAZE_NAV_IMAGE_INTERVAL_S', 0.5))
_save_w = int(os.environ.get('MAZE_NAV_IMAGE_SAVE_W', 128))
_save_h = int(os.environ.get('MAZE_NAV_IMAGE_SAVE_H', 96))
IMAGE_SAVE_SIZE = (_save_w, _save_h)  # (width, height)

# Spawn randomization
EPUCK_RESTING_Z = 0.0248092
BALL_RESTING_Z = 0.030379
SPAWN_MIN_SEPARATION_FRACTION = 0.5

# Stop-and-reobserve safety wrapper (see reobserve.py). Off by default
# (MAZE_NAV_REOBSERVE=1 to enable) so it never affects existing sweeps.
# Threshold is deliberately stricter than WALL_FRAC_THRESHOLD=0.45 -- that
# already means "wall present"; this means "still very close and not
# resolving", which is what the maze3/maze9 failures documented in
# problem.md actually look like (mean_right pinned near 1.0 for seconds
# before impact, not a single-frame spike).
REOBSERVE_DANGER_THRESHOLD = 0.85
REOBSERVE_PERSISTENCE_FRAMES = 20  # ~0.64s at 32ms/step of sustained danger before pausing
REOBSERVE_STOP_FRAMES = 16         # ~0.5s stopped, re-averaging the same signals
REOBSERVE_TURN_FRAMES = 10         # ~0.32s corrective turn if still risky after the pause
