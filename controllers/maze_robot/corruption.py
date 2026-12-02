"""Visual corruptions for the reliability experiments: make the camera picture worse on purpose.

The corruption is applied to the camera picture right after it is taken, before the wall network and the ball
check see it. The robot is NOT told which corruption is on (finding that out by itself is the research question).

Seven kinds, 5 severity levels each. reduced_fov is special: it keeps only the middle strip of the picture, with
the same pixel size, so it is a truly narrower camera (not zoomed, no black bars) and distances in it stay correct.
The navigator gives WallScan the narrower width and field of view (view_width / view_fov), and everything of the
size of the full picture (e.g. the simulator's true wall mask) is cut to the same strip with visible_part().

Settings (environment variables):
    NAV_CORRUPTION  clean (default), low_illumination, motion_blur, defocus_blur, occlusion, noise,
                    brightness_contrast or reduced_fov
    NAV_SEVERITY    1..5 (default 1)
Random parts (noise, the occlusion patch position) are seeded from the run's world and start, so a run can be
repeated exactly.
"""

import math
import os
import random
import zlib

import cv2
import numpy as np

TYPES = ['low_illumination', 'motion_blur', 'defocus_blur', 'occlusion', 'noise', 'brightness_contrast', 'reduced_fov']
KEEP_WIDTH = {1: 0.85, 2: 0.7, 3: 0.55, 4: 0.4, 5: 0.25}   # reduced_fov: share of the picture width still visible


# ---------- picture effects (one entry per severity 1..5) ----------
LOW_ILLUMINATION = {1: (0.8, 0.95, 3), 2: (0.6, 0.85, 6), 3: (0.45, 0.7, 10), 4: (0.3, 0.55, 16),
                    5: (0.15, 0.4, 24)}                                  # brightness factor, saturation factor, noise
BRIGHTNESS_CONTRAST = {1: (0.40, 1.15), 2: (0.34, 1.25), 3: (0.22, 1.35), 4: (0.195, 1.45),
                       5: (0.15, 1.55)}                                  # saturation factor, brightness factor
BLUR_SIZE = {1: 3, 2: 5, 3: 9, 4: 13, 5: 17}                             # kernel size of both blurs
OCCLUSION_SHARE = {1: 0.1, 2: 0.2, 3: 0.35, 4: 0.5, 5: 0.65}             # patch side as a share of the picture side
NOISE_STD = {1: 0.06, 2: 0.12, 3: 0.2, 4: 0.3, 5: 0.45}


def _scale_hsv(picture, saturation, value):
    hsv = cv2.cvtColor(picture, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= saturation
    hsv[:, :, 2] *= value
    return cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)


def _low_illumination(picture, severity, origin):
    """darker, less colourful, with sensor noise"""
    value, saturation, noise_std = LOW_ILLUMINATION[severity]
    out = _scale_hsv(picture, saturation, value).astype(np.float32)
    return np.clip(out + np.random.normal(0, noise_std, out.shape), 0, 255).astype(np.uint8)


def _brightness_contrast(picture, severity, origin):
    """overexposed, washed out"""
    saturation, value = BRIGHTNESS_CONTRAST[severity]
    return _scale_hsv(picture, saturation, value)


def _defocus_blur(picture, severity, origin):
    """out-of-focus lens (Gaussian blur)"""
    size = BLUR_SIZE[severity]
    return cv2.GaussianBlur(picture, (size, size), 0)


def _motion_blur(picture, severity, origin):
    """diagonal blur (a horizontal one could not blur the horizontal wall / floor edge)"""
    size = BLUR_SIZE[severity]
    return cv2.filter2D(picture, -1, np.eye(size, dtype=np.float32) / size)


def _occlusion(picture, severity, origin):
    """a black patch, like dirt on the lens; origin: (x, y) of its place as shares of the free room"""
    share = OCCLUSION_SHARE[severity]
    height, width = picture.shape[:2]
    patch_h, patch_w = int(height * share), int(width * share)
    max_y0, max_x0 = height - patch_h, width - patch_w
    y0 = int(origin[1] * max_y0) if max_y0 > 0 else 0
    x0 = int(origin[0] * max_x0) if max_x0 > 0 else 0
    out = picture.copy()
    out[y0:y0 + patch_h, x0:x0 + patch_w] = 0
    return out


def _noise(picture, severity, origin):
    """multiplicative (speckle) noise"""
    noise = np.random.normal(0, NOISE_STD[severity], picture.shape)
    return np.clip(picture.astype(np.float32) * (1 + noise), 0, 255).astype(np.uint8)


EFFECTS = {'low_illumination': _low_illumination, 'motion_blur': _motion_blur, 'defocus_blur': _defocus_blur,
           'occlusion': _occlusion, 'noise': _noise, 'brightness_contrast': _brightness_contrast}


def occlusion_origin(seed):
    """(x, y) shares for the occlusion patch, fixed for a run by its seed"""
    rng = random.Random(f"{seed}_occlusion_origin")
    return rng.random(), rng.random()


# ---------- in a run ----------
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
        self.occlusion_origin = occlusion_origin(seed)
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
        return EFFECTS[self.kind](picture, self.severity, self.occlusion_origin)
