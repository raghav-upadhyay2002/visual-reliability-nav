"""Occupancy map: a grid of small squares around the start, each holding how sure
we are that it is floor (free) or wall. Built from the camera scan placed at the
robot's own dead-reckoning pose. Same frame as odometry.py: x forward at the start,
y to the left, heading counter-clockwise."""

import math

import numpy as np

CELL = 0.02          # m per square
SIZE = 8.0           # m, the map covers SIZE x SIZE with the start in the middle
WALL_RANGE = 0.35    # m, only beams that hit a wall this close mark a wall (accurate to ~1 cm)
FREE_RANGE = 0.50    # m, beams mark floor up to here at most
FREE_MARGIN = 0.03   # m, stop marking floor this short of a seen wall
CAM_FORWARD = 0.03   # m, camera sits this far in front of the robot centre
HIT, MISS = 0.85, -0.4   # how much one observation adds (wall) or removes (floor)
LIMIT = 4.0          # keep the numbers between -LIMIT and +LIMIT so the map can still change its mind


class OccupancyMap:
    def __init__(self):
        self.n = int(SIZE / CELL)
        self.logodds = np.zeros((self.n, self.n), np.float32)   # 0 = unknown, + = wall, - = floor

    def cell(self, x, y):
        """map square (row, col) of a point; row grows with y, col grows with x"""
        return (np.floor(np.asarray(y) / CELL).astype(int) + self.n // 2,
                np.floor(np.asarray(x) / CELL).astype(int) + self.n // 2)

    def add_scan(self, x, y, heading, angle, dist, hit):
        """x, y, heading: robot pose; angle, dist, hit: from camera_scan (angle + = right)."""
        cam_x = x + CAM_FORWARD * math.cos(heading)
        cam_y = y + CAM_FORWARD * math.sin(heading)
        bearing = heading - angle                       # scan angles are + to the right

        # floor: points every half square along each beam, up to the free length
        free_len = np.where(hit, dist - FREE_MARGIN, dist)
        free_len = np.clip(free_len, 0, FREE_RANGE)
        steps = np.arange(0, FREE_RANGE, CELL / 2)
        along = steps[None, :] * np.ones((len(angle), 1))
        keep = along <= free_len[:, None]
        fx = cam_x + along * np.cos(bearing)[:, None]
        fy = cam_y + along * np.sin(bearing)[:, None]
        free = set(zip(*self.cell(fx[keep], fy[keep])))

        # wall: the end point of every close hit
        near = hit & (dist <= WALL_RANGE)
        wx = cam_x + dist[near] * np.cos(bearing[near])
        wy = cam_y + dist[near] * np.sin(bearing[near])
        walls = set(zip(*self.cell(wx, wy)))

        free -= walls                                   # a square seen as wall this step is not floor
        for squares, change in ((free, MISS), (walls, HIT)):
            if squares:
                r, c = np.array(list(squares)).T
                ok = (r >= 0) & (r < self.n) & (c >= 0) & (c < self.n)
                self.logodds[r[ok], c[ok]] += change
        np.clip(self.logodds, -LIMIT, LIMIT, out=self.logodds)

    def wall_points(self, threshold=1.0):
        """(x, y) centres of the squares the map believes are wall"""
        r, c = np.nonzero(self.logodds > threshold)
        return np.stack([(c - self.n // 2 + 0.5) * CELL, (r - self.n // 2 + 0.5) * CELL], axis=1)

    def known_area(self):
        """square metres the map has an opinion about (floor or wall)"""
        return float((np.abs(self.logodds) > 1.0).sum()) * CELL * CELL

    def draw(self, x, y, heading, view=2.0, size=400):
        """picture of the map around the robot (view x view metres): white floor,
        black wall, grey unknown, red arrow = robot. Up = robot's start direction."""
        import cv2
        half = int(view / CELL / 2)
        r0, c0 = self.cell(x, y)
        r0, c0 = int(r0), int(c0)
        rows = np.clip(np.arange(r0 - half, r0 + half), 0, self.n - 1)
        cols = np.clip(np.arange(c0 - half, c0 + half), 0, self.n - 1)
        patch = self.logodds[np.ix_(rows, cols)]
        grey = (128 - patch / LIMIT * 127).astype(np.uint8)
        img = np.ascontiguousarray(grey.T[::-1, ::-1])       # up = +x (start direction), left = +y
        img = cv2.resize(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), (size, size), interpolation=cv2.INTER_NEAREST)
        centre = (size // 2, size // 2)
        tip = (int(centre[0] - 20 * math.sin(heading)), int(centre[1] - 20 * math.cos(heading)))
        cv2.arrowedLine(img, centre, tip, (0, 0, 255), 2, tipLength=0.4)
        return img
