"""Color-based wall detection: replaces vision.py's edge-density/brightness
detectors, which stopped working once every wall became a flat, unshaded
color. Keys off each maze's actual wall color (from customData) instead of
a fixed threshold, so it generalizes across mazes.
"""

import cv2
import numpy as np

import math

from config import (
    WALL_CONSECUTIVE_FRAMES, WALL_AHEAD_CONSECUTIVE_FRAMES, WALL_TURN_HOLD_FRAMES,
    CAMERA_HEIGHT_M, CAMERA_FORWARD_M, CAMERA_PITCH_RAD, CAMERA_HFOV_RAD,
    WALL_AHEAD_MIN_COLUMN_COVERAGE, CAMERA_RIGHT_HEIGHT_M, CAMERA_RIGHT_HFOV_RAD, CAMERA_RIGHT_OFFSET_M,
    RIGHT_WALL_MIN_COLUMN_COVERAGE, FRONT_RIGHT_MIN_COVERAGE,
)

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


def contact_row_fraction(distance_m, img_height, img_width):
    """Image row (as a fraction of image height, 0 = top) where the base of a
    wall `distance_m` ahead of the robot centre appears, from the fixed front
    camera geometry. Larger = lower in the image = closer. inf when the base
    is directly under the camera."""
    ahead = distance_m - CAMERA_FORWARD_M
    if ahead <= 0:
        return math.inf
    focal_px = (img_width / 2) / math.tan(CAMERA_HFOV_RAD / 2)
    angle_below_axis = math.atan(CAMERA_HEIGHT_M / ahead) - CAMERA_PITCH_RAD
    return (img_height / 2 + focal_px * math.tan(angle_below_axis)) / img_height


def right_contact_row_fraction(distance_m, img_height, img_width):
    """Row (fraction of image height) where the base of a wall `distance_m`
    (robot centre to wall surface) to the right appears in the level right camera."""
    lateral = distance_m - CAMERA_RIGHT_OFFSET_M
    if lateral <= 0:
        return math.inf
    focal_px = (img_width / 2) / math.tan(CAMERA_RIGHT_HFOV_RAD / 2)
    return (img_height / 2 + focal_px * CAMERA_RIGHT_HEIGHT_M / lateral) / img_height


def wall_contact_row(zone_mask, min_column_pixels=4):
    """(row fraction, column coverage): where the wall meets the floor in this
    strip -- the median, over columns that show wall, of the lowest wall pixel.
    Row fraction is None when no column shows wall."""
    height = zone_mask.shape[0]
    has_wall = np.count_nonzero(zone_mask, axis=0) >= min_column_pixels
    coverage = float(has_wall.mean())
    if not has_wall.any():
        return None, coverage
    lowest = height - 1 - np.argmax(zone_mask[::-1, has_wall] > 0, axis=0)
    return float(np.median(lowest)) / height, coverage


class ColorWallDetector:
    """Estimate wall presence ahead/left/right from what fraction of each
    front-camera zone matches this maze's wall color."""

    def __init__(self, wall_color_rgb, frac_threshold=WALL_FRAC_THRESHOLD, ahead_distance_m=None,
                 front_right_distance_m=None):
        self.wall_hue = _rgb_to_hue(wall_color_rgb)
        self.frac_threshold = frac_threshold
        # None keeps the old fill-fraction-only rule
        self.ahead_distance_m = ahead_distance_m
        self.front_right_distance_m = front_right_distance_m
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

        contact_row, coverage = wall_contact_row(center_zone)
        wall_close = False
        if self.ahead_distance_m is not None and contact_row is not None:
            trigger_row = contact_row_fraction(self.ahead_distance_m, height, width)
            wall_close = coverage >= WALL_AHEAD_MIN_COLUMN_COVERAGE and contact_row >= trigger_row
        # the fill fraction stays as a backstop for when the boundary is lost
        # (wall filling the whole strip, or the floor edge hidden)
        center_wall = wall_close or center_frac > t

        # A thin stub seen end-on fills only a few columns of the right third, so
        # the fill fraction misses it; its base row still shows how close it is.
        right_close = False
        if self.front_right_distance_m is not None:
            right_row, right_coverage = wall_contact_row(right_zone)
            if right_row is not None and right_coverage >= FRONT_RIGHT_MIN_COVERAGE:
                right_close = right_row >= contact_row_fraction(self.front_right_distance_m, height, width)

        # "Ahead" is center-only -- gating on all three zones meant the
        # robot rarely triggered it and drove straight into walls.
        if self._center_hold_remaining > 0:
            self._center_hold_remaining -= 1
            wall_ahead = True
        elif center_wall:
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
        elif (right_frac > t and left_frac < t) or right_close:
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
            'contact_row': '' if contact_row is None else contact_row,
            'edges': mask,
        }


def bottom_img_right(img_bgr_right, split_ratio):
    height, width = img_bgr_right.shape[:2]
    split_y = int(height * (1 - split_ratio))
    return img_bgr_right[split_y:, :]


def detect_walls_status_right_color(img_bgr_right, wall_hue, split_ratio, frac_threshold=WALL_FRAC_THRESHOLD,
                                    right_distance_m=None):
    """Right-camera equivalent of ColorWallDetector: wall-color fraction of
    the bottom strip, instead of mean brightness."""
    img_bottom_right = bottom_img_right(img_bgr_right, split_ratio)
    mask = _color_mask(img_bottom_right, wall_hue)
    wall_frac = cv2.countNonZero(mask) / mask.size

    # Where the wall meets the floor across the whole right image (level
    # camera, so a wall running alongside gives one row for every column).
    full_mask = _color_mask(img_bgr_right, wall_hue)
    contact_row, coverage = wall_contact_row(full_mask)

    wall_right = wall_frac > frac_threshold
    if right_distance_m is not None and contact_row is not None:
        height, width = full_mask.shape
        trigger = right_contact_row_fraction(right_distance_m, height, width)
        wall_right = wall_right or (coverage >= RIGHT_WALL_MIN_COLUMN_COVERAGE and contact_row >= trigger)

    return {
        'wall_right': wall_right,
        'mean_right': wall_frac,
        'contact_row_right': '' if contact_row is None else contact_row,
        'coverage_right': coverage,
        'img_bottom_right': img_bottom_right,
        'edges': mask,
    }
