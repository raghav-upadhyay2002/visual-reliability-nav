"""Topology extensions on top of generate_maze_world.py's perfect-maze
carve: turning a spanning-tree maze into one with loops/wide rooms, and
picking a target cell by something other than "farthest point."

Everything here operates on the same wall-key vocabulary carve_maze()
already returns (a set of ("e"|"s", c, r) closed internal boundaries), so
render_wbt() needs no changes to consume the result.
"""
import math
import random
from collections import deque

import generate_maze_world as gmw


def inject_loops(n, walls, seed, count):
    """Open `count` additional closed walls at random, turning a perfect
    (loop-free) maze into one with `count` cycles. Every element of `walls`
    is a genuine interior boundary (the outer rim is never included by
    all_internal_walls()), so no rim-safety check is needed."""
    walls = set(walls)
    # sorted(), not list(a_set) -- set iteration order depends on string hash
    # randomization (PYTHONHASHSEED), which varies between process runs and
    # would silently break this function's seeded reproducibility.
    closed = sorted(walls)
    rng = random.Random(seed)
    rng.shuffle(closed)
    for wall_key in closed[:min(count, len(closed))]:
        walls.discard(wall_key)
    return walls


def open_room(n, walls, c0, r0, w, h):
    """Remove every internal wall strictly between two cells that are both
    inside the rectangle [c0, c0+w) x [r0, r0+h) -- merges that block of
    cells into one open room/wide corridor. Deterministic, no RNG.

    Note: if the rectangle has >=2 pre-existing connections to the rest of
    the maze, this is topologically identical to inject_loops (it creates a
    cycle) -- callers must still run the maze through maze_validator before
    accepting it, the same as any loop-injected maze."""
    walls = set(walls)
    cells = {(c, r) for c in range(c0, c0 + w) for r in range(r0, r0 + h)
             if 0 <= c < n and 0 <= r < n}
    for (c, r) in cells:
        for wall_key, neighbor in ((("e", c, r), (c + 1, r)), (("s", c, r), (c, r + 1))):
            if neighbor in cells:
                walls.discard(wall_key)
    return walls


def path_to_walls(n, path):
    """Build a wall set for a maze that's a single explicit corridor:
    `path` is an ordered list of (c, r) grid cells, each consecutive pair
    must be orthogonally adjacent. Thin wrapper over
    `branching_path_to_walls` for the common single-corridor case."""
    return branching_path_to_walls(n, [path])


def branching_path_to_walls(n, segments):
    """Like `path_to_walls`, but for a corridor with branches (a T-junction,
    a side branch off a main stem, etc.): `segments` is a list of ordered
    (c, r) cell lists, each independently walked the same way `path_to_walls`
    walks its single `path` -- consecutive cells within one segment must be
    orthogonally adjacent, but segments may share cells (e.g. a main stem
    segment and a side-branch segment that both include the junction cell)
    to fork the corridor there.

    Only renders walls that actually border the corridor (touch at least one
    cell from any segment) minus every segment's own passages -- same
    "clean enclosed hallway, not a scattered grid of unrelated wall
    fragments" reasoning as path_to_walls."""
    path_set = set()
    passages = set()
    for path in segments:
        path_set.update(path)
        for (c0, r0), (c1, r1) in zip(path, path[1:]):
            dc, dr = c1 - c0, r1 - r0
            if (dc, dr) == (1, 0):
                wall_key = ("e", c0, r0)
            elif (dc, dr) == (-1, 0):
                wall_key = ("e", c1, r1)
            elif (dc, dr) == (0, 1):
                wall_key = ("s", c0, r0)
            elif (dc, dr) == (0, -1):
                wall_key = ("s", c1, r1)
            else:
                raise ValueError(f"non-adjacent path step {(c0, r0)} -> {(c1, r1)}")
            passages.add(wall_key)

    walls = set()
    for wall_key in gmw.all_internal_walls(n):
        kind, c, r = wall_key
        cell_a, cell_b = ((c, r), (c + 1, r)) if kind == "e" else ((c, r), (c, r + 1))
        if wall_key not in passages and (cell_a in path_set or cell_b in path_set):
            walls.add(wall_key)
    return walls


def compute_chamfer(n, cell, cell_pos, in_delta, out_delta, cut_frac=0.35):
    """A short diagonal Wall box that cuts the inside corner of a 90° turn
    at `cell_pos`, turning it into two obtuse (~135°) bends instead of one
    right angle. `in_delta`/`out_delta` are the (dc, dr) unit steps the
    robot takes arriving at / leaving this cell (must be perpendicular --
    this is only meaningful for a 90° turn).

    Geometry: a turn cell has exactly two "closed" sides (not the entry or
    exit) -- one is a real Wall (the side the corridor came from, now
    blocked since we turned instead of continuing straight), the other is
    either a real Wall or the arena's own rim (the side we're not heading
    towards). Their shared corner is the pivot point of the sharp 90° bend.
    This returns a diagonal wall centered partway from that corner toward
    the cell's center, oriented perpendicular to the corner-to-center
    direction, sized as `cut_frac` of the cell -- i.e. it slices off a
    triangular wedge of that corner. `cut_frac` is deliberately exposed and
    not hardcoded: get it building, look at the render, adjust.

    Returns (x, y, length, angle_rad) for generate_maze_world.render_wbt's
    `chamfers` param. Does NOT shrink/remove the existing straight walls --
    the diagonal simply overlaps their end by a small amount, which is
    visually and physically harmless for static wall geometry."""
    c, r = cell_pos
    cx, cy = gmw.cell_x(c, cell), gmw.cell_y(n, r, cell)
    half = cell / 2

    # The two closed-side outward normals, in (dc, dr) grid terms.
    normal1 = in_delta
    normal2 = (-out_delta[0], -out_delta[1])
    combined_dc = normal1[0] + normal2[0]
    combined_dr = normal1[1] + normal2[1]

    # cell_x is a DEcreasing function of c (more negative x for larger c),
    # so a +dc step in grid terms is a -x step in world terms -- flip sign.
    # cell_y is an INcreasing function of r, so dr maps straight to +y.
    corner_x = cx - half * combined_dc
    corner_y = cy + half * combined_dr

    to_center_x, to_center_y = cx - corner_x, cy - corner_y
    mag = math.hypot(to_center_x, to_center_y)
    ux, uy = to_center_x / mag, to_center_y / mag

    inset = cut_frac * half * math.sqrt(2)
    diag_x = corner_x + ux * inset
    diag_y = corner_y + uy * inset

    length = cut_frac * cell
    # wall's long axis perpendicular to the corner->center direction
    perp_x, perp_y = -uy, ux
    angle = math.atan2(perp_y, perp_x)

    return diag_x, diag_y, length, angle


def _bfs_parents(n, walls, start):
    dist = {start: 0}
    parent = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nb in gmw.open_neighbors(n, walls, *cur):
            if nb not in dist:
                dist[nb] = dist[cur] + 1
                parent[nb] = cur
                q.append(nb)
    return dist, parent


def _reconstruct_path(parent, target):
    path = []
    cur = target
    while cur is not None:
        path.append(cur)
        cur = parent[cur]
    return list(reversed(path))


TARGET_MODES = ("farthest", "mid_path", "dead_end", "side_branch")


def choose_target(n, walls, mode, seed, start):
    """Pick a target cell reachable from `start` per `mode`:
      farthest    - a cell at maximum BFS distance from start (old default).
      mid_path    - a cell near half the maximum reachable distance.
      dead_end    - a dead-end cell at least n//2 steps from start (skips
                    trivial near-spawn dead ends).
      side_branch - a cell off the shortest start->farthest path, at least
                    n//2 steps from start.
    Returns None if no cell satisfies the mode's filter -- callers should
    retry with a different seed rather than silently falling back to a
    different mode."""
    if mode not in TARGET_MODES:
        raise ValueError(f"unknown target mode {mode!r} (expected one of {TARGET_MODES})")

    dist, parent = _bfs_parents(n, walls, start)
    reachable = [cell for cell in dist if cell != start]
    if not reachable:
        return None
    rng = random.Random(seed)
    max_dist = max(dist.values())

    if mode == "farthest":
        candidates = [c for c in reachable if dist[c] == max_dist]
        return rng.choice(candidates)

    if mode == "mid_path":
        target_depth = round(max_dist / 2)
        best_gap = min(abs(dist[c] - target_depth) for c in reachable)
        candidates = [c for c in reachable if abs(dist[c] - target_depth) == best_gap]
        return rng.choice(candidates)

    if mode == "dead_end":
        dead_ends = gmw.dead_end_cells(n, walls, exclude={start})
        candidates = [c for c in dead_ends if dist.get(c, 0) >= n // 2]
        return rng.choice(candidates) if candidates else None

    # side_branch
    far_candidates = [c for c in reachable if dist[c] == max_dist]
    far_target = rng.choice(far_candidates)
    main_path = set(_reconstruct_path(parent, far_target))
    candidates = [c for c in reachable if c not in main_path and dist[c] >= n // 2]
    return rng.choice(candidates) if candidates else None
