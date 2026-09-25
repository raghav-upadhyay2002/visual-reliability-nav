"""Routes from the actual wall shapes (rotated stubs, chamfers, pillars and
shifted walls included), not from the "wall_{c}_{r}_{e|s}" names that
maze_graph.parse_walls reads -- those miss any wall a build replaced with an
off-grid piece (train_09, 12, 14, test_01, 03, 05).

The world is rasterised at 1 cm; every pixel closer than CLEARANCE_M to a wall
surface (or the arena rim) is blocked, so routes are the ones a robot that obeys
the controller's collision rule could actually drive. Shortest paths use
Dijkstra over a 16-neighbour pixel graph (length error about 1%).
"""

import functools
import re
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from maze_graph import read_grid_meta

RESOLUTION_M = 0.01
# Keep equal to the controller's collision clearance (config.COLLISION_CLEARANCE_M).
CLEARANCE_M = 0.04

_WALL_BOX_RE = re.compile(
    r'Wall \{\s*translation\s+(\S+)\s+(\S+)\s+\S+\s*'
    r'rotation\s+\S+\s+\S+\s+(\S+)\s+(\S+)\s*'
    r'name\s+"[^"]+"\s*'
    r'size\s+(\S+)\s+(\S+)\s+\S+'
)


def parse_wall_boxes(wbt_text):
    """[(x, y, half_x, half_y, angle_rad)] for every Wall node in the world."""
    boxes = []
    for tx, ty, az, angle, sx, sy in _WALL_BOX_RE.findall(wbt_text):
        angle = float(angle) if float(az) >= 0 else -float(angle)
        boxes.append((float(tx), float(ty), float(sx) / 2, float(sy) / 2, angle))
    if len(boxes) != wbt_text.count('Wall {'):
        raise ValueError(f"parsed {len(boxes)} of {wbt_text.count('Wall {')} Wall nodes")
    return boxes


class RouteField:
    def __init__(self, wbt_path):
        text = Path(wbt_path).read_text(encoding='utf-8')
        meta = read_grid_meta(text)
        if meta is None:
            raise ValueError(f"{wbt_path} has no grid metadata")
        self.n, self.cell = meta
        self.size = self.n * self.cell
        self.boxes = parse_wall_boxes(text)
        self.res = RESOLUTION_M
        self.dim = int(round(self.size / self.res))
        centres = -self.size + (np.arange(self.dim) + 0.5) * self.res
        px, py = np.meshgrid(centres, centres)  # indexed [iy, ix]
        clearance = np.minimum.reduce([px + self.size, -px, py + self.size, -py])
        for wx, wy, hx, hy, angle in self.boxes:
            ox, oy = px - wx, py - wy
            cos_a, sin_a = np.cos(-angle), np.sin(-angle)
            lx, ly = ox * cos_a - oy * sin_a, ox * sin_a + oy * cos_a
            d = np.hypot(np.maximum(np.abs(lx) - hx, 0), np.maximum(np.abs(ly) - hy, 0))
            clearance = np.minimum(clearance, d)
        self.free = clearance >= CLEARANCE_M
        self._graph = None

    def to_pixel(self, x, y):
        ix = np.clip(np.floor((np.asarray(x) + self.size) / self.res).astype(int), 0, self.dim - 1)
        iy = np.clip(np.floor((np.asarray(y) + self.size) / self.res).astype(int), 0, self.dim - 1)
        return ix, iy

    def _build_graph(self):
        idx = np.arange(self.dim * self.dim).reshape(self.dim, self.dim)
        rows, cols, weights = [], [], []
        offsets = [(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3)
                   if (dx, dy) != (0, 0) and np.gcd(abs(dx), abs(dy)) == 1]
        for dx, dy in offsets:
            ys0, ys1 = max(0, -dy), self.dim - max(0, dy)
            xs0, xs1 = max(0, -dx), self.dim - max(0, dx)
            ok = self.free[ys0:ys1, xs0:xs1] & self.free[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
            rows.append(idx[ys0:ys1, xs0:xs1][ok])
            cols.append(idx[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx][ok])
            weights.append(np.full(int(ok.sum()), np.hypot(dx, dy) * self.res))
        rows, cols, weights = np.concatenate(rows), np.concatenate(cols), np.concatenate(weights)
        self._graph = coo_matrix((weights, (rows, cols)), shape=(self.dim ** 2,) * 2).tocsr()

    def _nearest_free(self, ix, iy, radius=6):
        if self.free[iy, ix]:
            return ix, iy
        best, best_d = None, None
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                jx, jy = ix + dx, iy + dy
                if 0 <= jx < self.dim and 0 <= jy < self.dim and self.free[jy, jx]:
                    d = dx * dx + dy * dy
                    if best_d is None or d < best_d:
                        best, best_d = (jx, jy), d
        return best

    def distance_map(self, target_xy):
        """Metres from every pixel to target_xy along free space ([iy, ix]; inf if unreachable)."""
        if self._graph is None:
            self._build_graph()
        ix, iy = (int(v) for v in self.to_pixel(*target_xy))
        src = self._nearest_free(ix, iy)
        if src is None:
            raise ValueError("target lies inside a wall")
        dist = dijkstra(self._graph, directed=False, indices=src[1] * self.dim + src[0])
        return dist.reshape(self.dim, self.dim)

    def remaining_m(self, dist_map, xs, ys):
        """Route distance to the target for each position. A position inside the
        inflated wall band (robot touching a wall) uses the nearest free pixel."""
        ixs, iys = self.to_pixel(xs, ys)
        out = np.empty(len(ixs))
        for k, (ix, iy) in enumerate(zip(ixs, iys)):
            value = dist_map[iy, ix]
            if not np.isfinite(value):
                near = self._nearest_free(int(ix), int(iy))
                value = dist_map[near[1], near[0]] if near is not None else np.inf
            out[k] = value
        return out

    def grid_walls(self):
        """("e"|"s", c, r) wall keys derived from the real geometry: a cell
        boundary is open iff the straight line between the two cell centres is free."""
        def cx(c):
            return -(c + 0.5) * self.cell

        def cy(r):
            return -self.size + self.cell * (r + 0.5)

        def clear_line(a, b):
            for t in np.linspace(0, 1, max(2, int(self.cell / self.res) * 2)):
                ix, iy = self.to_pixel(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                if not self.free[iy, ix]:
                    return False
            return True

        walls = set()
        for r in range(self.n):
            for c in range(self.n):
                if c + 1 < self.n and not clear_line((cx(c), cy(r)), (cx(c + 1), cy(r))):
                    walls.add(("e", c, r))
                if r + 1 < self.n and not clear_line((cx(c), cy(r)), (cx(c), cy(r + 1))):
                    walls.add(("s", c, r))
        return walls


@functools.lru_cache(maxsize=None)
def route_field(wbt_path):
    return RouteField(wbt_path)


@functools.lru_cache(maxsize=None)
def _cached_distance_map(wbt_path, target_xy):
    return route_field(wbt_path).distance_map(target_xy)


def route_remaining_m(wbt_path, target_xy, xs, ys):
    """Route distance (m) to target_xy from each (x, y), through the real walls."""
    key = (round(float(target_xy[0]), 4), round(float(target_xy[1]), 4))
    dist_map = _cached_distance_map(str(wbt_path), key)
    return route_field(str(wbt_path)).remaining_m(dist_map, np.atleast_1d(xs), np.atleast_1d(ys))


def shortest_path_length_m(wbt_path, start_xy, target_xy):
    """Shortest route in metres between two world positions, or None if the
    world has no grid metadata or the target is unreachable."""
    if read_grid_meta(Path(wbt_path).read_text(encoding='utf-8')) is None:
        return None
    length = float(route_remaining_m(wbt_path, target_xy, [start_xy[0]], [start_xy[1]])[0])
    return length if np.isfinite(length) else None
