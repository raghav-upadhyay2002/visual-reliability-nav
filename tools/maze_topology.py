"""Topology extensions on top of generate_maze_world.py's perfect-maze
carve: turning a spanning-tree maze into one with loops/wide rooms, and
picking a target cell by something other than "farthest point."

Everything here operates on the same wall-key vocabulary carve_maze()
already returns (a set of ("e"|"s", c, r) closed internal boundaries), so
render_wbt() needs no changes to consume the result.
"""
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
