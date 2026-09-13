"""Camera-frame -> navigation-signal detectors (target color, wall edges/brightness).

This is the edge-density/brightness approach; vision_color.py has the
color-based approach actually wired in.
"""

import cv2
import numpy as np

from config import (
    WALL_DENSITY_EPSILON,
    WALL_CONSECUTIVE_FRAMES,
    RIGHT_WALL_BRIGHTNESS_THRESHOLD,
)


def detect_target(img_bgr):
    """Find the red target. Returns (found, direction, pixel_count, mask)
    where direction is 'left'/'center'/'right' (None if not found) and
    pixel_count is the raw red-mask pixel count -- a continuous confidence
    signal, since 'found' is just pixel_count thresholded at 50."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)

    # Red wraps around hue 0/180, so two ranges are needed.
    lower_red1 = np.array([0, 120, 70])
    upper_red1 = np.array([7, 255, 255])
    lower_red2 = np.array([170, 120, 70])
    upper_red2 = np.array([180, 255, 255])

    mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
    mask = mask1 + mask2

    pixel_count = cv2.countNonZero(mask)

    if pixel_count > 50:
        ys, xs = np.where(mask > 0)
        cx = np.mean(xs)
        width = img_bgr.shape[1]

        if cx < width * 0.4:
            direction = 'left'
        elif cx > width * 0.6:
            direction = 'right'
        else:
            direction = 'center'

        return True, direction, pixel_count, mask
    else:
        return False, None, pixel_count, mask


def detect_edges(img_bgr):
    """Grayscale + blur + Canny -> binary edge map."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    return edges


class WallDetector:
    """Estimate wall presence ahead/left/right from front-camera edge
    density. Debounces over consecutive frames to filter single-frame noise."""

    def __init__(self):
        self._center_count = 0
        self._left_count = 0
        self._right_count = 0

    def update(self, img_bgr):
        edges = detect_edges(img_bgr)
        height, width = edges.shape

        left_zone = edges[:, 0:int(width * 0.33)]
        center_zone = edges[:, int(width * 0.33):int(width * 0.66)]
        right_zone = edges[:, int(width * 0.66):]

        # Inverted signal: a close wall is flat/low-texture (few edges);
        # open space keeps contrast (many edges).
        left_density = cv2.countNonZero(left_zone) / left_zone.size
        center_density = cv2.countNonZero(center_zone) / center_zone.size
        right_density = cv2.countNonZero(right_zone) / right_zone.size

        eps = WALL_DENSITY_EPSILON

        if left_density < eps and center_density < eps and right_density < eps:
            self._center_count += 1
        else:
            self._center_count = 0
        wall_ahead = self._center_count >= WALL_CONSECUTIVE_FRAMES

        if left_density < eps and right_density > eps:
            self._left_count += 1
        else:
            self._left_count = 0
        wall_left = self._left_count >= WALL_CONSECUTIVE_FRAMES

        if right_density < eps and left_density > eps:
            self._right_count += 1
        else:
            self._right_count = 0
        wall_front_right = self._right_count >= WALL_CONSECUTIVE_FRAMES

        return {
            'wall_ahead': wall_ahead,
            'wall_left': wall_left,
            'wall_front_right': wall_front_right,
            'left_density': left_density,
            'center_density': center_density,
            'right_density': right_density,
            'edges': edges,
        }


def bottom_img_right(img_bgr_right, split_ratio):
    """Crop the bottom strip of the right camera's frame (closest to the
    wall being followed)."""
    height, width = img_bgr_right.shape[:2]
    split_y = int(height * (1 - split_ratio))
    return img_bgr_right[split_y:, :]


def detect_walls_status_right(img_bgr_right, split_ratio):
    """Detect a wall on the right from how dark the bottom strip is."""
    img_bottom_right = bottom_img_right(img_bgr_right, split_ratio)
    gray_right = cv2.cvtColor(img_bottom_right, cv2.COLOR_BGR2GRAY)
    mean_right = np.mean(gray_right)

    wall_right = mean_right < RIGHT_WALL_BRIGHTNESS_THRESHOLD

    return {
        'wall_right': wall_right,
        'mean_right': mean_right,
        'img_bottom_right': img_bottom_right,
        'edges': gray_right,
    }
