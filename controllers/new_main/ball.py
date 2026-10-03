"""Find the red target ball in the camera picture and measure where it is and how big it is.

Only the camera picture is used. The ball's colour (red) defines the task; its SIZE is not assumed:
the worlds use balls of radius 5 cm, 3.25 cm (the Webots default) and 3 cm, and a real ball will have
its own size. The size is measured from the picture, because the ball rests on the floor:

  * the outline of a ball seen by a camera is a circle; its angular radius a gives  R = L * sin(a)
    (L = distance camera -> ball centre)
  * the ball centre is R above the floor, the camera h = 2.79 cm above it, so the direction to the
    centre is tilted up by e with  R - h = L * sin(e)
  * together:  L = h / (sin(a) - sin(e))  and  R = L * sin(a)

That needs a clear view of most of the outline, so the robot measures R while the ball is in full
view (median of many pictures, see BallSize) and then, close up when the ball is cut off by the
picture edges, gets the distance from the lowest point of the outline and the measured R.

All angles use the true ray of each pixel (the camera is tilted down 0.3 rad), not the flat-picture
approximation.
"""

import math

import cv2
import numpy as np

DEFAULT_RADIUS = 0.04   # m, used only until the robot has measured the ball (between the 3 and 5 cm balls)
MIN_PIXELS = 12         # smaller red blobs are ignored
FULL_VIEW_POINTS = 10   # outline points needed to fit the circle


def pale_red_mask(img_bgr):
    """weaker red: the lit, shiny side of the ball in bright worlds is pale pink (saturation down to ~60).
    Only used to grow a ball blob upwards (see _grow_up), never to start one."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    return (cv2.inRange(hsv, (0, 60, 40), (5, 255, 255)) | cv2.inRange(hsv, (170, 60, 40), (180, 255, 255))) > 0


def _grow_up(blob, pale, steps):
    """add pale-red pixels touching the blob, but only in its upper half: light comes from above, so the
    pale shiny part of the ball is on top, while below the ball there may be a reddish floor"""
    cy = np.nonzero(blob)[0].mean()
    allowed = pale.copy()
    allowed[int(cy) + 1:, :] = False
    grown = blob.astype(np.uint8)
    for _ in range(steps):
        bigger = cv2.dilate(grown, np.ones((3, 3), np.uint8)) & (allowed | (grown > 0)).astype(np.uint8)
        if (bigger == grown).all():
            break
        grown = bigger
    return grown > 0


def rim_red_mask(img_bgr):
    """the ball's rim in dim light: a 1-2 pixel band where red blends into the background (saturation
    100-150, hue strictly red). Used to grow a ball blob by at most 2 pixels all round."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    return (cv2.inRange(hsv, (0, 100, 40), (5, 255, 255)) | cv2.inRange(hsv, (170, 100, 40), (180, 255, 255))) > 0


def _extend_down(blob, weak, max_rows):
    """the ball's lowest rows can be pale (bright light, saturation 120-150). Below each column of the blob,
    add the run of weak-red pixels if it is short (<= max_rows) and then stops: that is the pale bottom of
    the ball. A longer run is a reddish floor continuing below the ball, so nothing is added there."""
    H = blob.shape[0]
    out = blob.copy()
    cols = np.flatnonzero(blob.any(axis=0))
    bottoms = H - 1 - np.argmax(blob[::-1, cols], axis=0)
    for c, b in zip(cols, bottoms):
        run = 0
        while b + 1 + run < H and weak[b + 1 + run, c] and run <= max_rows:
            run += 1
        if 0 < run <= max_rows:
            out[b + 1:b + 1 + run, c] = True
    return out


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


class Camera:
    """Turns pixels into 3-D directions (x forward, y left, z up; camera at the origin, robot heading)."""

    def __init__(self, width, height, fov, pitch, cam_height):
        self.w, self.h = width, height
        self.f = (width / 2) / math.tan(fov / 2)
        self.cp, self.sp = math.cos(pitch), math.sin(pitch)
        self.cam_height = cam_height

    def rays(self, xs, ys):
        """unit direction of the pixel centres (xs, ys) -> array (n, 3)"""
        u = np.asarray(xs, float) + 0.5 - self.w / 2          # right
        v = np.asarray(ys, float) + 0.5 - self.h / 2          # down
        r = np.stack([self.f * self.cp - v * self.sp, -u, -self.f * self.sp - v * self.cp], axis=-1)
        return r / np.linalg.norm(r, axis=-1, keepdims=True)


def _elevation(r):
    return np.arcsin(np.clip(r[..., 2], -1, 1))


def _bearing(r):
    """+ = right, like the camera scan"""
    return np.arctan2(-r[..., 1], r[..., 0])


def _fit_cone(r):
    """least-squares cone through unit rays r: r . c = cos(a). Returns (c, a, residuals in rad)."""
    w, *_ = np.linalg.lstsq(r, np.ones(len(r)), rcond=None)
    norm = np.linalg.norm(w)
    if not np.isfinite(norm) or norm < 1.0:
        return None
    c, a = w / norm, math.acos(min(1.0, 1.0 / norm))
    res = np.arccos(np.clip(r @ c, -1, 1)) - a
    return c, a, res


def distance_from_lowest_point(e_low, radius, cam_height):
    """horizontal distance camera -> ball centre from the elevation of the lowest point of the ball's
    outline (e_low = elevation of centre - angular radius = asin((R-h)/L) - asin(R/L), rises with L)"""
    lo, hi = radius * 1.0005, 6.0
    f = lambda L: math.asin((radius - cam_height) / L) - math.asin(radius / L)
    if e_low <= f(lo):
        L = lo
    elif e_low >= f(hi):
        L = hi
    else:
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if f(mid) < e_low else (lo, mid)
        L = 0.5 * (lo + hi)
    return math.sqrt(max(L * L - (radius - cam_height) ** 2, 0.0))


def find_ball(img_bgr, fov, cam_pitch, cam_height, radius=None):
    """Returns None, or a dict:
      bearing     direction of the ball centre, radians (0 = straight ahead, + = right, like the scan)
      dist        horizontal distance camera -> ball centre (m)
      cut         True if the ball runs off the left, right or top of the picture
      pixels      size of the red blob
      radius_seen ball radius measured in THIS picture (m), or None if this view can't measure it
      method      'outline' (circle fit), 'lowest point' (close up / cut off) or 'blob size' (tiny, far)
      mask        True where the ball is in the picture
    radius: the ball radius measured so far (BallSize.value()); None -> DEFAULT_RADIUS.

    Red alone is not enough: some floors (e.g. learn_02's parquet) are red enough to pass the colour test.
    So a red blob only counts as the ball if it also LOOKS like a ball resting on the floor: it does not
    touch the bottom of the picture, it crosses the camera's horizon (a ball's centre is at least 1.5 cm
    up, so its outline always does), it is round and well filled, and its measured size is a ball's."""
    height, width = img_bgr.shape[:2]
    cam = Camera(width, height, fov, cam_pitch, cam_height)
    mask = red_mask(img_bgr)
    pale = rim = None
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    for k in sorted(range(1, count), key=lambda k: -stats[k][4]):     # biggest blob first
        x0, y0, w, h, area = (int(v) for v in stats[k])
        if area < MIN_PIXELS:
            break
        pale = pale_red_mask(img_bgr) if pale is None else pale
        blob = _grow_up(labels == k, pale, max(2, min(8, int(0.3 * math.sqrt(area / math.pi)))))
        rim = rim_red_mask(img_bgr) if rim is None else rim
        for _ in range(2):
            blob = blob | (cv2.dilate(blob.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & rim
        blob = _extend_down(blob, pale, max(3, int(0.2 * math.sqrt(blob.sum() / math.pi))))
        ys, xs = np.nonzero(blob)
        x0, y0, w, h, area = xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1, len(xs)
        ball = _check_blob(blob, x0, y0, w, h, area, cam, radius)
        if ball is not None:
            ball['mask'] = blob
            return ball
    return None


def _check_blob(blob, x0, y0, w, h, area, cam, known_radius):
    """the ball dict if this red blob looks like a ball, else None"""
    radius = known_radius or DEFAULT_RADIUS
    W, H, f = cam.w, cam.h, cam.f
    if y0 + h >= H:                                        # touches the bottom of the picture: a floor patch
        return None
    cut = x0 <= 0 or x0 + w >= W or y0 <= 0
    if area / (w * h) < (0.4 if cut else 0.5):            # a disc fills ~79% of its box; patches and streaks less
        return None
    contours, _ = cv2.findContours(blob.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pts = max(contours, key=len)[:, 0, :]
    rays_all = cam.rays(pts[:, 0], pts[:, 1])
    elev = _elevation(rays_all)
    if elev.min() > 0.012 or elev.max() < -0.012:          # the outline must cross the horizon
        return None
    inner = (pts[:, 0] > 0) & (pts[:, 0] < W - 1) & (pts[:, 1] > 0)   # outline points not on a picture edge
    # a ball's outline is convex: dents in the red blob are shiny (whitish) spots or shadows on the ball's
    # edge, not its true edge, so only outline points on the blob's convex hull are used for the fit
    hull = cv2.convexHull(pts.reshape(-1, 1, 2).astype(np.int32))
    on_hull = np.array([cv2.pointPolygonTest(hull, (float(x), float(y)), True) < 0.75 for x, y in pts])
    inner &= on_hull
    rays = rays_all[inner]
    cy, cx = np.mean(np.nonzero(blob), axis=1)
    low = rays_all[np.argmin(elev)]                        # lowest point of the outline

    if not cut and area < 40:
        # tiny and far: too few outline points to fit a circle; use the blob's size and roundness
        if not 0.6 <= h / w <= 1.7:
            return None
        a = math.atan((math.sqrt(area / math.pi) + 0.5) / f)
        c = cam.rays([cx], [cy])[0]
        dist = radius / math.sin(a) * math.cos(_elevation(c))
        return dict(bearing=float(_bearing(c)), dist=dist, cut=False, pixels=area, radius_seen=None,
                    method='blob size')

    fit = _fit_cone(rays) if len(rays) >= FULL_VIEW_POINTS else None
    if fit is not None:
        c, a, res = fit
        keep = np.abs(res) <= max(3 * np.median(np.abs(res)), 1.0 / f)
        if keep.sum() >= FULL_VIEW_POINTS and keep.sum() < len(res):
            fit = _fit_cone(rays[keep])
    if fit is None:
        return None
    c, a, res = fit
    a += 0.5 / f                                           # outline pixels sit half a pixel inside the edge
    rms_px = float(np.sqrt(np.mean(res ** 2)) * f)
    radius_px = a * f
    if not cut and rms_px > max(0.8, 0.08 * radius_px):   # not round
        return None

    # how much of the outline is visible (angle around the blob centre)?
    ang = np.sort(np.arctan2(pts[inner, 1] - cy, pts[inner, 0] - cx))
    gaps = np.diff(np.concatenate([ang, ang[:1] + 2 * np.pi]))
    coverage = 2 * np.pi - gaps.max()

    e_c = float(_elevation(c))
    radius_seen = None
    denom = math.sin(a) - math.sin(e_c)
    # the same measurement from a view cut off by the picture edge (close up, when that is the only view):
    # only a fallback, used until full views exist (median error -0.4% on 447 saved close-up frames)
    radius_cut = None
    if cut and coverage > 0.75 * np.pi and len(rays) >= 30 and denom > 0.004:
        radius_cut = cam.cam_height * math.sin(a) / denom
        if not 0.012 <= radius_cut <= 0.09:
            radius_cut = None
    if not cut and coverage > 1.5 * np.pi and denom > 0.004:
        L = cam.cam_height / denom
        radius_seen = L * math.sin(a)
        if not 0.012 <= radius_seen <= 0.09:               # not a ball-sized thing on the floor
            return None

    if not cut and coverage > 1.5 * np.pi:
        # full view: distance from the angular size and the radius (measured earlier, or in this picture)
        L = (known_radius or radius_seen or radius) / math.sin(a)
        dist = L * math.cos(e_c)
        method = 'outline'
    else:
        # cut off: distance from the lowest point of the outline (needs the radius, measured earlier). The
        # lowest point is straight below the ball centre; use the median bottom row of the blob's columns
        # around there (one stray column, e.g. a red floor tile touching the ball, can't move it)
        k = (c[0] * cam.cp - c[2] * cam.sp) / f
        col_c = W / 2 - 0.5 - c[1] / k if k > 0 else -1
        if 0 <= col_c < W:
            half = max(2, int(0.1 * w))
            cols = np.arange(max(int(col_c) - half, 0), min(int(col_c) + half + 1, W))
            cols = cols[blob[:, cols].any(axis=0)]
            if len(cols):
                bottoms = H - 1 - np.argmax(blob[::-1, cols], axis=0)
                low = cam.rays([col_c], [float(np.median(bottoms)) + 0.5])[0]   # lower edge of the bottom pixel
        dist = distance_from_lowest_point(float(_elevation(low)), radius, cam.cam_height)
        method = 'lowest point'
    bearing = float(_bearing(c)) if abs(float(_bearing(c))) < 1.2 else float(_bearing(cam.rays([cx], [cy])[0]))
    return dict(bearing=bearing, dist=float(dist), cut=bool(cut), pixels=area,
                radius_seen=None if radius_seen is None else float(radius_seen), method=method,
                radius_cut=None if radius_cut is None else float(radius_cut))


class BallSize:
    """The robot's running measurement of the ball radius: the median of the per-picture measurements
    taken while the ball was in full view and less than `near` metres away (closer = more precise).
    If the ball has only been seen cut off by the picture edge (e.g. it was first met close up, from the
    side), the median of the cut-off measurements is used until full views exist."""

    def __init__(self, near=0.8, keep=60):
        self.near, self.keep, self.values, self.cut_values = near, keep, [], []

    def add(self, ball):
        if ball is None:
            return
        if ball.get('radius_seen') is not None and ball['dist'] < self.near:
            self.values = (self.values + [ball['radius_seen']])[-self.keep:]
        elif ball.get('radius_cut') is not None and ball['dist'] >= 0.07:
            # (not from the very closest views: once the ball fills the picture the visible arc is short
            # and the measurement drifts, e.g. 5 -> 4 cm in learn_02 while parked at the ball)
            self.cut_values = (self.cut_values + [ball['radius_cut']])[-self.keep:]

    def value(self):
        """measured radius (m), or None until there are 5 measurements"""
        if len(self.values) >= 5:
            return float(np.median(self.values))
        if len(self.cut_values) >= 5:
            return float(np.median(self.cut_values))
        return None
