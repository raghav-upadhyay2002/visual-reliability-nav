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

# matches a Wall node's name field, e.g. name "wall_3_5_e" or "wall_3_5_s"
# -- captures the column, the row, and whether it's an "e"ast or "s"outh wall
_WALL_NAME_RE = re.compile(r'name\s+"wall_(\d+)_(\d+)_(e|s)"')
# matches a line like: customData "grid_size=10;cell_size=0.5"
_CUSTOM_DATA_RE = re.compile(r'customData\s+"([^"]*)"')


def read_grid_meta(wbt_text):
    """(grid_size, cell_size), or None if this world has no such customData."""
    match = _CUSTOM_DATA_RE.search(wbt_text)
    if not match:
        return None

    # customData looks like "grid_size=10;cell_size=0.5" -- split it into
    # a dict of {"grid_size": "10", "cell_size": "0.5"}
    fields = {}
    for piece in match.group(1).split(';'):
        if '=' in piece:
            key, value = piece.split('=', 1)
            fields[key] = value

    if 'grid_size' not in fields or 'cell_size' not in fields:
        return None
    return int(fields['grid_size']), float(fields['cell_size'])


def parse_walls(wbt_text):
    """Set of ("e"|"s", c, r) closed internal boundaries in this world (the
    outer-rim boundary is RectangleArena's own, never a named Wall node)."""
    walls = set()
    for column_text, row_text, kind in _WALL_NAME_RE.findall(wbt_text):
        walls.add((kind, int(column_text), int(row_text)))
    return walls


def _neighbors(c, r, n, walls):
    """List of grid cells you can walk to from (c, r) without crossing a wall."""
    # each candidate pairs the wall that would block that move with the
    # neighboring cell you'd land on
    candidates = (
        (("e", c, r), (c + 1, r)),
        (("e", c - 1, r), (c - 1, r)),
        (("s", c, r), (c, r + 1)),
        (("s", c, r - 1), (c, r - 1)),
    )
    result = []
    for wall_key, neighbor_cell in candidates:
        neighbor_c, neighbor_r = neighbor_cell
        inside_grid = 0 <= neighbor_c < n and 0 <= neighbor_r < n
        if inside_grid and wall_key not in walls:
            result.append(neighbor_cell)
    return result


def bfs_shortest_steps(start_cell, target_cell, n, walls):
    """Shortest path length in grid steps, or None if unreachable."""
    if start_cell == target_cell:
        return 0

    # standard breadth-first search: distance-so-far for every cell we've
    # reached, plus a queue of cells whose neighbors we still need to visit
    distance = {start_cell: 0}
    queue = deque([start_cell])

    while queue:
        current_cell = queue.popleft()
        if current_cell == target_cell:
            return distance[current_cell]
        current_c, current_r = current_cell
        for neighbor_cell in _neighbors(current_c, current_r, n, walls):
            if neighbor_cell not in distance:
                distance[neighbor_cell] = distance[current_cell] + 1
                queue.append(neighbor_cell)

    return None


def bfs_distance_map(target_cell, n, walls):
    """Grid steps from every reachable cell to target_cell, as
    {(c, r): steps}. One BFS from the target gives every cell's remaining
    route distance, so a whole trajectory can be scored with lookups."""
    distance = {target_cell: 0}
    queue = deque([target_cell])
    while queue:
        current_cell = queue.popleft()
        current_c, current_r = current_cell
        for neighbor_cell in _neighbors(current_c, current_r, n, walls):
            if neighbor_cell not in distance:
                distance[neighbor_cell] = distance[current_cell] + 1
                queue.append(neighbor_cell)
    return distance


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
    start_x, start_y = start_xy
    target_x, target_y = target_xy
    start_cell = xy_to_cell(start_x, start_y, n, cell)
    target_cell = xy_to_cell(target_x, target_y, n, cell)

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
    longer_of_the_two = max(shortest_path_m, path_length_m)
    return shortest_path_m / longer_of_the_two
