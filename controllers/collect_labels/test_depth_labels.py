"""Synthetic check of depth_labels.py, no Webots needed.

Ray-casts a flat floor plus one wall straight ahead of the robot, using the
front camera's real mounting (0.03 m forward, 0.028 m up, pitched down 0.3 rad,
fov 1.4, 256x192), then checks that:
  1. labels match the true nearest surface for every pixel, and
  2. the wall-base row in the labels is within 1 px of the truth, and the truth
     is within 1.5 px of maze_nav's own contact_row_fraction() geometry, so
     labels and controller agree on where a wall at a given distance appears.
Run:  python controllers/collect_labels/test_depth_labels.py
"""

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'maze_nav'))
from depth_labels import FLOOR, OBSTACLE, IGNORE, depth_to_labels, pixel_rays, label_stats  # noqa: E402

W, H, FOV = 256, 192, 1.4
CAM_MOUNT = np.array([0.03, 0.0, 0.028])
PITCH = 0.3
WALL_HEIGHT = 0.3
MAX_RANGE = 5.0


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def render(robot_xy, heading, wall_dist, floor_z=0.0):
    """Planar depth + true labels for a wall perpendicular to the heading,
    wall_dist ahead of the robot centre."""
    R = rz(heading) @ ry(PITCH)
    t = np.array([robot_xy[0], robot_xy[1], floor_z]) + rz(heading) @ CAM_MOUNT
    dirs = pixel_rays(W, H, FOV) @ R.T                       # x-component 1 in device frame
    n = np.array([math.cos(heading), math.sin(heading), 0.0])
    c = n @ np.array([robot_xy[0], robot_xy[1], 0.0]) + wall_dist

    with np.errstate(divide='ignore', invalid='ignore'):
        t_floor = np.where(dirs[..., 2] < 0, (floor_z - t[2]) / dirs[..., 2], np.inf)
        nd = dirs @ n
        t_wall = np.where(nd > 0, (c - n @ t) / nd, np.inf)
    z_wall = t[2] + t_wall * dirs[..., 2]
    t_wall = np.where((z_wall >= floor_z) & (z_wall <= floor_z + WALL_HEIGHT), t_wall, np.inf)

    depth = np.minimum(t_floor, t_wall)
    truth = np.full((H, W), IGNORE, np.uint8)
    truth[(t_floor <= t_wall) & np.isfinite(t_floor)] = FLOOR
    truth[(t_wall < t_floor) & np.isfinite(t_wall)] = OBSTACLE
    truth[depth >= 0.999 * MAX_RANGE] = IGNORE
    depth = np.where(depth >= MAX_RANGE, np.inf, depth).astype(np.float32)  # like a range finder
    return depth, truth, R, t


def contact_row_fraction(distance_m):
    """Copy of maze_nav/vision_color.py: row fraction of a wall base distance_m ahead."""
    ahead = distance_m - 0.03
    focal_px = (W / 2) / math.tan(FOV / 2)
    angle_below_axis = math.atan(0.028 / ahead) - PITCH
    return (H / 2 + focal_px * math.tan(angle_below_axis)) / H


def lowest_obstacle_row(labels):
    """Median over columns of the lowest obstacle pixel, in pixels."""
    cols = (labels == OBSTACLE).any(axis=0)
    lowest = H - 1 - np.argmax((labels == OBSTACLE)[::-1, cols], axis=0)
    return float(np.median(lowest))


def main():
    ok = True
    for heading in (0.0, 1.1, -2.4):
        for floor_z in (0.0, 0.0243):
            for wall_dist in (0.06, 0.10, 0.15, 0.25, 0.5):
                depth, truth, R, t = render((-0.7, -0.4), heading, wall_dist, floor_z)
                labels, height = depth_to_labels(depth, FOV, MAX_RANGE, R, t, floor_z=floor_z)
                mism = int((labels != truth).sum())
                stats = label_stats(labels, height)
                row_lab = lowest_obstacle_row(labels)
                row_true = lowest_obstacle_row(truth)
                row_ctrl = contact_row_fraction(wall_dist) * H
                print(f"heading={heading:+.1f} floor_z={floor_z:.4f} wall={wall_dist:.2f} m | "
                      f"mismatched px={mism:4d} | wall-base row: labels {row_lab:.0f}, truth {row_true:.0f}, "
                      f"controller geometry {row_ctrl:.1f} | floor below -2cm share {stats['below_floor_share']:.3f}")
                if (mism > W or abs(row_lab - row_true) > 1 or abs(row_true - row_ctrl) > 1.5
                        or stats['below_floor_share'] > 0):
                    ok = False
    print('PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
