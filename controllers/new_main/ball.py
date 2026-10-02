"""Find the red target ball in the camera picture and estimate where it is.

The ball's colour and size define the task (a red ball of radius 5 cm), so using them is not
the same as being told the walls' colour. Only the camera picture is used."""

import math

import cv2
import numpy as np

BALL_RADIUS = 0.05     # m, the target ball in every maze world
MIN_PIXELS = 30        # smaller red blobs are ignored (noise)


def red_mask(img_bgr):
    """Pixels of the ball's deep red. The ball is pure red: hue 0-5 (or 170-180) and very saturated
    (saturation 175-240 on both its lit and its shaded side, brightness down to ~25 in shade); just above
    the floor its edge turns a little orange (hue 6-8) but stays saturated (>= 160).
    Reddish floors such as learn_02's parquet are browner (hue 6-8) and less saturated (< 155), so they
    are left out; otherwise, close up, the floor joins the ball into one big blob and the ball is lost."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    mask = (cv2.inRange(hsv, (0, 150, 25), (5, 255, 255)) | cv2.inRange(hsv, (170, 150, 25), (180, 255, 255)) |
            cv2.inRange(hsv, (6, 160, 25), (9, 255, 255)))     # the ball's lower edge drifts towards orange
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))   # join small gaps
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(mask, contours, -1, 255, cv2.FILLED)   # fill holes (shiny spots on the ball)
    return mask


def find_ball(img_bgr, fov, cam_pitch, cam_height):
    """Returns None, or a dict:
      bearing   direction of the ball centre, radians (0 = straight ahead, + = right, like the scan)
      dist      horizontal distance from the camera to the ball centre (m), from the lowest visible
                ball row (or from the ball's width when the two disagree); None if unknown
      cut       True if the ball touches the left or right picture edge
      pixels    size of the red blob
      mask      True where the ball is in the picture

    Red alone is not enough: some floors (e.g. learn_02's parquet) are red enough to pass the colour test.
    So a red blob only counts as the ball if it also LOOKS like the ball: it does not touch the bottom of
    the picture, it crosses the horizon row, it is round and well filled, and its width fits the distance
    its lowest row gives."""
    height, width = img_bgr.shape[:2]
    f = (width / 2) / math.tan(fov / 2)
    horizon = height / 2 - f * math.tan(cam_pitch)        # rows below this see the floor
    mask = red_mask(img_bgr)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    for k in sorted(range(1, count), key=lambda k: -stats[k][4]):     # biggest blob first
        x0, y0, w, h, area = (int(v) for v in stats[k])
        if area < MIN_PIXELS:
            break
        ball = _check_blob(x0, y0, w, h, area, width, height, f, horizon, cam_pitch, cam_height)
        if ball is not None:
            ball['mask'] = labels == k
            return ball
    return None


def _check_blob(x0, y0, w, h, area, width, height, f, horizon, cam_pitch, cam_height):
    """the ball dict if this red blob looks like the ball, else None"""
    bottom = y0 + h - 1
    if bottom >= height - 1:                               # touches the bottom of the picture: a floor patch
        return None
    if y0 > horizon + 2 or bottom < horizon - 2:           # the ball centre (5 cm up) is above the camera (2.8 cm),
        return None                                        # so the ball always crosses the horizon row
    cut = x0 <= 0 or x0 + w >= width
    top_cut = y0 <= 0
    if area / (w * h) < (0.4 if cut or top_cut else 0.5):  # a disc fills ~79% of its box; patches and streaks less
        return None
    if not cut and not top_cut and not 0.7 <= h / w <= 1.45:
        return None                                        # not round
    left = math.atan((x0 - width / 2) / f)
    right = math.atan((x0 + w - width / 2) / f)
    bearing = (left + right) / 2
    rise = BALL_RADIUS - cam_height                        # the ball centre is above the camera

    # distance from the ball's lowest visible row: the sight line that just grazes the bottom of the
    # ball dips below the horizon by asin(R / L) - atan(rise / D); look D up from that angle
    dip = cam_pitch + math.atan((bottom + 0.5 - height / 2) / f)
    dist = float(np.interp(-dip, -_DIPS, _DISTANCES))      # _DIPS falls as the distance grows
    # how wide should a ball at that distance and direction look?
    half = math.asin(min(BALL_RADIUS / math.hypot(dist, rise), 1.0))
    expected = f * (math.tan(min(abs(bearing) + half, 1.5)) - math.tan(abs(bearing) - half))
    ratio = w / expected
    if cut:
        if ratio > 1.3:                                    # a part of a ball can't be wider than the whole ball
            return None
    elif ratio < 0.65:                                     # much narrower than a ball there: not the ball
        return None
    elif ratio > 1.5:                                      # wider: the dark bottom of the ball was missed,
        half_angle = max((right - left) / 2, 1e-3)         # so trust the width instead
        dist = math.sqrt(max((BALL_RADIUS / math.sin(half_angle)) ** 2 - rise ** 2, 0.0))
    return dict(bearing=bearing, dist=dist, cut=bool(cut), pixels=area)


def _dip_angle(d, cam_height=0.0279):
    """angle below the horizon of the sight line grazing the bottom of a ball whose centre is d away"""
    rise = BALL_RADIUS - cam_height
    return np.arcsin(np.minimum(BALL_RADIUS / np.hypot(d, rise), 1.0)) - np.arctan(rise / d)


# start where the camera is outside the ball (hypot(d, rise) > R, d > ~4.5 cm): from there on the dip
# angle falls steadily as the distance grows, so the table can be read backwards with np.interp
_DISTANCES = np.linspace(0.046, 3.0, 3000)
_DIPS = _dip_angle(_DISTANCES)
