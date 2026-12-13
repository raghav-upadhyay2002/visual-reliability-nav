"""Tunable constants for the maze_nav controller."""

import os

BLUR_ENABLED = False
BLUR_SIZE = 9

# Trial termination (eval-only, never fed into navigation)
TARGET_RADIUS = 0.1
COLLISION_THRESHOLD = 250  # infrared value; logged only when a world has grid metadata (see COLLISION_CLEARANCE_M)
# Ground-truth wall clearance (m, robot centre to wall surface) below which a trial
# ends as collided. The e-puck radius is ~0.037 m, so this fires about at contact.
COLLISION_CLEARANCE_M = 0.04

# Front-camera geometry as set in every maze world (E-puck proto: camera at
# 0.03 m forward / 0.028 m above the robot origin, origin resting at 0.0248 m;
# world fields camera_fieldOfView 1.4 and camera_rotation 0 1 0 0.3). Used to turn
# "where the wall meets the floor in the image" into a distance.
CAMERA_HEIGHT_M = 0.028
CAMERA_FORWARD_M = 0.03
CAMERA_PITCH_RAD = 0.3
CAMERA_HFOV_RAD = 1.4
# "Wall ahead" fires when the wall/floor boundary in the centre strip is as low in
# the image as a wall this far ahead (fraction of the maze's cell size, robot
# centre to wall surface), instead of waiting for the wall to fill 45% of the strip.
WALL_AHEAD_CELL_FRACTION = 0.5
WALL_AHEAD_MIN_COLUMN_COVERAGE = 0.6  # share of centre-strip columns that must show wall

# Right camera (level, 0.02 m right of the robot centre, fov 0.84): its height was
# fitted the same way from logged right_contact_row (row = 0.5 + f*h/D / image_height).
# "Wall on the right" fires when the wall base is as low in the right image as a
# wall this fraction of the cell size away (robot centre to wall surface).
CAMERA_RIGHT_HEIGHT_M = 0.05
CAMERA_RIGHT_HFOV_RAD = 0.84
CAMERA_RIGHT_OFFSET_M = 0.02
RIGHT_WALL_CELL_FRACTION = 0.6
RIGHT_WALL_MIN_COLUMN_COVERAGE = 0.6
# Front-right (thin stubs / door jambs seen end-on): distance-based check on the
# right third of the front image, fraction of the cell size.
FRONT_RIGHT_CELL_FRACTION = 0.4
FRONT_RIGHT_MIN_COVERAGE = 0.04

# Search / turn behaviour (frames at ~32 ms)
POST_TURN_FRAMES = 25          # keep turning left up to ~90 deg after the wall ahead clears, until a right wall is seen
SEARCH_CURVE_FRAMES = 94       # curve right at most ~3 s when no wall is on the right, then drive straight
SIDE_QUIET_FRAMES = 31         # target steering only after ~1 s with no left / front-right wall flag
FLIP_WINDOW_FRAMES = 62        # ~2 s
FLIP_LIMIT = 3                 # more turn-direction flips than this in the window -> wall-follow only
COMMIT_WALL_FRAMES = 62        # ~2 s of wall-following with target steering off
ESCAPE_TURN_FRAMES = 50        # ~1.6 s turning in place (about 180 deg) when the flip limit trips
FRONT_RIGHT_STEER_FRACTION = 0.6  # left/right wheel speed ratio when steering away from a front-right wall

# Recovery when boxed in (wall ahead, left and right)
BACKUP_FRAMES = 12
BACKUP_COOLDOWN_FRAMES = 40
BACKUP_SPEED_FRACTION = 0.6
TARGET_TURN_HOLD_FRAMES = 4  # min frames a target-seeking turn keeps its direction
TURN_IN_PLACE_FRACTION = 0.5  # in-place turn wheel speed, as a fraction of WHEEL_SPEED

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
