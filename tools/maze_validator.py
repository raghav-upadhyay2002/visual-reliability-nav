"""Generation-time gate: confirm a maze is actually solvable by the same
deterministic right-hand-rule the real controller approximates (prefer
right, then straight, then left, then reverse at a dead end), from EVERY
possible spawn cell/heading -- not just one baked-in start.

Why exhaustive: controllers/maze_nav/spawn.py randomizes the E-puck's start
cell (and, pre-fix, its target too) uniformly at eval time, so "reachable
from the one start the generator happened to pick" isn't the property that
actually matters. "Reachable via right-hand-rule from anywhere" is also the
mathematically right thing to check -- it's a property of whether the
target's connected component has any wall-following dead trap (a topology
that isn't simply connected), not of any one starting point.
"""
from collections import deque

import generate_maze_world as gmw

# cardinal headings, clockwise: N, E, S, W (row increases downward, so this
# ordering is visually clockwise given (dc, dr))
HEADINGS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
_WALL_FOR_HEADING = {
    0: lambda c, r: ("s", c, r - 1),  # N: wall between (c,r-1)-(c,r)
    1: lambda c, r: ("e", c, r),      # E: wall between (c,r)-(c+1,r)
    2: lambda c, r: ("s", c, r),      # S: wall between (c,r)-(c,r+1)
    3: lambda c, r: ("e", c - 1, r),  # W: wall between (c-1,r)-(c,r)
}


def _turn_right(h):
    return (h + 1) % 4


def _turn_left(h):
    return (h - 1) % 4


def _reverse(h):
    return (h + 2) % 4


def _can_move(n, walls, cell, heading_idx):
    dc, dr = HEADINGS[heading_idx]
    c, r = cell
    nc, nr = c + dc, r + dr
    if not (0 <= nc < n and 0 <= nr < n):
        return None
    if _WALL_FOR_HEADING[heading_idx](c, r) in walls:
        return None
    return (nc, nr)


def simulate_right_hand_follow(n, walls, start, start_heading, target, max_steps=None):
    """(reached, steps, reason). reason is "reached", "loop" (a (cell,
    heading) state repeated -- guaranteed within max_steps since that's the
    full state-space size), or "stuck" (boxed in, shouldn't occur in a
    connected maze but guarded anyway)."""
    if max_steps is None:
        max_steps = n * n * 4 + 1

    cell, heading = start, start_heading
    if cell == target:
        return True, 0, "reached"

    visited_states = set()
    steps = 0
    while steps < max_steps:
        state = (cell, heading)
        if state in visited_states:
            return False, steps, "loop"
        visited_states.add(state)

        for candidate in (_turn_right(heading), heading, _turn_left(heading), _reverse(heading)):
            nxt = _can_move(n, walls, cell, candidate)
            if nxt is not None:
                cell, heading = nxt, candidate
                steps += 1
                break
        else:
            return False, steps, "stuck"

        if cell == target:
            return True, steps, "reached"

    return False, steps, "max_steps"


def validate_maze(n, walls, target):
    """(ok, failures). failures is a list of (cell, heading_idx, reason) for
    every (cell, heading) combination that fails to reach `target`."""
    failures = []
    for r in range(n):
        for c in range(n):
            cell = (c, r)
            if cell == target:
                continue
            for heading_idx in range(4):
                reached, steps, reason = simulate_right_hand_follow(n, walls, cell, heading_idx, target)
                if not reached:
                    failures.append((cell, heading_idx, reason))
    return len(failures) == 0, failures


def path_ratio(n, walls, start, target, algorithm_steps):
    """algorithm_steps / BFS-shortest-path length, or None if target is
    unreachable from start (shouldn't happen once validate_maze has passed).
    >1 means the right-hand rule takes a longer, non-obvious route."""
    dist = gmw.bfs_from(n, walls, start)
    shortest = dist.get(target)
    if not shortest:
        return None
    return algorithm_steps / shortest
