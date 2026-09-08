"""Color-based wall detection: replaces vision.py's edge-density/brightness
detectors, which stopped working once every wall became a flat, unshaded
color. Keys off each maze's actual wall color (from customData) instead of
a fixed threshold, so it generalizes across mazes.
"""

import cv2
import numpy as np

from config import WALL_CONSECUTIVE_FRAMES, WALL_AHEAD_CONSECUTIVE_FRAMES, WALL_TURN_HOLD_FRAMES

WALL_FRAC_THRESHOLD = 0.45
HUE_TOLERANCE = 12
MIN_SATURATION = 40


def _rgb_to_hue(rgb):
    """Webots baseColor (r,g,b) floats in [0,1] -> OpenCV hue (0-179)."""
    r, g, b = rgb
    bgr = np.uint8([[[int(b * 255), int(g * 255), int(r * 255)]]])
    return int(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)[0][0][0])


def _color_mask(img_bgr, hue, tolerance=HUE_TOLERANCE, min_saturation=MIN_SATURATION):
    """Pixels near `hue` and reasonably saturated (excludes the floor).
    Handles hue wraparound near 0/179."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    lo, hi = hue - tolerance, hue + tolerance

    if lo < 0:
        mask = cv2.inRange(hsv, (0, min_saturation, 0), (hi, 255, 255))
        mask |= cv2.inRange(hsv, (180 + lo, min_saturation, 0), (179, 255, 255))
    elif hi > 179:
        mask = cv2.inRange(hsv, (lo, min_saturation, 0), (179, 255, 255))
        mask |= cv2.inRange(hsv, (0, min_saturation, 0), (hi - 180, 255, 255))
    else:
        mask = cv2.inRange(hsv, (lo, min_saturation, 0), (hi, 255, 255))
    return mask


class ColorWallDetector:
    """Estimate wall presence ahead/left/right from what fraction of each
    front-camera zone matches this maze's wall color."""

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
        mask = _color_mask(img_bgr, self.wall_hue)
        height, width = mask.shape

        left_zone = mask[:, 0:int(width * 0.33)]
        center_zone = mask[:, int(width * 0.33):int(width * 0.66)]
        right_zone = mask[:, int(width * 0.66):]

        left_frac = cv2.countNonZero(left_zone) / left_zone.size
        center_frac = cv2.countNonZero(center_zone) / center_zone.size
        right_frac = cv2.countNonZero(right_zone) / right_zone.size

        t = self.frac_threshold

        # "Ahead" is center-only -- gating on all three zones meant the
        # robot rarely triggered it and drove straight into walls.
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

        # Hold each flag True for WALL_TURN_HOLD_FRAMES once triggered, so a
        # single-frame turn can't immediately reset the debounce and snap
        # back to full speed.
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
            'edges': mask,
        }


def bottom_img_right(img_bgr_right, split_ratio):
    height, width = img_bgr_right.shape[:2]
    split_y = int(height * (1 - split_ratio))
    return img_bgr_right[split_y:, :]


def detect_walls_status_right_color(img_bgr_right, wall_hue, split_ratio, frac_threshold=WALL_FRAC_THRESHOLD):
    """Right-camera equivalent of ColorWallDetector: wall-color fraction of
    the bottom strip, instead of mean brightness."""
    img_bottom_right = bottom_img_right(img_bgr_right, split_ratio)
    mask = _color_mask(img_bottom_right, wall_hue)
    wall_frac = cv2.countNonZero(mask) / mask.size

    return {
        'wall_right': wall_frac > frac_threshold,
        'mean_right': wall_frac,
        'img_bottom_right': img_bottom_right,
        'edges': mask,
    }
