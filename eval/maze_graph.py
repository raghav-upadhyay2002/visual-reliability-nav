"""Shortest-path-length computation over a maze world's actual wall graph.

Used for SPL (success * l / max(l, p), l = optimal path length, p = path
taken) -- straight-line distance is wrong here since paths must route
around walls. Mirrors tools/generate_maze_world.py's grid convention: walls
are "wall_{c}_{r}_{kind}" nodes for closed internal boundaries. Every
generated maze is a perfect maze (fully connected), so BFS always finds a
path.
"""

import re
from collections import deque
from pathlib import Path

_WALL_NAME_RE = re.compile(r'name\s+"wall_(\d+)_(\d+)_(e|s)"')
_CUSTOM_DATA_RE = re.compile(r'customData\s+"([^"]*)"')


def read_grid_meta(wbt_text: str):
    """(grid_size, cell_size), or None if this world has no such customData."""
    m = _CUSTOM_DATA_RE.search(wbt_text)
    if not m:
        return None
    fields = dict(kv.split('=', 1) for kv in m.group(1).split(';') if '=' in kv)
    if 'grid_size' not in fields or 'cell_size' not in fields:
        return None
    return int(fields['grid_size']), float(fields['cell_size'])


def parse_walls(wbt_text: str) -> set:
    """Set of ("e"|"s", c, r) closed internal boundaries in this world (the
    outer-rim boundary is RectangleArena's own, never a named Wall node)."""
    return {(kind, int(c), int(r)) for c, r, kind in _WALL_NAME_RE.findall(wbt_text)}


def _neighbors(c, r, n, walls):
    candidates = (
        (("e", c, r), (c + 1, r)),
        (("e", c - 1, r), (c - 1, r)),
        (("s", c, r), (c, r + 1)),
        (("s", c, r - 1), (c, r - 1)),
    )
    for wall_key, (nc, nr) in candidates:
        if 0 <= nc < n and 0 <= nr < n and wall_key not in walls:
            yield (nc, nr)


def bfs_shortest_steps(start_cell, target_cell, n, walls):
    """Shortest path length in grid steps, or None if unreachable."""
    if start_cell == target_cell:
        return 0
    dist = {start_cell: 0}
    q = deque([start_cell])
    while q:
        cur = q.popleft()
        if cur == target_cell:
            return dist[cur]
        for nb in _neighbors(*cur, n, walls):
            if nb not in dist:
                dist[nb] = dist[cur] + 1
                q.append(nb)
    return None


def xy_to_cell(x, y, n, cell):
    """Inverse of generate_maze_world.cell_x/cell_y. round() (not int())
    so floating-point drift doesn't land one cell off."""
    c = round(-x / cell - 0.5)
    r = round((y + n * cell) / cell - 0.5)
    return c, r


def shortest_path_length_m(wbt_path, start_xy, target_xy):
    """Shortest-path length in meters between two world positions, routed
    through the maze's actual walls. None if the world has no grid
    customData or the maze is unexpectedly disconnected."""
    text = Path(wbt_path).read_text(encoding='utf-8')
    meta = read_grid_meta(text)
    if meta is None:
        return None
    n, cell = meta
    walls = parse_walls(text)
    start_cell = xy_to_cell(start_xy[0], start_xy[1], n, cell)
    target_cell = xy_to_cell(target_xy[0], target_xy[1], n, cell)
    steps = bfs_shortest_steps(start_cell, target_cell, n, walls)
    if steps is None:
        return None
    return steps * cell


def compute_spl(outcome, path_length_m, shortest_path_m):
    """Standard SPL: 0 on any non-success outcome, else
    shortest / max(shortest, actual). None if either length is missing."""
    if shortest_path_m is None or path_length_m is None:
        return None
    if outcome != 'success':
        return 0.0
    if shortest_path_m <= 0:
        return 1.0
    return shortest_path_m / max(shortest_path_m, path_length_m)
