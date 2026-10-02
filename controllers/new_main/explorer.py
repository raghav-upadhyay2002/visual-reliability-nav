"""Frontier exploration on the occupancy map: find the nearest edge between known
floor and unknown space that the robot can reach, and plan a path to it.
Works on coarser planning squares (4 cm) and keeps the robot centre away from walls."""

import heapq
import math

import cv2
import numpy as np

from occupancy_map import CELL

PLAN_CELL = 0.04          # m, size of a planning square (2 x 2 map squares)
CLEARANCE = 0.04          # m, robot centre never closer than this to a wall square (body radius 3.7 cm)
COMFORT = 0.08            # m, squares closer than this to a wall are allowed but cost extra (paths stay central)
NEAR_WALL_COST = 4.0      # extra cost of one step through such a square
FLOOR, WALL = -1.0, 1.0   # map values: below FLOOR = sure floor, above WALL = sure wall
STEPS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def planning_grid(occ):
    """floor, wall, unknown masks on the planning squares, where the robot may drive,
    and which drivable squares are uncomfortably close to a wall"""
    k = int(round(PLAN_CELL / CELL))
    n = occ.n // k
    blocks = occ.logodds[:n * k, :n * k].reshape(n, k, n, k)
    wall = (blocks > WALL).any(axis=(1, 3))
    floor = (blocks.mean(axis=(1, 3)) < FLOOR) & ~wall
    unknown = ~wall & ~floor

    def grow(mask, metres):
        r = int(round(metres / PLAN_CELL))
        disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        return cv2.dilate(mask.astype(np.uint8), disc) > 0
    drivable = floor & ~grow(wall, CLEARANCE)
    tight = grow(wall, COMFORT)
    return k, n, floor, wall, unknown, drivable, tight


def plan_cells_near(occ, x, y, radius=2):
    """planning squares within `radius` squares of a point (used to mark a visited frontier as done)"""
    k = int(round(PLAN_CELL / CELL))
    row, col = occ.cell(x, y)
    r, c = int(row) // k, int(col) // k
    return {(r + dr, c + dc) for dr in range(-radius, radius + 1) for dc in range(-radius, radius + 1)}


def _search(occ, x, y, is_goal):
    """Cheapest path (Dijkstra) from the robot to the first planning square for which
    is_goal(cell, distance_from_start_m) is True. A step costs its length, plus extra next to walls.
    Returns a path [(x, y), ...] in metres, or None."""
    k, n, floor, wall, unknown, drivable, tight = planning_grid(occ)
    row, col = occ.cell(x, y)
    start = (int(row) // k, int(col) // k)
    allowed = drivable.copy()
    r0, c0 = start                                   # the robot's own spot is free even if unseen or near a wall
    near = (slice(max(r0 - 2, 0), r0 + 3), slice(max(c0 - 2, 0), c0 + 3))
    allowed[near] |= ~wall[near]

    cost = {start: 0.0}
    parent = {start: None}
    heap = [(0.0, start)]
    goal = None
    while heap:
        c, cell = heapq.heappop(heap)
        if c > cost[cell]:
            continue
        if is_goal(cell, math.dist(cell, start) * PLAN_CELL):
            goal = cell
            break
        for dr, dc in STEPS:
            nxt = (cell[0] + dr, cell[1] + dc)
            if 0 <= nxt[0] < n and 0 <= nxt[1] < n and allowed[nxt]:
                step_cost = math.hypot(dr, dc) + (NEAR_WALL_COST if tight[nxt] else 0.0)
                if c + step_cost < cost.get(nxt, float('inf')):
                    cost[nxt] = c + step_cost
                    parent[nxt] = cell
                    heapq.heappush(heap, (c + step_cost, nxt))
    if goal is None:
        return None
    cells = []
    while goal is not None:
        cells.append(goal)
        goal = parent[goal]
    cells.reverse()
    half = n // 2
    return [((c - half + 0.5) * PLAN_CELL, (r - half + 0.5) * PLAN_CELL) for r, c in cells]


def plan_to_frontier(occ, x, y, min_distance=0.25, ignore=()):
    """Path [(x, y), ...] in metres from the robot to the cheapest reachable frontier
    (a drivable square next to unknown space) at least min_distance away. None if there is none.
    ignore: planning squares (row, col) that must not be used as a goal (frontiers already visited)."""
    k, n, floor, wall, unknown, drivable, tight = planning_grid(occ)
    frontier = drivable & (cv2.dilate(unknown.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    for cell in ignore:
        if 0 <= cell[0] < n and 0 <= cell[1] < n:
            frontier[cell] = False
    return _search(occ, x, y, lambda cell, dist: frontier[cell] and dist >= min_distance)


def plan_to_point(occ, x, y, gx, gy, reach=0.10):
    """Path from the robot to any drivable square within `reach` metres of the point (gx, gy),
    e.g. the ball. None if no such square can be reached."""
    k = int(round(PLAN_CELL / CELL))
    n = occ.n // k
    half = n // 2
    def close(cell, dist):
        cx, cy = (cell[1] - half + 0.5) * PLAN_CELL, (cell[0] - half + 0.5) * PLAN_CELL
        return math.hypot(cx - gx, cy - gy) <= reach
    return _search(occ, x, y, close)


def follow_path(path, x, y, heading, forward_speed, turn_speed, lookahead=0.12):
    """Wheel speeds (left, right) that drive along the path. None once the end is reached."""
    if math.dist(path[-1], (x, y)) < 0.05:
        return None
    nearest = min(range(len(path)), key=lambda i: math.dist(path[i], (x, y)))
    target = path[-1]
    for p in path[nearest:]:
        if math.dist(p, (x, y)) >= lookahead:
            target = p
            break
    angle = math.atan2(target[1] - y, target[0] - x) - heading
    angle = math.atan2(math.sin(angle), math.cos(angle))     # -180..180 deg, + = target on the left
    if abs(angle) > 0.6:                                      # far off: turn on the spot first
        side = 1 if angle > 0 else -1
        return -side * turn_speed, side * turn_speed
    return forward_speed - turn_speed * angle, forward_speed + turn_speed * angle


def draw_path(img, path, x, y, view=2.0):
    """Draw the path (blue) and its goal (green) on a picture made by OccupancyMap.draw()."""
    size = img.shape[0]
    scale = size / view
    pts = [(int(size / 2 - (py - y) * scale), int(size / 2 - (px - x) * scale)) for px, py in path]
    for a, b in zip(pts, pts[1:]):
        cv2.line(img, a, b, (255, 120, 0), 2)
    cv2.circle(img, pts[-1], 6, (0, 180, 0), -1)
    return img


def line_is_clear(occ, x0, y0, x1, y1, end_gap=0.0, clearance=0.045, threshold=1.0):
    """True if no map square that is surely wall (log-odds > threshold) lies within `clearance` of the
    straight line from (x0, y0) towards (x1, y1), stopping `end_gap` before (x1, y1)."""
    length = math.hypot(x1 - x0, y1 - y0)
    if length <= end_gap:
        return True
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    ex, ey = x0 + ux * (length - end_gap), y0 + uy * (length - end_gap)
    r0, c0 = occ.cell(min(x0, ex) - clearance, min(y0, ey) - clearance)
    r1, c1 = occ.cell(max(x0, ex) + clearance, max(y0, ey) + clearance)
    r0, c0, r1, c1 = max(r0, 0), max(c0, 0), min(r1 + 1, occ.n), min(c1 + 1, occ.n)
    rows, cols = np.nonzero(occ.logodds[r0:r1, c0:c1] > threshold)
    if len(rows) == 0:
        return True
    wx = (cols + c0 - occ.n // 2 + 0.5) * CELL
    wy = (rows + r0 - occ.n // 2 + 0.5) * CELL
    t = np.clip((wx - x0) * ux + (wy - y0) * uy, 0.0, length - end_gap)
    gap = np.hypot(wx - (x0 + t * ux), wy - (y0 + t * uy))
    return bool(gap.min() >= clearance)
