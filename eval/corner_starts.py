"""Make the "corner starts": start positions just before an inside corner, written into the world files.

    python eval/corner_starts.py              rewrite the corner entries of all worlds (safe to repeat)
    python eval/corner_starts.py --dry-run    only print how many each maze gets

An inside corner is the wall tip on the inside of a bend: most close calls happen there. For every inside corner and
both ways of approaching it, the robot starts in the corridor before the corner:
    distance   0.30 / 0.55 / 0.80 m before the point where it enters the corner cell (shortened if the straight
               corridor is shorter; a corridor under 0.30 m + 0.12 m for the far wall gives no start)
    heading    straight, or 0.3 rad (17 degrees) towards / away from the inside of the bend,
    sideways   with a 3 cm shift in the same direction (0 when the heading is straight)
The ball is 1-2 cells beyond the corner, so one run is: approach, turn the corner, find the ball.

Each start is one entry in the robot's customData: cornerNN=x,y,heading,ball_x,ball_y (metres, radians). The
controller reads it when NAV_START=cornerNN; eval/nav_eval.py --starts corner runs them.
"""

import math
import os
import re
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, 'eval'))
sys.path.insert(1, os.path.join(PROJECT, 'controllers', 'maze_robot'))
from routes import parse_wall_boxes, read_custom_data      # noqa: E402
from scene import nearest_wall_distance_m                  # noqa: E402  (the judge's own distance rule)

WORLDS = os.path.join(PROJECT, 'worlds')
DISTANCES = [0.30, 0.55, 0.80]                       # m before the corner
OFFSETS = [(0.0, 0.0), (0.3, 0.03), (-0.3, -0.03)]   # (heading offset rad, sideways shift m), + = into the bend
FAR_WALL_MARGIN = 0.12                               # m kept free behind the start
MIN_CLEARANCE = 0.07                                 # m from the start to any wall (a start must not be a close call)
BALL_CELLS_BEYOND = 2
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]      # (column, row); column + goes to -x, row + goes to +y


class Maze:
    """Mazes are grids of cells; only `valid_cells` are corridor, and walls sit on cell boundaries."""

    def __init__(self, path):
        self.path = path
        with open(path, encoding='utf-8') as f:
            text = f.read()
        meta = read_custom_data(text)
        self.n, self.cell = int(meta['grid_size']), float(meta['cell_size'])
        self.valid = {tuple(int(v) for v in pair.split(':')) for pair in meta['valid_cells'].split('|')}
        self.boxes = parse_wall_boxes(text)

    def centre(self, col, row):
        return -(col + 0.5) * self.cell, -(self.n * self.cell) + self.cell * (row + 0.5)

    def in_wall(self, x, y):
        for wx, wy, hx, hy, angle in self.boxes:
            ox, oy = x - wx, y - wy
            cos_a, sin_a = math.cos(-angle), math.sin(-angle)
            if abs(ox * cos_a - oy * sin_a) <= hx and abs(ox * sin_a + oy * cos_a) <= hy:
                return True
        return False

    def wall_between(self, a, b):
        """a wall between neighbouring cells (outside the grid counts as wall)"""
        if not all(0 <= v < self.n for v in (*a, *b)):
            return True
        (ax, ay), (bx, by) = self.centre(*a), self.centre(*b)
        return self.in_wall((ax + bx) / 2, (ay + by) / 2)

    def is_open(self, a, b):
        return a in self.valid and b in self.valid and not self.wall_between(a, b)

    def inside_corners(self):
        """(cell, d1, d2): the cell has open neighbours in the perpendicular directions d1 and d2, and the diagonal
        cell is walled off from both of them"""
        corners = []
        for cell in sorted(self.valid):
            for d1 in DIRECTIONS:
                for d2 in DIRECTIONS:
                    if d1 >= d2 or d1[0] * d2[0] + d1[1] * d2[1] != 0:      # each perpendicular pair once
                        continue
                    n1, n2 = step(cell, d1), step(cell, d2)
                    diagonal = step(n1, d2)
                    if (self.is_open(cell, n1) and self.is_open(cell, n2)
                            and self.wall_between(n1, diagonal) and self.wall_between(n2, diagonal)):
                        corners.append((cell, d1, d2))
        return corners

    def straight_length(self, cell, back):
        """how far (m) the straight corridor runs behind the corner cell, from the boundary where the robot enters it"""
        count = 0
        while self.is_open(cell, step(cell, back)):
            cell = step(cell, back)
            count += 1
        return count * self.cell

    def ball_after(self, cell, exit_direction):
        """centre of the cell 1-2 steps beyond the corner cell"""
        for _ in range(BALL_CELLS_BEYOND):
            if not self.is_open(cell, step(cell, exit_direction)):
                break
            cell = step(cell, exit_direction)
        return self.centre(*cell)


def step(cell, direction):
    return cell[0] + direction[0], cell[1] + direction[1]


def starts_of(maze):
    """all corner starts of a maze as customData entries, ordered so that the first few already differ in corner and offset"""
    candidates = []
    for corner_index, (cell, d1, d2) in enumerate(maze.inside_corners()):
        for approach_index, (back, exit_direction) in enumerate([(d1, d2), (d2, d1)]):
            cx, cy = maze.centre(*cell)
            bx, by = -back[0], back[1]                          # unit vector pointing back along the corridor
            ex, ey = -exit_direction[0], exit_direction[1]      # towards the exit = into the bend
            tx, ty = -bx, -by                                   # travel direction
            turn = 1.0 if tx * ey - ty * ex > 0 else -1.0       # + = the bend turns left
            longest = maze.straight_length(cell, back) - FAR_WALL_MARGIN
            ball_x, ball_y = maze.ball_after(cell, exit_direction)
            seen, combo = set(), 0
            for distance in DISTANCES:
                s = min(distance, longest)
                if s < DISTANCES[0] - 1e-9:
                    continue
                for heading_offset, sideways in OFFSETS:
                    key = (round(s, 3), heading_offset, sideways)
                    if key in seen:
                        continue
                    seen.add(key)
                    x = cx + bx * (maze.cell / 2 + s) + ex * sideways
                    y = cy + by * (maze.cell / 2 + s) + ey * sideways
                    if nearest_wall_distance_m((x, y), maze.boxes, maze.n, maze.cell) < MIN_CLEARANCE:
                        continue
                    heading = math.atan2(ty, tx) + heading_offset * turn
                    heading = math.atan2(math.sin(heading), math.cos(heading))
                    candidates.append(((combo, corner_index, approach_index), f'{x:.4f},{y:.4f},{heading:.4f},{ball_x:.4f},{ball_y:.4f}'))
                    combo += 1
    candidates.sort(key=lambda item: item[0])
    return [f'corner{number:02d}={values}' for number, (_, values) in enumerate(candidates, start=1)]


def write_world(path, entries):
    """replace the corner entries in the customData of a world file (bytes in, bytes out: line endings stay)"""
    with open(path, 'rb') as f:
        data = f.read().decode('utf-8')
    match = re.search(r'(customData\s+")([^"]*)(")', data)
    parts = [p for p in match.group(2).split(';') if p and not re.match(r'corner\d+=', p)] + entries
    data = data[:match.start()] + match.group(1) + ';'.join(parts) + match.group(3) + data[match.end():]
    with open(path, 'wb') as f:
        f.write(data.encode('utf-8'))


def main():
    dry = '--dry-run' in sys.argv
    total = 0
    for name in sorted(os.listdir(WORLDS)):
        if not name.endswith('.wbt'):
            continue
        maze = Maze(os.path.join(WORLDS, name))
        entries = starts_of(maze)
        total += len(entries)
        print(f'{name[:-4]:15s} {len(entries):3d} corner starts')
        if not dry:
            write_world(maze.path, entries)
    print(f'{total} corner starts' + (' (dry run: nothing written)' if dry else ' written into the world files'))


if __name__ == '__main__':
    main()
