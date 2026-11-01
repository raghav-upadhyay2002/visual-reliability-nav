"""Visual corruptions for the reliability experiments: make the camera picture worse on purpose.

The corruption is applied to the camera picture right after it is taken, before the wall network and
the ball check see it. The robot is NOT told which corruption is on (finding that out by itself is the
research question).

The corruptions and their 5 severity levels come from controllers/maze_nav/corruption.py (the same ones
as in the earlier maze_nav experiments), except reduced_fov:
    maze_nav's reduced_fov crops the middle and zooms it back up, which also makes walls look closer than
    they are (a calibration error). Here reduced_fov keeps only the middle strip of the picture, with the
    same pixel size, so it is a truly narrower camera: the picture is narrower (not zoomed, no black bars)
    and the distances in it stay correct. The navigator gives WallScan the narrower width and field of view
    (view_width / view_fov); everything that is the size of the full picture (e.g. the simulator's true wall
    mask) is cut to the same strip with visible_part().

Settings (environment variables):
    NAV_CORRUPTION  clean (default), low_illumination, motion_blur, defocus_blur, occlusion, noise,
                    brightness_contrast or reduced_fov
    NAV_SEVERITY    1..5 (default 1)
Random parts (noise, the occlusion patch position) are seeded from the run's world and start, so a run
can be repeated exactly.
"""

import math
import os
import sys
import zlib

import numpy as np

sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'maze_nav'))
import corruption as maze_nav_corruption     # noqa: E402  (controllers/maze_nav/corruption.py)

TYPES = ['low_illumination', 'motion_blur', 'defocus_blur', 'occlusion', 'noise', 'brightness_contrast', 'reduced_fov']
KEEP_WIDTH = {1: 0.85, 2: 0.7, 3: 0.55, 4: 0.4, 5: 0.25}   # reduced_fov: share of the picture width still visible


class CameraCorruption:
    def __init__(self, world, start):
        self.kind = os.environ.get('NAV_CORRUPTION', 'clean')
        self.severity = int(os.environ.get('NAV_SEVERITY', '1'))
        if self.kind != 'clean':
            if self.kind not in TYPES:
                raise ValueError(f'NAV_CORRUPTION must be clean or one of {TYPES}, not {self.kind!r}')
            if not 1 <= self.severity <= 5:
                raise ValueError(f'NAV_SEVERITY must be 1..5, not {self.severity}')
        seed = f'{world}_{start}'
        np.random.seed(zlib.crc32(f'{seed}_{self.kind}_{self.severity}'.encode()))   # noise repeats exactly
        self.occlusion_origin = maze_nav_corruption.random_occlusion_origin(seed)       # same patch place as maze_nav
        if self.kind != 'clean':
            print(f'camera corruption: {self.kind}, severity {self.severity}')

    def view_width(self, width):
        """how many picture columns the robot gets to see (all of them, except in reduced_fov)"""
        if self.kind != 'reduced_fov':
            return width
        return int(width * KEEP_WIDTH[self.severity]) // 4 * 4        # a multiple of 4: centred exactly

    def view_fov(self, width, fov):
        """horizontal field of view of the visible strip (same pixel size, so the focal length is unchanged)"""
        return 2 * math.atan(math.tan(fov / 2) * self.view_width(width) / width)

    def visible_part(self, array):
        """cut anything the size of the full picture (rows x columns, ...) to the visible strip"""
        width = array.shape[1]
        keep = self.view_width(width)
        left = (width - keep) // 2
        return array[:, left:left + keep]

    def apply(self, picture):
        """the picture as the robot gets to see it"""
        if self.kind == 'clean':
            return picture
        if self.kind == 'reduced_fov':
            return self.visible_part(picture).copy()
        return maze_nav_corruption.apply_corruption(picture, self.kind, self.severity, self.occlusion_origin)
