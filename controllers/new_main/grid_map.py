"""Top-down map of the maze, built from the camera scan placed at the odometry pose.

The map is a grid of 2 cm squares. Each square keeps a score:
    below 0  = probably floor,  above 0 = probably wall,  0 = unknown.
Every scan adds evidence (a wall seen there: score up, floor seen there: score down), so one wrong
picture cannot ruin the map and a wrong square fixes itself when the camera looks again.
It also remembers which squares the camera has LOOKED at ("seen"): the ball would have been spotted
there, so exploring does not need to drive into those places.
Same frame as odometry.py: x forward at the start, y left.
"""

import math

import cv2
import numpy as np

from wall_scan import CAM_FORWARD

CELL = 0.02          # m, size of one map square
SIZE = 12.0          # m, the map covers SIZE x SIZE with the start in the middle (mazes are at most ~5 m)
WALL_RANGE = 0.5     # m, only walls this close are drawn (farther ones are measured too roughly)
VIEW_RANGE = 1.2     # m, the camera "has seen" squares up to here (a ball would be noticed that far away)
WALL_GAP = 0.03      # m, floor is marked only up to this short of a seen wall
WALL_STEP = 0.9      # score added for "wall seen here"
FLOOR_STEP = -0.4    # score added for "floor seen here"
LIMIT = 4.0          # scores stay between -LIMIT and +LIMIT, so the map can always change its mind
WALL, FLOOR = 1.0, -0.5   # score above WALL = wall, below FLOOR = floor


class GridMap:
    def __init__(self):
        self.n = int(SIZE / CELL)
        self.score = np.zeros((self.n, self.n), np.float32)
        self.seen = np.zeros((self.n, self.n), bool)

    def cell(self, x, y):
        """(row, col) of the square under the point (x, y); works on single numbers and arrays."""
        row = np.floor(np.asarray(y) / CELL).astype(int) + self.n // 2
        col = np.floor(np.asarray(x) / CELL).astype(int) + self.n // 2
        return row, col

    def centre(self, row, col):
        """(x, y) of the middle of a square"""
        return (col - self.n // 2 + 0.5) * CELL, (row - self.n // 2 + 0.5) * CELL

    def add_scan(self, pose, angle, dist, hit):
        """pose: (x, y, heading) of the robot; angle, dist, hit: from WallScan.scan()."""
        x, y, heading = pose
        cam_x = x + CAM_FORWARD * math.cos(heading)
        cam_y = y + CAM_FORWARD * math.sin(heading)
        direction = heading + angle                                   # every beam's direction on the map
        along = np.arange(0, VIEW_RANGE, CELL / 2)                    # points every 1 cm along each beam
        px = cam_x + along[None, :] * np.cos(direction)[:, None]
        py = cam_y + along[None, :] * np.sin(direction)[:, None]
        rows, cols = self.cell(px, py)

        # seen: everything up to the wall the beam hit (or VIEW_RANGE)
        look = along[None, :] <= np.where(hit, dist, VIEW_RANGE)[:, None]
        self.seen[rows[look], cols[look]] = True

        # floor: up to a little before the wall. Each square counts once per scan.
        floor = along[None, :] <= np.where(hit, dist - WALL_GAP, dist)[:, None]
        floor_squares = set(zip(rows[floor].tolist(), cols[floor].tolist()))

        # wall: the end of every beam that hit a wall close by
        near = hit & (dist <= WALL_RANGE)
        wr, wc = self.cell(cam_x + dist[near] * np.cos(direction[near]), cam_y + dist[near] * np.sin(direction[near]))
        wall_squares = set(zip(wr.tolist(), wc.tolist()))

        floor_squares -= wall_squares
        if floor_squares:
            r, c = zip(*floor_squares)
            self.score[r, c] += FLOOR_STEP
        if wall_squares:
            r, c = zip(*wall_squares)
            self.score[r, c] += WALL_STEP
        np.clip(self.score, -LIMIT, LIMIT, out=self.score)

    def clear_under_robot(self, x, y, radius=0.06):
        """the robot is standing here, so it must be floor (the camera can't see under itself or just
        around itself: it looks at the floor from about 5 cm in front of the robot centre)"""
        row, col = self.cell(x, y)
        k = int(math.ceil(radius / CELL))
        rr, cc = np.mgrid[row - k:row + k + 1, col - k:col + k + 1]
        inside = (rr - row) ** 2 + (cc - col) ** 2 <= (radius / CELL) ** 2
        self.score[rr[inside], cc[inside]] = np.minimum(self.score[rr[inside], cc[inside]], FLOOR - 0.1)
        self.seen[rr[inside], cc[inside]] = True

    def weaken_walls(self, factor=0.3):
        """Used when exploring found nothing more: maybe a wrong 'wall' closes a passage, or hid the space
        behind it. Real walls come back as soon as the camera sees them again, wrong ones don't."""
        self.score[self.score > 0] *= factor
        self.seen &= self.score < FLOOR          # and look again at everything that is not clearly floor

    def picture(self, pose, path=None, ball=None, scale=2):
        """Image of the known part of the map: white floor, black wall, grey unknown,
        red arrow = robot, blue line = planned path, red dot = where the ball is believed to be.
        Up = the robot's start direction."""
        known = (np.abs(self.score) > 0.3) | self.seen
        rows, cols = np.nonzero(known)
        r_robot, c_robot = self.cell(pose[0], pose[1])
        rows, cols = np.append(rows, r_robot), np.append(cols, c_robot)
        m = 15
        r0, r1 = max(rows.min() - m, 0), min(rows.max() + m, self.n - 1)
        c0, c1 = max(cols.min() - m, 0), min(cols.max() + m, self.n - 1)
        grey = np.full((r1 - r0 + 1, c1 - c0 + 1), 128, np.uint8)
        patch = self.score[r0:r1 + 1, c0:c1 + 1]
        grey[self.seen[r0:r1 + 1, c0:c1 + 1]] = 200
        grey[patch < FLOOR] = 255
        grey[patch > WALL] = 0
        img = cv2.cvtColor(np.ascontiguousarray(grey[::-1, ::-1].T), cv2.COLOR_GRAY2BGR)   # up = +x, left = +y
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)

        def to_px(x, y):
            r, c = self.cell(x, y)
            return int((r1 - r + 0.5) * scale), int((c1 - c + 0.5) * scale)
        if path:
            pts = [to_px(*p) for p in path]
            for a, b in zip(pts, pts[1:]):
                cv2.line(img, a, b, (255, 120, 0), 1)
        if ball is not None:
            cv2.circle(img, to_px(*ball), 4, (0, 0, 255), -1)
        tip = (pose[0] + 0.08 * math.cos(pose[2]), pose[1] + 0.08 * math.sin(pose[2]))
        cv2.arrowedLine(img, to_px(pose[0], pose[1]), to_px(*tip), (0, 0, 255), 2, tipLength=0.4)
        return img
