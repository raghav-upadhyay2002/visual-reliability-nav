"""Frontier exploration on the occupancy map: find the nearest edge between known
floor and unknown space that the robot can reach, and plan a path to it.
Works on coarser planning squares (4 cm) and keeps the robot centre away from walls."""

import heapq
import math

import cv2
import numpy as np

from occupancy_map import CELL

FAST_STEER = 0.3          # rad/s, largest left/right wheel difference while driving fast
PLAN_CELL = 0.04          # m, size of a planning square (2 x 2 map squares)
CLEARANCE = 0.06          # m, planned paths keep the robot centre this far from a wall (body radius 3.7 cm,
                          #    collision line 4 cm; the rest covers map and path-following errors)
COMFORT = 0.10            # m, squares closer than this to a wall are allowed but cost extra (paths stay central)
NEAR_WALL_COST = 4.0      # extra cost of one step through such a square
FLOOR, WALL = -0.3, 1.0   # map values: below FLOOR = floor (some evidence is enough: far floor is seen only briefly), above WALL = sure wall
STEPS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def planning_grid(occ):
    """floor, wall, unknown masks on the planning squares, where the robot may drive,
    and which drivable squares are uncomfortably close to a wall"""
    k = int(round(PLAN_CELL / CELL))
    n = occ.n // k
    blocks = occ.logodds[:n * k, :n * k].reshape(n, k, n, k)
    wall = (blocks > WALL).any(axis=(1, 3))
    floor = (blocks.mean(axis=(1, 3)) < FLOOR) & ~wall
    seen = occ.seen[:n * k, :n * k].reshape(n, k, n, k).any(axis=(1, 3))
    unknown = ~wall & ~floor & ~seen       # never looked at: worth exploring (seen-but-unsure is not)

    # true distance (m) from each map square to the nearest wall square, then the smallest one inside
    # each planning square: a planning square is drivable only if all of it keeps CLEARANCE from walls
    # (the old way grew walls by whole 4 cm planning squares, which rounded 4 and 5 cm alike to 4 cm)
    sure_wall = (occ.logodds[:n * k, :n * k] > WALL).astype(np.uint8)
    to_wall = cv2.distanceTransform(1 - sure_wall, cv2.DIST_L2, 5) * CELL
    to_wall = to_wall.reshape(n, k, n, k).min(axis=(1, 3)) - CELL / 2   # from the wall square's edge
    drivable = floor & (to_wall >= CLEARANCE)
    tight = to_wall < COMFORT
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
    cells = _smooth(cells, allowed & ~tight)
    half = n // 2
    return [((c - half + 0.5) * PLAN_CELL, (r - half + 0.5) * PLAN_CELL) for r, c in cells]


def _line_ok(a, b, ok):
    """True if every planning square on the straight line a -> b is ok"""
    steps = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
    rr = np.rint(np.linspace(a[0], b[0], steps + 1)).astype(int)
    cc = np.rint(np.linspace(a[1], b[1], steps + 1)).astype(int)
    return bool(ok[rr, cc].all())


def _smooth(cells, ok, reach=40):
    """Dijkstra on squares gives staircase paths (only 8 directions). Replace them by straight lines
    where the line stays on comfortable floor (ok), then put points back every square, so the robot
    can drive the long straight stretches fast instead of zig-zagging"""
    if len(cells) < 3:
        return cells
    out, i = [cells[0]], 0
    while i < len(cells) - 1:
        j = min(len(cells) - 1, i + reach)
        while j > i + 1 and not _line_ok(cells[i], cells[j], ok):
            j -= 1
        a, b = cells[i], cells[j]
        steps = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for t in range(1, steps + 1):
            out.append((a[0] + (b[0] - a[0]) * t / steps, a[1] + (b[1] - a[1]) * t / steps))
        i = j
    return out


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


def plan_to_best_frontier(occ, x, y, heading, min_distance=0.25, ignore=(), gain_radius=0.5, max_cost=6.0):
    """Like plan_to_frontier, but weighs every reachable frontier: how much never-seen space lies near it
    (gain) against how far it is to drive there and how much the robot must turn first. Picks the best
    gain per metre, so a frontier opening into a big unseen area wins over a tiny pocket next door."""
    k, n, floor, wall, unknown, drivable, tight = planning_grid(occ)
    frontier = drivable & (cv2.dilate(unknown.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    for cell in ignore:
        if 0 <= cell[0] < n and 0 <= cell[1] < n:
            frontier[cell] = False
    r = int(round(gain_radius / PLAN_CELL))
    gain = cv2.boxFilter(unknown.astype(np.float32), -1, (2 * r + 1, 2 * r + 1), normalize=False)
    row, col = occ.cell(x, y)
    start = (int(row) // k, int(col) // k)
    allowed = drivable.copy()
    r0, c0 = start
    near = (slice(max(r0 - 2, 0), r0 + 3), slice(max(c0 - 2, 0), c0 + 3))
    allowed[near] |= ~wall[near]
    cost, parent, heap = {start: 0.0}, {start: None}, [(0.0, start)]
    best, best_score = None, 0.0
    while heap:
        c, cell = heapq.heappop(heap)
        if c > cost[cell] or c * PLAN_CELL > max_cost:
            continue
        if frontier[cell] and math.dist(cell, start) * PLAN_CELL >= min_distance:
            # cost in metres, plus ~0.1 m per radian the robot must first turn
            half = n // 2
            gx, gy = (cell[1] - half + 0.5) * PLAN_CELL, (cell[0] - half + 0.5) * PLAN_CELL
            turn = abs(math.atan2(math.sin(math.atan2(gy - y, gx - x) - heading), math.cos(math.atan2(gy - y, gx - x) - heading)))
            score = gain[cell] / (c * PLAN_CELL + 0.1 * turn + 0.3)
            if score > best_score:
                best, best_score = cell, score
        for dr, dc in STEPS:
            nxt = (cell[0] + dr, cell[1] + dc)
            if 0 <= nxt[0] < n and 0 <= nxt[1] < n and allowed[nxt]:
                step_cost = math.hypot(dr, dc) + (NEAR_WALL_COST if tight[nxt] else 0.0)
                if c + step_cost < cost.get(nxt, float('inf')):
                    cost[nxt] = c + step_cost
                    parent[nxt] = cell
                    heapq.heappush(heap, (c + step_cost, nxt))
    if best is None:
        return None
    cells = []
    while best is not None:
        cells.append(best)
        best = parent[best]
    cells.reverse()
    cells = _smooth(cells, allowed & ~tight)
    half = n // 2
    return [((c - half + 0.5) * PLAN_CELL, (r - half + 0.5) * PLAN_CELL) for r, c in cells]


def is_frontier(occ, x, y, radius=1):
    """True if a planning square within `radius` squares of (x, y) is still a frontier (drivable, next to
    unknown space): a frontier goal stops being worth driving to once the camera has seen past it"""
    k, n, floor, wall, unknown, drivable, tight = planning_grid(occ)
    frontier = drivable & (cv2.dilate(unknown.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    row, col = occ.cell(x, y)
    r, c = int(row) // k, int(col) // k
    return bool(frontier[max(r - radius, 0):r + radius + 1, max(c - radius, 0):c + radius + 1].any())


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


def straight_ahead(path, x, y, heading, max_turn=0.25, look=0.30):
    """True if the path runs (nearly) straight ahead of the robot for at least `look` metres"""
    nearest = min(range(len(path)), key=lambda i: math.dist(path[i], (x, y)))
    for p in path[nearest:]:
        d = math.dist(p, (x, y))
        if d < 0.04:
            continue
        a = math.atan2(p[1] - y, p[0] - x) - heading
        if abs(math.atan2(math.sin(a), math.cos(a))) > max_turn:
            return False
        if d >= look:
            return True
    return False


def follow_path(path, x, y, heading, forward_speed, turn_speed, lookahead=0.12, fast_speed=None):
    """Wheel speeds (left, right) that drive along the path. None once the end is reached.
    fast_speed: used instead of forward_speed while the path runs straight ahead for 30+ cm."""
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
    steer = turn_speed * angle
    if fast_speed and abs(angle) < 0.2 and straight_ahead(path, x, y, heading, max_turn=0.2, look=0.25):
        # fast and nearly straight: only gentle steering. A big left/right wheel difference at high
        # speed makes the e-puck wobble (its true turning rate swings back and forth), which ruins the
        # dead reckoning; at 3 rad/s that does not happen
        forward_speed = fast_speed
        steer = max(-FAST_STEER, min(FAST_STEER, steer))
    return forward_speed - steer, forward_speed + steer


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
