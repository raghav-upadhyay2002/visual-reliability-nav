"""Find the red target ball in the camera picture (colour check, no network).

The ball is the only strongly red thing in the mazes (walls are blue, green or purple). A pixel counts
as "ball red" if its colour (hue) is red and it is strongly coloured (saturation), not a pale or greyish
red. The biggest red blob is the ball.

Where is it? The ball rests on the floor, so the bottom of the red blob is (almost) where the ball
touches the floor, and WallScan.floor_point turns that pixel into metres.
"""

import math

import cv2
import numpy as np

from wall_scan import CAM_FORWARD

MIN_PIXELS = 10      # smaller red blobs are ignored (noise, or a ball too far away to trust)


def red_mask(picture_bgr):
    """True where a pixel is strong red"""
    hsv = cv2.cvtColor(picture_bgr, cv2.COLOR_BGR2HSV)
    # OpenCV hue runs 0..180, and red sits at both ends (0..10 and 170..180)
    mask = cv2.inRange(hsv, (0, 140, 30), (10, 255, 255)) | cv2.inRange(hsv, (170, 140, 30), (180, 255, 255))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0   # fill small gaps


def find_ball(picture_bgr, wall_scan):
    """None if no ball is in view, otherwise a dict:
        bearing   direction of the ball from the robot, radians (+ = left)
        dist      distance robot centre -> ball (m), roughly (to where the ball touches the floor)
        pixels    size of the red blob
        touching  True if the blob reaches the bottom of the picture (the ball is right in front)
        box       (x, y, w, h) of the blob in the picture
    """
    mask = red_mask(picture_bgr).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if count < 2:
        return None
    biggest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    x, y, w, h, pixels = (int(v) for v in stats[biggest])
    if pixels < MIN_PIXELS:
        return None
    height = picture_bgr.shape[0]
    bottom = y + h - 1
    centre_col = x + w / 2
    touching = bottom >= height - 1
    floor = wall_scan.floor_point(bottom, centre_col)
    if floor is None:            # bottom above the horizon: not something lying on the floor
        return None
    ahead = CAM_FORWARD + floor[0]           # from the robot centre
    left = floor[1]
    return dict(bearing=math.atan2(left, ahead), dist=math.hypot(ahead, left), pixels=pixels,
                touching=touching, box=(x, y, w, h))
