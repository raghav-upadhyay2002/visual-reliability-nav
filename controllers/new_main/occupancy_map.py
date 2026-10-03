"""Occupancy map: a grid of small squares around the start, each holding how sure
we are that it is floor (free) or wall. Built from the camera scan placed at the
robot's own dead-reckoning pose. Same frame as odometry.py: x forward at the start,
y to the left, heading counter-clockwise."""

import math

import numpy as np

CELL = 0.02          # m per square
SIZE = 8.0           # m, the map covers SIZE x SIZE with the start in the middle
WALL_RANGE = 0.35    # m, only beams that hit a wall this close mark a wall (accurate to ~1 cm)
FREE_RANGE = 1.50    # m, beams mark floor up to here at most (far floor counts less, see add_scan)
VIEW_RANGE = 1.50    # m, squares the camera looked at up to here count as 'seen' (the ball is found that far)
FREE_MARGIN = 0.03   # m, stop marking floor this short of a seen wall
CAM_FORWARD = 0.03   # m, camera sits this far in front of the robot centre
HIT, MISS = 0.85, -0.4   # how much one observation adds (wall) or removes (floor)
LIMIT = 4.0          # keep the numbers between -LIMIT and +LIMIT so the map can still change its mind


class OccupancyMap:
    def __init__(self):
        self.n = int(SIZE / CELL)
        self.logodds = np.zeros((self.n, self.n), np.float32)   # 0 = unknown, + = wall, - = floor
        self.seen = np.zeros((self.n, self.n), bool)              # the camera has looked at this square

    def cell(self, x, y):
        """map square (row, col) of a point; row grows with y, col grows with x"""
        return (np.floor(np.asarray(y) / CELL).astype(int) + self.n // 2,
                np.floor(np.asarray(x) / CELL).astype(int) + self.n // 2)

    def add_scan(self, x, y, heading, angle, dist, hit):
        """x, y, heading: robot pose; angle, dist, hit: from camera_scan (angle + = right)."""
        cam_x = x + CAM_FORWARD * math.cos(heading)
        cam_y = y + CAM_FORWARD * math.sin(heading)
        bearing = heading - angle                       # scan angles are + to the right

        # points every half square along each beam
        steps = np.arange(0, VIEW_RANGE, CELL / 2)
        along = steps[None, :] * np.ones((len(angle), 1))
        px = cam_x + along * np.cos(bearing)[:, None]
        py = cam_y + along * np.sin(bearing)[:, None]
        rows, cols = self.cell(px, py)
        inside = (rows >= 0) & (rows < self.n) & (cols >= 0) & (cols < self.n)

        # seen: everything the camera looked at, up to the wall it hit (or VIEW_RANGE). The ball would
        # have been spotted there, so exploration doesn't need to drive into it.
        view_len = np.where(hit, dist + CELL, VIEW_RANGE)
        look = inside & (along <= view_len[:, None])
        self.seen[rows[look], cols[look]] = True

        # floor: up to a little short of the wall (more margin far away, where the scan is less exact);
        # far floor counts less, so a close look can still overrule it
        free_len = np.where(hit, dist - FREE_MARGIN - 0.05 * np.maximum(dist - 0.35, 0), dist)
        free_len = np.clip(free_len, 0, FREE_RANGE)
        keep = inside & (along <= free_len[:, None])
        idx = rows[keep] * self.n + cols[keep]
        weight = np.minimum(1.0, 0.5 / np.maximum(along[keep], 1e-3))
        order = np.argsort(-weight)                     # each square once, with its largest weight
        idx, first = np.unique(idx[order], return_index=True)
        free_weight = dict(zip(idx.tolist(), weight[order][first].tolist()))

        # wall: the end point of every close hit
        near = hit & (dist <= WALL_RANGE)
        wr, wc = self.cell(cam_x + dist[near] * np.cos(bearing[near]), cam_y + dist[near] * np.sin(bearing[near]))
        ok = (wr >= 0) & (wr < self.n) & (wc >= 0) & (wc < self.n)
        walls = set((wr[ok] * self.n + wc[ok]).tolist())

        for k in walls:                                 # a square seen as wall this step is not floor
            free_weight.pop(k, None)
        if free_weight:
            k = np.array(list(free_weight.keys()))
            self.logodds.flat[k] += MISS * np.array(list(free_weight.values()), np.float32)
        if walls:
            self.logodds.flat[np.array(list(walls))] += HIT
        np.clip(self.logodds, -LIMIT, LIMIT, out=self.logodds)

    def clear_footprint(self, x, y, radius=0.045):
        """the robot is standing here, so these squares are floor (the camera can't see under itself)"""
        r0, c0 = self.cell(x, y)
        k = int(math.ceil(radius / CELL))
        rows, cols = np.mgrid[r0 - k:r0 + k + 1, c0 - k:c0 + k + 1]
        inside = (rows - r0) ** 2 + (cols - c0) ** 2 <= (radius / CELL) ** 2
        ok = inside & (rows >= 0) & (rows < self.n) & (cols >= 0) & (cols < self.n)
        self.logodds[rows[ok], cols[ok]] = -LIMIT

    def wall_points(self, threshold=1.0):
        """(x, y) centres of the squares the map believes are wall"""
        r, c = np.nonzero(self.logodds > threshold)
        return np.stack([(c - self.n // 2 + 0.5) * CELL, (r - self.n // 2 + 0.5) * CELL], axis=1)

    def known_area(self):
        """square metres the map has an opinion about (floor or wall)"""
        return float((np.abs(self.logodds) > 1.0).sum()) * CELL * CELL

    def draw_all(self, x, y, heading, path=None, scale=4, margin=0.3):
        """picture of everything the map knows (up = start direction, left = +y), robot as a red
        arrow, optional planned path in blue. scale = pixels per map square."""
        import cv2
        known = np.abs(self.logodds) > 1.0
        rx, ry = self.cell(x, y)
        rows, cols = np.nonzero(known)
        rows = np.append(rows, int(rx)); cols = np.append(cols, int(ry))
        m = int(margin / CELL)
        r0, r1 = max(rows.min() - m, 0), min(rows.max() + m, self.n - 1)
        c0, c1 = max(cols.min() - m, 0), min(cols.max() + m, self.n - 1)
        patch = self.logodds[r0:r1 + 1, c0:c1 + 1]
        grey = (128 - patch / LIMIT * 127).astype(np.uint8)
        img = np.ascontiguousarray(grey.T[::-1, ::-1])       # up = +x, left = +y
        img = cv2.resize(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)

        def px(px_x, px_y):                                  # metres -> picture pixel
            r, c = self.cell(px_x, px_y)
            return int((r1 - r + 0.5) * scale), int((c1 - c + 0.5) * scale)
        if path:
            pts = [px(*p) for p in path]
            for a, b in zip(pts, pts[1:]):
                cv2.line(img, a, b, (255, 120, 0), 2)
        tip_x, tip_y = x + 0.08 * math.cos(heading), y + 0.08 * math.sin(heading)
        cv2.arrowedLine(img, px(x, y), px(tip_x, tip_y), (0, 0, 255), 2, tipLength=0.4)
        return img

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
