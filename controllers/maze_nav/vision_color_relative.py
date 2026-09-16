"""Baseline 2: same hue-band wall matching as vision_color.py, but with a
per-frame-relative saturation floor instead of a fixed MIN_SATURATION
constant. Everything else -- zone split, WALL_FRAC_THRESHOLD, the
debounce/hold state machine, the wall_left/wall_front_right gating
structure -- is unchanged from ColorWallDetector, so this isolates exactly
one variable: absolute vs. relative saturation exclusion.

Deliberately NOT inter-zone-relative (comparing one zone's density against
the others'): that formulation was tried and rejected once already -- it
collapses to false the moment a wall fills the whole frame, since every
zone converges to a similar value and nothing looks "relatively" different
from the rest. This stays per-frame and per-pixel instead: the cutoff is
relative to *this frame's own* candidate-wall-pixel population, not to
what any other zone is currently reading.
"""

import cv2
import numpy as np

from config import WALL_CONSECUTIVE_FRAMES, WALL_AHEAD_CONSECUTIVE_FRAMES, WALL_TURN_HOLD_FRAMES
from vision_color import _rgb_to_hue, bottom_img_right

WALL_FRAC_THRESHOLD = 0.45
HUE_TOLERANCE = 12

# Percentile of the *candidate* population's own saturation (hue-band pixels,
# regardless of saturation) used as this frame's floor -- low enough to only
# cut the least-saturated tail (presumed floor/noise) of that population,
# not so high it starts cutting genuine wall pixels too.
SATURATION_FLOOR_PERCENTILE = 25

# If a frame has too few hue-band pixels to make a percentile meaningful,
# fall back to this absolute floor (same constant as the absolute baseline).
MIN_CANDIDATE_PIXELS = 50
FALLBACK_MIN_SATURATION = 40


def _relative_color_mask(img_bgr, hue, tolerance=HUE_TOLERANCE,
                          percentile=SATURATION_FLOOR_PERCENTILE):
    """Pixels near `hue`, with a saturation floor derived from this frame's
    own hue-band candidates instead of a fixed constant. Returns
    (mask, sat_floor_used) -- the floor is exposed for logging/debugging."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    lo, hi = hue - tolerance, hue + tolerance

    if lo < 0:
        hue_mask = cv2.inRange(hsv, (0, 0, 0), (hi, 255, 255))
        hue_mask |= cv2.inRange(hsv, (180 + lo, 0, 0), (179, 255, 255))
    elif hi > 179:
        hue_mask = cv2.inRange(hsv, (lo, 0, 0), (179, 255, 255))
        hue_mask |= cv2.inRange(hsv, (0, 0, 0), (hi - 180, 255, 255))
    else:
        hue_mask = cv2.inRange(hsv, (lo, 0, 0), (hi, 255, 255))

    candidate_sats = hsv[:, :, 1][hue_mask > 0]
    if candidate_sats.size < MIN_CANDIDATE_PIXELS:
        sat_floor = FALLBACK_MIN_SATURATION
    else:
        sat_floor = float(np.percentile(candidate_sats, percentile))

    saturation = hsv[:, :, 1]
    mask = hue_mask & (saturation >= sat_floor).astype(np.uint8) * 255
    return mask, sat_floor


class RelativeColorWallDetector:
    """Baseline 2: ColorWallDetector with a per-frame-relative saturation
    floor. Same zone-fraction/debounce/hold structure and the same
    WALL_FRAC_THRESHOLD, so only the pixel-level saturation cutoff differs
    from the absolute baseline."""

    def __init__(self, wall_color_rgb, frac_threshold=WALL_FRAC_THRESHOLD):
        self.wall_hue = _rgb_to_hue(wall_color_rgb)
        self.frac_threshold = frac_threshold
        self._center_count = 0
        self._left_count = 0
        self._right_count = 0
        self._center_hold_remaining = 0
        self._left_hold_remaining = 0
        self._right_hold_remaining = 0

    def update(self, img_bgr):
        mask, sat_floor = _relative_color_mask(img_bgr, self.wall_hue)
        height, width = mask.shape

        left_zone = mask[:, 0:int(width * 0.33)]
        center_zone = mask[:, int(width * 0.33):int(width * 0.66)]
        right_zone = mask[:, int(width * 0.66):]

        left_frac = cv2.countNonZero(left_zone) / left_zone.size
        center_frac = cv2.countNonZero(center_zone) / center_zone.size
        right_frac = cv2.countNonZero(right_zone) / right_zone.size

        t = self.frac_threshold

        if self._center_hold_remaining > 0:
            self._center_hold_remaining -= 1
            wall_ahead = True
        elif center_frac > t:
            self._center_count += 1
            wall_ahead = self._center_count >= WALL_AHEAD_CONSECUTIVE_FRAMES
            if wall_ahead:
                self._center_hold_remaining = WALL_TURN_HOLD_FRAMES
        else:
            self._center_count = 0
            wall_ahead = False

        if self._left_hold_remaining > 0:
            self._left_hold_remaining -= 1
            wall_left = True
        elif left_frac > t and right_frac < t:
            self._left_count += 1
            wall_left = self._left_count >= WALL_CONSECUTIVE_FRAMES
            if wall_left:
                self._left_hold_remaining = WALL_TURN_HOLD_FRAMES
        else:
            self._left_count = 0
            wall_left = False

        if self._right_hold_remaining > 0:
            self._right_hold_remaining -= 1
            wall_front_right = True
        elif right_frac > t and left_frac < t:
            self._right_count += 1
            wall_front_right = self._right_count >= WALL_CONSECUTIVE_FRAMES
            if wall_front_right:
                self._right_hold_remaining = WALL_TURN_HOLD_FRAMES
        else:
            self._right_count = 0
            wall_front_right = False

        return {
            'wall_ahead': wall_ahead,
            'wall_left': wall_left,
            'wall_front_right': wall_front_right,
            'left_density': left_frac,
            'center_density': center_frac,
            'right_density': right_frac,
            'sat_floor': sat_floor,
            'edges': mask,
        }


def detect_walls_status_right_relative(img_bgr_right, wall_hue, split_ratio,
                                        frac_threshold=WALL_FRAC_THRESHOLD):
    """Right-camera equivalent of RelativeColorWallDetector."""
    img_bottom_right = bottom_img_right(img_bgr_right, split_ratio)
    mask, sat_floor = _relative_color_mask(img_bottom_right, wall_hue)
    wall_frac = cv2.countNonZero(mask) / mask.size

    return {
        'wall_right': wall_frac > frac_threshold,
        'mean_right': wall_frac,
        'sat_floor': sat_floor,
        'img_bottom_right': img_bottom_right,
        'edges': mask,
    }
