"""Visual corruptions for the reliability experiments: make the camera picture worse on purpose.

The corruption is applied to the camera picture right after it is taken, before the wall network and
the ball check see it. The robot is NOT told which corruption is on (finding that out by itself is the
research question).

The corruptions and their 5 severity levels come from controllers/maze_nav/corruption.py (the same ones
as in the earlier maze_nav experiments), except reduced_fov:
    maze_nav's reduced_fov crops the middle and zooms it back up, which also makes walls look closer than
    they are (a calibration error). Here reduced_fov blacks out the left and right sides instead: a
    truly narrower view, with the distances in the remaining part still correct.

Settings (environment variables):
    NAV_CORRUPTION  clean (default), low_illumination, motion_blur, defocus_blur, occlusion, noise,
                    brightness_contrast or reduced_fov
    NAV_SEVERITY    1..5 (default 1)
Random parts (noise, the occlusion patch position) are seeded from the run's world and start, so a run
can be repeated exactly.
"""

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

    def apply(self, picture):
        """the picture as the robot gets to see it"""
        if self.kind == 'clean':
            return picture
        if self.kind == 'reduced_fov':
            width = picture.shape[1]
            keep = int(width * KEEP_WIDTH[self.severity])
            left = (width - keep) // 2
            out = picture.copy()
            out[:, :left] = 0
            out[:, left + keep:] = 0
            return out
        return maze_nav_corruption.apply_corruption(picture, self.kind, self.severity, self.occlusion_origin)
