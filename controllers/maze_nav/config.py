"""Tunable constants for the maze_nav controller."""

import os

BLUR_ENABLED = False
BLUR_SIZE = 9

# Trial termination (eval-only, never fed into navigation)
TARGET_RADIUS = 0.1
COLLISION_THRESHOLD = 250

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
