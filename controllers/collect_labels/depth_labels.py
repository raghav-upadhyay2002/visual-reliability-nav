"""Depth image -> per-pixel floor/obstacle labels (pure numpy, no Webots).

Used only to build TRAINING LABELS for the segmentation model. Nothing here is
an input to the navigation method at test time.

Conventions (Webots R2022a and later, camera/range-finder device frame):
    x = viewing direction, y = left, z = up.
    Image column u grows to the right  (-> -y), row v grows downward (-> -z).
    fieldOfView is horizontal; pixels are square, so fy == fx.
    RangeFinder values are PLANAR depth: the x-coordinate of the hit point in
    the device frame, not the length of the ray.
"""

import numpy as np

FLOOR = 0
OBSTACLE = 1
IGNORE = 255  # no return (sky / beyond maxRange) or the robot's own body


def pixel_rays(width, height, fov):
    """(H, W, 3) rays in the device frame, scaled so the x-component is 1.
    Multiplying by a planar depth d gives the 3D point directly."""
    f = (width / 2.0) / np.tan(fov / 2.0)
    u = np.arange(width) + 0.5 - width / 2.0
    v = np.arange(height) + 0.5 - height / 2.0
    uu, vv = np.meshgrid(u, v)
    return np.stack([np.ones_like(uu), -uu / f, -vv / f], axis=-1)


def depth_to_points(depth, fov, R, t):
    """World-frame 3D point for every pixel. R is the device's 3x3 orientation
    (columns = device axes in world coordinates, i.e. Node.getOrientation()
    reshaped row-major to 3x3), t its world position (Node.getPosition())."""
    rays = pixel_rays(depth.shape[1], depth.shape[0], fov)
    local = rays * depth[..., None]
    return local @ np.asarray(R, dtype=np.float64).T + np.asarray(t, dtype=np.float64)


def depth_to_labels(depth, fov, max_range, R, t, floor_z=0.0, floor_tol=0.0003, min_valid=0.012):
    """Returns (labels uint8 HxW, height_above_floor float HxW with NaN where invalid).

    floor    : valid return whose world height is below floor_tol (0.3 mm).
               Keep this small: the camera is only ~2.8 cm above the floor, so
               a 1 cm tolerance would label the bottom 1 cm of every wall as
               floor and make walls look ~50% farther away than they are.
               Heights are computed in the world frame from the range finder's
               true pose, so robot tilt does not leak in; floor_z must be the
               real floor height (collect_labels.py calibrates it).
    obstacle : valid return at or above floor_tol (walls, props, the ball)
    ignore   : no return, beyond 0.999*max_range, or closer than min_valid
               (the latter catches the robot's own shell)
    """
    depth = np.asarray(depth, dtype=np.float64)
    valid = np.isfinite(depth) & (depth > min_valid) & (depth < 0.999 * max_range)
    pts = depth_to_points(np.where(valid, depth, 0.0), fov, R, t)
    height = pts[..., 2] - floor_z

    labels = np.full(depth.shape, IGNORE, dtype=np.uint8)
    labels[valid & (height < floor_tol)] = FLOOR
    labels[valid & (height >= floor_tol)] = OBSTACLE
    return labels, np.where(valid, height, np.nan)


def label_stats(labels, height):
    """Shares per class plus two sanity numbers: the median height of floor
    pixels (should be ~0) and the share of valid pixels more than 2 cm BELOW
    the floor (should be ~0; if not, the axis convention or floor_z is wrong)."""
    n = labels.size
    floor = labels == FLOOR
    valid = np.isfinite(height)
    return {
        'floor_share': float(floor.sum()) / n,
        'obstacle_share': float((labels == OBSTACLE).sum()) / n,
        'ignore_share': float((labels == IGNORE).sum()) / n,
        'floor_height_median_m': float(np.nanmedian(height[floor])) if floor.any() else float('nan'),
        'below_floor_share': float((height[valid] < -0.02).sum()) / max(int(valid.sum()), 1),
    }


def colorize(labels, bgr=None, alpha=0.45):
    """Preview image: floor green, obstacle red, ignore gray, optionally
    blended over the camera frame (BGR)."""
    lut = np.zeros((256, 3), dtype=np.uint8)
    lut[FLOOR] = (60, 180, 60)
    lut[OBSTACLE] = (40, 40, 220)
    lut[IGNORE] = (128, 128, 128)
    color = lut[labels]
    if bgr is None:
        return color
    return (alpha * color + (1 - alpha) * bgr).astype(np.uint8)
