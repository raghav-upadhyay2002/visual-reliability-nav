"""What the simulator knows about a maze: world settings, true walls, start positions.

SIMULATOR TRUTH: used by the run judge, the loggers and the data collector. Never an input to the robot's driving.
"""

import math
import random

import numpy as np

EPUCK_RESTING_Z = 0.0248092     # m, height of a robot / ball standing on the floor (used when teleporting them)
BALL_RESTING_Z = 0.030379
SPAWN_MIN_SEPARATION_FRACTION = 0.5     # random starts: robot and ball at least this share of the grid size apart (in cells)


def read_world_meta(self_node):
    """The settings stored in the robot's customData as "key=value;key=value;...": numbers, tuples or text."""
    custom_data = self_node.getField('customData')
    raw = custom_data.getSFString() if custom_data else ''
    meta = {}
    for kv in raw.split(';'):
        if '=' not in kv:
            continue
        key, value = kv.split('=', 1)
        if ',' in value:
            meta[key] = tuple(float(x) for x in value.split(','))
        else:
            try:
                meta[key] = int(value)
            except ValueError:
                try:
                    meta[key] = float(value)
                except ValueError:
                    meta[key] = value
    return meta


# ---------- walls ----------
def wall_box(node):
    """(x, y, half_size_x, half_size_y, angle) of a Wall node"""
    x, y, _ = node.getField('translation').getSFVec3f()
    size_x, size_y, _ = node.getField('size').getSFVec3f()
    _ax, _ay, axis_z, angle = node.getField('rotation').getSFRotation()
    return x, y, size_x / 2, size_y / 2, angle if axis_z >= 0 else -angle


def collect_wall_boxes(robot):
    """The box of every interior Wall node. They all live inside the single un-DEF'd Solid that also holds
    the RectangleArena."""
    boxes = []
    root_children = robot.getRoot().getField('children')
    for i in range(root_children.getCount()):
        node = root_children.getMFNode(i)
        if node.getTypeName() != 'Solid':
            continue
        inner = node.getField('children')
        if inner is None:
            continue
        for j in range(inner.getCount()):
            child = inner.getMFNode(j)
            if child.getTypeName() == 'Wall':
                boxes.append(wall_box(child))
    return boxes


def nearest_wall_distance_m(xy, wall_boxes, grid_size, cell_size):
    """Metres from the point xy to the nearest interior wall surface or to the arena's outer boundary.
    The arena spans [-grid_size * cell_size, 0] on both axes."""
    x, y = xy
    arena_size = grid_size * cell_size
    min_dist = min(x - (-arena_size), 0 - x, y - (-arena_size), 0 - y)
    for wx, wy, hx, hy, angle in wall_boxes:
        # the point in the box's own frame, so rotated pieces are measured against their true footprint
        ox, oy = x - wx, y - wy
        cos_a, sin_a = math.cos(-angle), math.sin(-angle)
        lx = ox * cos_a - oy * sin_a
        ly = ox * sin_a + oy * cos_a
        d = math.hypot(max(abs(lx) - hx, 0.0), max(abs(ly) - hy, 0.0))
        if d < min_dist:
            min_dist = d
    return max(min_dist, 0.0)


def true_wall_mask(camera):
    """Which pixels of the current camera picture are wall, from the simulator's segmentation picture
    (walls are pure red there). Needs camera.enableRecognitionSegmentation()."""
    w, h = camera.getWidth(), camera.getHeight()
    seg = np.frombuffer(camera.getRecognitionSegmentationImage(), np.uint8).reshape(h, w, 4)
    return (seg[:, :, 2] == 255) & (seg[:, :, 1] == 0) & (seg[:, :, 0] == 0)


# ---------- start positions ----------
def _cell_xy(cell_index, grid_size, cell):
    column, row = cell_index
    return -(column + 0.5) * cell, -(grid_size * cell) + cell * (row + 0.5)


def _place(robot_node, ball_node, start_xy, ball_xy, heading):
    robot_node.getField('translation').setSFVec3f([start_xy[0], start_xy[1], EPUCK_RESTING_Z])
    robot_node.getField('rotation').setSFRotation([0, 0, 1, heading])
    robot_node.resetPhysics()
    ball_node.getField('translation').setSFVec3f([ball_xy[0], ball_xy[1], BALL_RESTING_Z])
    return start_xy, ball_xy


def place_start(robot_node, ball_node, seed=None):
    """Teleport the robot and the ball to the start named by `seed`. Returns (start_xy, ball_xy), or None if the
    world has no grid_size / cell_size.

    'canonical', 'swapped', 'start1'..'start3' and 'cornerNN' are fixed starts stored in the world; anything else
    seeds a random draw. Random draws use only the cells listed in `valid_cells` (if the world has that list), so the
    robot can't land in an isolated pocket. A world with `target_cell` keeps the ball there."""
    meta = read_world_meta(robot_node)
    if 'grid_size' not in meta or 'cell_size' not in meta:
        return None
    grid_size, cell = meta['grid_size'], meta['cell_size']
    mode = str(seed).lower() if seed is not None else None

    if mode in ('canonical', 'swapped') and 'canon_start' in meta and 'canon_target' in meta:
        canon_start = tuple(int(v) for v in meta['canon_start'])
        canon_target = tuple(int(v) for v in meta['canon_target'])
        if mode == 'canonical':
            robot_cell, ball_cell, heading = canon_start, canon_target, meta['canon_heading']
        else:
            robot_cell, ball_cell, heading = canon_target, canon_start, meta['swap_heading']
        return _place(robot_node, ball_node, _cell_xy(robot_cell, grid_size, cell),
                      _cell_xy(ball_cell, grid_size, cell), heading)

    # start1..start3: other fixed robot cells, each with a heading along the corridor; the ball stays at canon_target
    if mode is not None and mode.startswith('start') and mode in meta and 'canon_target' in meta:
        column, row, heading = meta[mode]
        ball_cell = tuple(int(v) for v in meta['canon_target'])
        return _place(robot_node, ball_node, _cell_xy((int(column), int(row)), grid_size, cell),
                      _cell_xy(ball_cell, grid_size, cell), heading)

    # corner01, ...: just before an inside corner (written by eval/corner_starts.py as x,y,heading,ball_x,ball_y)
    if mode is not None and mode.startswith('corner') and mode in meta:
        x, y, heading, ball_x, ball_y = meta[mode]
        return _place(robot_node, ball_node, (x, y), (ball_x, ball_y), heading)

    rng = random.Random(seed)
    min_separation = grid_size * SPAWN_MIN_SEPARATION_FRACTION
    listed = meta.get('valid_cells')
    if listed is not None:
        valid_cells = [tuple(int(x) for x in pair.split(':')) for pair in listed.split('|')]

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
    heading = rng.uniform(-math.pi, math.pi)
    return _place(robot_node, ball_node, _cell_xy(start_cell, grid_size, cell),
                  _cell_xy(target_cell, grid_size, cell), heading)
