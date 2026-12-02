"""Path planning on the map: where to go next and how to get there without touching walls.

It works on coarser 4 cm planning squares. A square is "drivable" if it is known floor and the robot
centre would stay at least CLEARANCE away from every known wall. Paths are the cheapest way through
drivable squares (Dijkstra), where squares close to a wall, or close to space the camera has never looked
at (it may hide a wall, e.g. the far side of a wall piece), cost extra. So paths keep to the middle of
corridors and give unexplored corners a wide berth when there is room.

Two kinds of goals:
  * a frontier: a drivable square next to space the camera has never looked at (exploring)
  * a point, e.g. where the ball was seen
"""

import heapq
import math

import cv2
import numpy as np

from grid_map import CELL, FLOOR, WALL

PLAN_CELL = 0.04       # m, one planning square = 2 x 2 map squares
CLEARANCE = 0.06       # m, robot centre stays this far from walls (body radius 3.7 cm, collision line 4 cm,
                       #    the rest covers odometry drift and map errors)
TIGHT_CLEARANCE = 0.045 # m, used only when no path exists with CLEARANCE (narrow gaps); the robot then drives slowly
COMFORT = 0.10         # m, squares closer than this to a wall or to unseen space are allowed but cost extra
NEAR_WALL_COST = 3.0   # extra cost for one step through such a square
NEIGHBOURS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


class Planner:
    def __init__(self, grid_map):
        self.map = grid_map
        self.k = int(round(PLAN_CELL / CELL))             # map squares per planning square (2)
        self.n = grid_map.n // self.k

    def update(self, clearance=CLEARANCE):
        """Recompute the planning squares from the map. Call before planning.
        clearance: how far the robot centre must stay from walls (TIGHT_CLEARANCE for narrow gaps)."""
        k, n = self.k, self.n
        score = self.map.score[:n * k, :n * k]
        blocks = score.reshape(n, k, n, k)
        self.wall = (blocks > WALL).any(axis=(1, 3))
        self.floor = (blocks.mean(axis=(1, 3)) < FLOOR) & ~self.wall
        seen = self.map.seen[:n * k, :n * k]
        self.unseen = ~seen.reshape(n, k, n, k).any(axis=(1, 3)) & ~self.wall
        self.to_wall = self.distance_to(score > WALL)
        # space the camera has never looked at may hide a wall (e.g. the far side of a wall piece), so paths
        # also prefer to keep away from it. (Far away the camera beams spread apart and leave small gaps
        # between them; closing the "seen" picture fills those, so only real unexplored areas count.)
        seen_closed = cv2.morphologyEx(seen.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
        self.to_unseen = self.distance_to(~seen_closed & ~(score < FLOOR))
        self.drivable = self.floor & (self.to_wall >= clearance)
        self.frontier = self.drivable & (cv2.dilate(self.unseen.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)

    def distance_to(self, mask):
        """For each planning square: distance (m) from inside it to the nearest True map square of mask."""
        k, n = self.k, self.n
        distance = cv2.distanceTransform((~mask).astype(np.uint8), cv2.DIST_L2, 5) * CELL - CELL / 2
        return distance.reshape(n, k, n, k).min(axis=(1, 3))

    def uncomfortable(self):
        """squares close to a wall or to unseen space: allowed, but they cost extra"""
        return (self.to_wall < COMFORT) | (self.to_unseen < COMFORT)

    def square(self, x, y):
        row, col = self.map.cell(x, y)
        return int(row) // self.k, int(col) // self.k

    def point(self, square):
        """(x, y) in metres of the middle of a planning square"""
        half = self.n // 2
        return (square[1] - half + 0.5) * PLAN_CELL, (square[0] - half + 0.5) * PLAN_CELL

    def plan(self, x, y, is_goal, skip=()):
        """Cheapest path from the robot at (x, y) to the first square for which is_goal(square) is True.
        skip: squares that may not be a goal. Returns a list of (x, y) points, or None."""
        start = self.square(x, y)
        allowed = self.drivable.copy()
        r0, c0 = start                         # the robot may always leave the spot where it stands
        allowed[r0 - 1:r0 + 2, c0 - 1:c0 + 2] |= ~self.wall[r0 - 1:r0 + 2, c0 - 1:c0 + 2]
        uncomfortable = self.uncomfortable()
        cost = {start: 0.0}
        came_from = {start: None}
        todo = [(0.0, start)]
        goal = None
        while todo:
            c, sq = heapq.heappop(todo)
            if c > cost[sq]:
                continue                       # an older, more expensive entry
            if sq not in skip and is_goal(sq):
                goal = sq
                break
            for dr, dc in NEIGHBOURS:
                nxt = (sq[0] + dr, sq[1] + dc)
                if not (0 <= nxt[0] < self.n and 0 <= nxt[1] < self.n) or not allowed[nxt]:
                    continue
                step = math.hypot(dr, dc) + (NEAR_WALL_COST if uncomfortable[nxt] else 0.0)
                if c + step < cost.get(nxt, math.inf):
                    cost[nxt] = c + step
                    came_from[nxt] = sq
                    heapq.heappush(todo, (c + step, nxt))
        if goal is None:
            return None
        squares = []
        while goal is not None:
            squares.append(goal)
            goal = came_from[goal]
        squares.reverse()
        corners = [self.point(sq) for sq in self.straighten(squares, allowed)]
        # put points back every 2 cm between the corners, so the path follower always has a point ahead
        path = [corners[0]]
        for a, b in zip(corners, corners[1:]):
            pieces = max(1, int(math.dist(a, b) / 0.02))
            path += [(a[0] + (b[0] - a[0]) * t / pieces, a[1] + (b[1] - a[1]) * t / pieces) for t in range(1, pieces + 1)]
        return path

    def to_frontier(self, x, y, skip=(), min_distance=0.15):
        """path to the nearest frontier at least min_distance away"""
        start = self.square(x, y)
        far = min_distance / PLAN_CELL
        return self.plan(x, y, lambda sq: self.frontier[sq] and math.dist(sq, start) >= far, skip)

    def to_point(self, x, y, gx, gy, reach):
        """path to any drivable square within `reach` metres of the point (gx, gy)"""
        return self.plan(x, y, lambda sq: math.dist(self.point(sq), (gx, gy)) <= reach)

    def straighten(self, squares, allowed):
        """Dijkstra paths zig-zag (only 8 directions). Keep only the corners: jump straight to the
        farthest later square that can be reached in a straight line through comfortable squares."""
        comfortable = allowed & ~self.uncomfortable()
        out, i = [squares[0]], 0
        while i < len(squares) - 1:
            j = len(squares) - 1
            while j > i + 1 and not self.line_ok(squares[i], squares[j], comfortable):
                j -= 1
            out.append(squares[j])
            i = j
        return out

    @staticmethod
    def line_ok(a, b, ok):
        steps = int(2 * max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        rows = np.rint(np.linspace(a[0], b[0], steps + 1)).astype(int)
        cols = np.rint(np.linspace(a[1], b[1], steps + 1)).astype(int)
        return bool(ok[rows, cols].all())

    def line_clear(self, x0, y0, x1, y1):
        """True if no wall is closer than TIGHT_CLEARANCE to the straight line between two points.
        Used before driving straight at the ball."""
        a, b = self.square(x0, y0), self.square(x1, y1)
        return self.line_ok(a, b, self.to_wall >= TIGHT_CLEARANCE)
