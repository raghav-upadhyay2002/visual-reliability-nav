"""Ground-truth (eval-only, never fed into navigation) distance from the
robot to the nearest wall surface, in meters -- computed directly from the
scene's actual Wall node geometry via the Supervisor API, not from the
robot's own (uncalibrated-units) proximity sensors.
"""

import math


def collect_wall_boxes(robot):
    """(x, y, half_size_x, half_size_y) for every interior Wall node in the
    scene, found once at startup by scanning the world's top-level nodes.
    Interior walls all live inside the single un-DEF'd Solid that also
    holds RectangleArena (see tools/generate_maze_world.py's WBT_HEADER)."""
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
            if child.getTypeName() != 'Wall':
                continue
            tx, ty, _ = child.getField('translation').getSFVec3f()
            sx, sy, _ = child.getField('size').getSFVec3f()
            boxes.append((tx, ty, sx / 2, sy / 2))
    return boxes


def nearest_wall_distance_m(robot_xy, wall_boxes, grid_size, cell_size):
    """Minimum Euclidean distance (m) from robot_xy to any interior wall's
    surface, or to the arena's own outer boundary."""
    x, y = robot_xy
    arena_size = grid_size * cell_size
    # RectangleArena is centered at (-arena_size/2, -arena_size/2) with that
    # floorSize (tools/generate_maze_world.py) -- so its bounds are exactly
    # [-arena_size, 0] on both axes.
    min_dist = min(x - (-arena_size), 0 - x, y - (-arena_size), 0 - y)

    for wx, wy, hx, hy in wall_boxes:
        dx = max(abs(x - wx) - hx, 0.0)
        dy = max(abs(y - wy) - hy, 0.0)
        d = math.hypot(dx, dy)
        if d < min_dist:
            min_dist = d

    return max(min_dist, 0.0)
