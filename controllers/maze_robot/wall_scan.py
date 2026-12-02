"""Camera "fake lidar": turn the wall picture into "how far is the wall" in many directions.

Idea: the floor is flat and we know how high the camera is and how much it looks down.
So every pixel that shows FLOOR can be turned into a point on the floor, in metres.
In each picture column, the row where the wall stands on the floor tells how far that wall is.

Directions use one rule everywhere in this project:
    x = forward, y = left, angles counter-clockwise (+ = to the left).
"""

import math

import cv2
import numpy as np

CAM_HEIGHT = 0.0279     # m, camera above the floor (measured)
CAM_PITCH = 0.3         # rad, camera looks down this much (camera_rotation in the world file)
CAM_FORWARD = 0.03      # m, camera sits this far in front of the robot centre
MAX_RANGE = 1.5         # m, walls farther than this are not trusted (one pixel row is many cm there)
COLUMN_STEP = 4         # use every 4th picture column (64 directions are plenty)
SPECK = (5, 3)          # wall blobs smaller than 5 rows x 3 columns are treated as mistakes and ignored
                        #    (odd sizes, so the cleaning does not shift the picture)


class WallScan:
    def __init__(self, width, height, fov):
        self.width, self.height = width, height
        self.f = (width / 2) / math.tan(fov / 2)                 # focal length in pixels
        self.columns = np.arange(COLUMN_STEP // 2, width, COLUMN_STEP)

        # For every row and used column: where the ray through the BOTTOM EDGE of that pixel hits the
        # floor, in metres from the camera. (The wall foot is the bottom edge of the lowest wall pixel.)
        u = self.columns + 0.5 - width / 2                   # pixels to the right of the picture centre
        v = np.arange(height) + 1.0 - height / 2             # pixels below the picture centre (bottom edge)
        self.hits_floor = self.f * math.sin(CAM_PITCH) + v * math.cos(CAM_PITCH) > 0   # rows below the horizon
        x, y = self.to_floor(v[:, None], u[None, :])
        self.floor_x, self.floor_y = np.broadcast_to(x, y.shape), y      # both: rows x columns
        # direction of each column (used when no wall is seen in it)
        self.column_angle = np.arctan2(-u, self.f * math.cos(CAM_PITCH))

    def to_floor(self, v, u):
        """Floor point (forward, left) in metres from the camera, for the ray at v pixels below and
        u pixels right of the picture centre. The camera is tilted down by CAM_PITCH, so:
            the ray goes  ahead = f cos(pitch) - v sin(pitch),  down = f sin(pitch) + v cos(pitch),  left = -u
        and it reaches the floor after CAM_HEIGHT / down of its length."""
        ahead = self.f * math.cos(CAM_PITCH) - v * math.sin(CAM_PITCH)
        down = self.f * math.sin(CAM_PITCH) + v * math.cos(CAM_PITCH)
        scale = CAM_HEIGHT / np.where(down > 0, down, np.nan)      # NaN above the horizon (no floor there)
        return scale * ahead, scale * -u

    def floor_point(self, row, col):
        """(forward, left) in metres from the camera of the floor at the bottom edge of pixel (row, col).
        None if that is above the horizon (it can't show floor)."""
        x, y = self.to_floor(row + 1.0 - self.height / 2, col + 0.5 - self.width / 2)
        if math.isnan(x):
            return None
        return float(x), float(y)

    def scan(self, wall_mask):
        """wall_mask: True where the picture shows wall (height x width).
        Returns three arrays with one entry per used column:
            angle  direction in radians (0 = straight ahead, + = left), seen from the camera
            dist   metres from the camera to the wall foot (MAX_RANGE if no wall seen)
            hit    True where a wall was really seen closer than MAX_RANGE
        """
        # 1. remove tiny wrong specks: a real wall is always bigger than a few pixels
        clean = cv2.morphologyEx(wall_mask.astype(np.uint8), cv2.MORPH_OPEN, np.ones(SPECK, np.uint8))
        wall = clean[:, self.columns] > 0
        # 2. in each column, the lowest wall pixel is where the wall stands on the floor
        has_wall = wall.any(axis=0)
        row = self.height - 1 - np.argmax(wall[::-1], axis=0)     # lowest True row per column
        has_wall &= self.hits_floor[row]                           # (a wall foot is always below the horizon)
        # 3. that floor point in metres
        cols = np.arange(len(self.columns))
        x = self.floor_x[row, cols]
        y = self.floor_y[row, cols]
        dist = np.hypot(x, y)
        hit = has_wall & (dist <= MAX_RANGE)               # (NaN distances compare as False)
        angle = np.where(hit, np.arctan2(y, x), self.column_angle)
        dist = np.where(hit, dist, MAX_RANGE)
        return angle, dist, hit
