"""Randomize the E-puck's start pose and target Ball's position.

Walls always sit at cell boundaries, so any two distinct grid cells are
safe spawn points. Grid/cell size and the fixed starts come from the
E-puck's customData in each world file. Worlds without that customData keep
their baked-in positions.
"""

import math
import random

from rules import EPUCK_RESTING_Z, BALL_RESTING_Z, SPAWN_MIN_SEPARATION_FRACTION
from world_meta import read_world_meta


def _cell_x(c, cell):
    return -(c + 0.5) * cell


def _cell_y(n, r, cell):
    return -(n * cell) + cell * (r + 0.5)


def randomize_spawn(self_node, target_node, seed=None):
    """Teleport the E-puck (and the target Ball) to the start named by seed.
    Returns (start_xy, target_xy), or None if this world lacks grid/cell
    customData.

    seed: 'canonical', 'swapped', 'start1'..'start3' or 'cornerNN' for the
    starts stored in the world; anything else seeds a random draw.

    Random draws use only the cells listed in `valid_cells` (if the world has
    that list), so the robot can't land in an isolated pocket. A world with
    `target_cell` keeps the ball there and only the start is random."""
    meta = read_world_meta(self_node)
    if 'grid_size' not in meta or 'cell_size' not in meta:
        return None
    grid_size, cell = meta['grid_size'], meta['cell_size']

    # Two fixed scenarios instead of a random draw, selected by seed name:
    #   "canonical": robot at canon_start, ball at canon_target
    #   "swapped":   robot at canon_target, ball at canon_start
    # Both use the heading baked in at build time (facing along the shortest
    # route). Worlds without canon_* metadata fall through to random spawning.
    mode = str(seed).lower() if seed is not None else None
    if mode in ('canonical', 'swapped') and 'canon_start' in meta and 'canon_target' in meta:
        canon_start = tuple(int(v) for v in meta['canon_start'])
        canon_target = tuple(int(v) for v in meta['canon_target'])
        if mode == 'canonical':
            robot_cell, ball_cell, heading = canon_start, canon_target, meta['canon_heading']
        else:
            robot_cell, ball_cell, heading = canon_target, canon_start, meta['swap_heading']
        start_xy = (_cell_x(robot_cell[0], cell), _cell_y(grid_size, robot_cell[1], cell))
        target_xy = (_cell_x(ball_cell[0], cell), _cell_y(grid_size, ball_cell[1], cell))
        self_node.getField('translation').setSFVec3f([start_xy[0], start_xy[1], EPUCK_RESTING_Z])
        self_node.getField('rotation').setSFRotation([0, 0, 1, heading])
        self_node.resetPhysics()
        target_node.getField('translation').setSFVec3f([target_xy[0], target_xy[1], BALL_RESTING_Z])
        return start_xy, target_xy

    # start1..start3: extra fixed robot cells (ball stays at canon_target),
    # each with a baked heading along the corridor.
    if mode is not None and mode.startswith('start') and mode in meta and 'canon_target' in meta:
        sc, sr, heading = meta[mode]
        robot_cell = (int(sc), int(sr))
        ball_cell = tuple(int(v) for v in meta['canon_target'])
        start_xy = (_cell_x(robot_cell[0], cell), _cell_y(grid_size, robot_cell[1], cell))
        target_xy = (_cell_x(ball_cell[0], cell), _cell_y(grid_size, ball_cell[1], cell))
        self_node.getField('translation').setSFVec3f([start_xy[0], start_xy[1], EPUCK_RESTING_Z])
        self_node.getField('rotation').setSFRotation([0, 0, 1, heading])
        self_node.resetPhysics()
        target_node.getField('translation').setSFVec3f([target_xy[0], target_xy[1], BALL_RESTING_Z])
        return start_xy, target_xy

    # corner01, corner02, ...: starts just before an inside corner (written into customData by
    # eval/corner_starts/make_corner_starts.py as  cornerNN=x,y,heading,ball_x,ball_y  in metres / radians).
    if mode is not None and mode.startswith('corner') and mode in meta:
        x, y, heading, ball_x, ball_y = meta[mode]
        self_node.getField('translation').setSFVec3f([x, y, EPUCK_RESTING_Z])
        self_node.getField('rotation').setSFRotation([0, 0, 1, heading])
        self_node.resetPhysics()
        target_node.getField('translation').setSFVec3f([ball_x, ball_y, BALL_RESTING_Z])
        return (x, y), (ball_x, ball_y)

    rng = random.Random(seed)
    min_separation = grid_size * SPAWN_MIN_SEPARATION_FRACTION

    raw_valid_cells = meta.get('valid_cells')
    if raw_valid_cells is not None:
        valid_cells = [tuple(int(x) for x in pair.split(':')) for pair in raw_valid_cells.split('|')]

        def random_cell():
            return rng.choice(valid_cells)
    else:
        def random_cell():
            return rng.randrange(grid_size), rng.randrange(grid_size)

    fixed_target = meta.get('target_cell')
    if fixed_target is not None:
        target_cell = (int(fixed_target[0]), int(fixed_target[1]))
        start_cell = random_cell()
        while math.dist(start_cell, target_cell) < min_separation:
            start_cell = random_cell()
    else:
        start_cell = random_cell()
        target_cell = random_cell()
        while math.dist(start_cell, target_cell) < min_separation:
            target_cell = random_cell()

    start_xy = (_cell_x(start_cell[0], cell), _cell_y(grid_size, start_cell[1], cell))
    target_xy = (_cell_x(target_cell[0], cell), _cell_y(grid_size, target_cell[1], cell))
    start_rotation = rng.uniform(-math.pi, math.pi)

    self_node.getField('translation').setSFVec3f([start_xy[0], start_xy[1], EPUCK_RESTING_Z])
    self_node.getField('rotation').setSFRotation([0, 0, 1, start_rotation])
    self_node.resetPhysics()

    target_node.getField('translation').setSFVec3f([target_xy[0], target_xy[1], BALL_RESTING_Z])

    return start_xy, target_xy
