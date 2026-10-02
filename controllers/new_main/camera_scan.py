"""Camera scan: turn a floor/wall picture into "how far is the wall" in each
direction, like a small laser scan. Needs only the camera's height, tilt and
field of view, so it works the same on any robot with one forward camera."""

import numpy as np

WALL = 1


def wall_floor_boundary(is_wall):
    """For each column of a True/False picture strip (True = wall): the row where the wall stands
    on the floor. It is the split that makes as many pixels as possible "wall above, floor below",
    so a few wrongly guessed pixels (e.g. a small "wall" blob on the floor near the bottom)
    cannot move it. Returns (row, wall_pixels_above): row is -1 when the column is best
    explained as all floor."""
    height, n = is_wall.shape
    wall = is_wall.astype(np.int32)
    wall_above = np.vstack([np.zeros((1, n), np.int32), np.cumsum(wall, axis=0)])           # [k] = wall in rows 0..k-1
    floor_below = np.vstack([np.cumsum((1 - wall)[::-1], axis=0)[::-1], np.zeros((1, n), np.int32)])  # [k] = floor in rows k..end
    score = wall_above + floor_below                                                       # k = rows counted as wall
    k = height - np.argmax(score[::-1], axis=0)        # last best split: on a tie, assume the wall is closer
    return k - 1, wall_above[k, np.arange(n)]


def camera_scan(wall_mask, cam_height, cam_pitch, fov, step=4, min_wall_pixels=4, max_range=1.5):
    """wall_mask: HxW array with WALL (1) where the picture shows wall.
    Looks at every `step`-th column and returns three arrays, one entry per column:
      angle: direction of that column, radians (0 = straight ahead, + = right)
      dist:  metres from the camera to where the wall meets the floor
             (max_range when the column shows no wall, or it is farther than that)
      hit:   True where a wall was actually seen within max_range
    """
    height, width = wall_mask.shape
    f = (width / 2) / np.tan(fov / 2)
    columns = np.arange(step // 2, width, step)

    is_wall = wall_mask[:, columns] == WALL
    lowest, wall_pixels = wall_floor_boundary(is_wall)
    seen = (lowest >= 0) & (wall_pixels >= min_wall_pixels)

    x = (columns + 0.5 - width / 2) / f
    y = (np.maximum(lowest, 0) + 0.5 - height / 2) / f
    down = np.sin(cam_pitch) + np.cos(cam_pitch) * y
    ahead = np.cos(cam_pitch) - np.sin(cam_pitch) * y

    on_floor = seen & (down > 0)
    scale = np.where(on_floor, cam_height / np.where(on_floor, down, 1.0), 0.0)
    forward = scale * ahead
    sideways = scale * x
    dist = np.hypot(forward, sideways)

    hit = on_floor & (dist <= max_range)
    angle = np.where(hit, np.arctan2(sideways, forward), np.arctan2(x, np.cos(cam_pitch)))
    dist = np.where(hit, dist, max_range)
    return angle, dist, hit


def draw_scan(angle, dist, hit, size=300, meters=0.8):
    """Top-down picture of the scan: camera at the bottom middle, looking up.
    Grey lines = directions, red dots = where a wall was seen."""
    import cv2
    img = np.full((size, size, 3), 255, np.uint8)
    px = size / meters                     # pixels per metre
    cx, cy = size // 2, size - 10
    for a, d, h in zip(angle, dist, hit):
        x = int(cx + d * np.sin(a) * px)
        y = int(cy - d * np.cos(a) * px)
        cv2.line(img, (cx, cy), (x, y), (220, 220, 220), 1)
        if h:
            cv2.circle(img, (x, y), 3, (0, 0, 220), -1)
    cv2.circle(img, (cx, cy), 5, (0, 0, 0), -1)
    return img
