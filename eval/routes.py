"""Shortest routes through a maze, for scoring runs (SPL and progress). Scoring only.

Routes follow the real wall shapes of the world file (rotated stubs, chamfers and shifted walls included): the world
is rasterised at 1 cm, every pixel closer than CLEARANCE_M to a wall surface or the arena rim is blocked (so routes
are ones a robot that obeys the collision rule could drive), and shortest paths use Dijkstra over a 16-neighbour
pixel graph (length error about 1%).
"""

import functools
import re
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

RESOLUTION_M = 0.01
CLEARANCE_M = 0.04          # keep equal to COLLISION_CLEARANCE_M in controllers/maze_robot/run_judge.py

_CUSTOM_DATA_RE = re.compile(r'customData\s+"([^"]*)"')
_WALL_BOX_RE = re.compile(
    r'Wall \{\s*translation\s+(\S+)\s+(\S+)\s+\S+\s*'
    r'rotation\s+\S+\s+\S+\s+(\S+)\s+(\S+)\s*'
    r'name\s+"[^"]+"\s*'
    r'size\s+(\S+)\s+(\S+)\s+\S+'
)


def read_custom_data(wbt_text):
    """the robot's customData "key=value;..." in a world file, as a dict of strings"""
    match = _CUSTOM_DATA_RE.search(wbt_text)
    if not match:
        return {}
    return dict(piece.split('=', 1) for piece in match.group(1).split(';') if '=' in piece)


def parse_wall_boxes(wbt_text):
    """[(x, y, half_x, half_y, angle_rad)] for every Wall node in the world file"""
    boxes = []
    for tx, ty, axis_z, angle, sx, sy in _WALL_BOX_RE.findall(wbt_text):
        angle = float(angle) if float(axis_z) >= 0 else -float(angle)
        boxes.append((float(tx), float(ty), float(sx) / 2, float(sy) / 2, angle))
    if len(boxes) != wbt_text.count('Wall {'):
        raise ValueError(f"parsed {len(boxes)} of {wbt_text.count('Wall {')} Wall nodes")
    return boxes


class RouteField:
    """the free floor of one maze"""

    def __init__(self, wbt_path):
        text = Path(wbt_path).read_text(encoding='utf-8')
        meta = read_custom_data(text)
        if 'grid_size' not in meta or 'cell_size' not in meta:
            raise ValueError(f"{wbt_path} has no grid_size / cell_size")
        self.size = int(meta['grid_size']) * float(meta['cell_size'])
        self.res = RESOLUTION_M
        self.dim = int(round(self.size / self.res))
        centres = -self.size + (np.arange(self.dim) + 0.5) * self.res
        px, py = np.meshgrid(centres, centres)  # indexed [iy, ix]
        clearance = np.minimum.reduce([px + self.size, -px, py + self.size, -py])
        for wx, wy, hx, hy, angle in parse_wall_boxes(text):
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
        source = self._nearest_free(ix, iy)
        if source is None:
            raise ValueError("target lies inside a wall")
        return dijkstra(self._graph, directed=False, indices=source[1] * self.dim + source[0]).reshape(self.dim, self.dim)

    def remaining_m(self, dist_map, xs, ys):
        """Route distance to the target for each position. A position inside the inflated wall band (robot touching
        a wall) uses the nearest free pixel."""
        ixs, iys = self.to_pixel(xs, ys)
        out = np.empty(len(ixs))
        for k, (ix, iy) in enumerate(zip(ixs, iys)):
            value = dist_map[iy, ix]
            if not np.isfinite(value):
                near = self._nearest_free(int(ix), int(iy))
                value = dist_map[near[1], near[0]] if near is not None else np.inf
            out[k] = value
        return out


@functools.lru_cache(maxsize=None)
def route_field(wbt_path):
    return RouteField(wbt_path)


@functools.lru_cache(maxsize=None)
def _distance_map(wbt_path, target_xy):
    return route_field(wbt_path).distance_map(target_xy)


def route_remaining_m(wbt_path, target_xy, xs, ys):
    """Route distance (m) to target_xy from each (x, y), through the real walls."""
    key = (round(float(target_xy[0]), 4), round(float(target_xy[1]), 4))
    return route_field(str(wbt_path)).remaining_m(_distance_map(str(wbt_path), key), np.atleast_1d(xs), np.atleast_1d(ys))


def spl(outcome, path_length_m, shortest_route_m):
    """Success weighted by path length: 0 unless success, else shortest / max(shortest, driven)."""
    if outcome != 'success':
        return 0.0
    if shortest_route_m <= 0:
        return 1.0
    return shortest_route_m / max(shortest_route_m, path_length_m)
