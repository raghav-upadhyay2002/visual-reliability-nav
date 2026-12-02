"""Read a maze's wall layout from its world file and find its inside corners.

Mazes are grids of cells. Only the cells in `valid_cells` are corridor; walls sit on cell boundaries.
Cell (col, row) has its centre at  x = -(col + 0.5) * cell,  y = -(n * cell) + cell * (row + 0.5)
(the same rule as controllers/new_main/spawn.py).

Words used here (all seen from the corridor, in plain x / y metres):
    inside corner  a convex wall corner: the tip of the wall on the INSIDE of a bend. Around that grid vertex
                   three of the four cells are open to each other in an L (the cell C, and its open neighbours
                   N1 and N2), and the diagonal cell D is walled off from both N1 and N2.
                   A robot turning the bend cuts close to this tip.
    outside corner the concave corner: a cell corner where both walls of the cell meet (a pocket).

Run this file to print the inside corners of all 20 mazes and to check the 29 close-call hotspots
(eval/close_call_analysis/hotspots.csv) against them:
    python eval/corner_starts/maze_corners.py
"""

import math
import os
import re
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PROJECT, 'controllers', 'new_main'))
from wall_geometry import nearest_wall_distance_m      # noqa: E402  (the judge's own distance rule)

WORLD_FOLDERS = ['testing_worlds', 'training_worlds']
WALL_THICKNESS = 0.05


def world_path(maze):
    folder = 'testing_worlds' if maze.startswith('test_') else 'training_worlds'
    return os.path.join(PROJECT, folder, maze + '.wbt')


def all_mazes():
    names = []
    for folder in WORLD_FOLDERS:
        names += [f[:-4] for f in sorted(os.listdir(os.path.join(PROJECT, folder))) if f.endswith('.wbt')]
    return names


def read_custom_data(text):
    """The E-puck's customData string 'key=value;key=value' as a dict of raw strings."""
    raw = re.search(r'customData\s+"([^"]*)"', text).group(1)
    return dict(item.split('=', 1) for item in raw.split(';') if '=' in item)


class Maze:
    def __init__(self, name):
        self.name = name
        self.path = world_path(name)
        with open(self.path, encoding='utf-8') as f:
            self.text = f.read()
        self.meta = read_custom_data(self.text)
        self.n = int(self.meta['grid_size'])
        self.cell = float(self.meta['cell_size'])
        self.valid = {tuple(int(v) for v in pair.split(':')) for pair in self.meta['valid_cells'].split('|')}
        self.boxes = self.read_wall_boxes()

    # ---- walls ----
    def read_wall_boxes(self):
        """(x, y, half_x, half_y, angle) of every interior Wall node (same tuples as wall_geometry.py)."""
        boxes = []
        for chunk in self.text.split('Wall {')[1:]:
            head = chunk[:600]
            tx, ty, _ = (float(v) for v in re.search(r'translation\s+(\S+)\s+(\S+)\s+(\S+)', head).groups())
            ax, ay, az, angle = (float(v) for v in re.search(r'rotation\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)', head).groups())
            sx, sy, _ = (float(v) for v in re.search(r'size\s+(\S+)\s+(\S+)\s+(\S+)', head).groups())
            boxes.append((tx, ty, sx / 2, sy / 2, angle if az >= 0 else -angle))
        return boxes

    def clearance(self, x, y):
        """distance (m) from a point to the nearest wall surface, as the run judge measures it"""
        return nearest_wall_distance_m((x, y), self.boxes, self.n, self.cell)

    def in_wall(self, x, y):
        for wx, wy, hx, hy, angle in self.boxes:
            ox, oy = x - wx, y - wy
            c, s = math.cos(-angle), math.sin(-angle)
            lx, ly = ox * c - oy * s, ox * s + oy * c
            if abs(lx) <= hx and abs(ly) <= hy:
                return True
        return False

    # ---- cells ----
    def centre(self, col, row):
        return -(col + 0.5) * self.cell, -(self.n * self.cell) + self.cell * (row + 0.5)

    def is_valid(self, col, row):
        return (col, row) in self.valid

    def wall_between(self, a, b):
        """True if there is a wall between neighbouring cells a and b (outside the grid counts as wall)."""
        if not (0 <= b[0] < self.n and 0 <= b[1] < self.n and 0 <= a[0] < self.n and 0 <= a[1] < self.n):
            return True
        (ax, ay), (bx, by) = self.centre(*a), self.centre(*b)
        return self.in_wall((ax + bx) / 2, (ay + by) / 2)

    def is_open(self, a, b):
        return self.is_valid(*a) and self.is_valid(*b) and not self.wall_between(a, b)

    def step(self, cell, direction, count=1):
        """The cell `count` steps away in a direction ('dc, dr' pair)."""
        return cell[0] + direction[0] * count, cell[1] + direction[1] * count

    def direction_xy(self, direction):
        """unit vector in x, y for a (dcol, drow) direction (column + goes to -x, row + goes to +y)"""
        return -direction[0], direction[1]

    # ---- corners ----
    def inside_corners(self):
        """List of dicts: cell C, the directions d1 and d2 of its two open neighbours, the corner point."""
        corners = []
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for cell in sorted(self.valid):
            for d1 in directions:
                for d2 in directions:
                    if d1 >= d2 or d1[0] * d2[0] + d1[1] * d2[1] != 0:      # each perpendicular pair once
                        continue
                    n1, n2 = self.step(cell, d1), self.step(cell, d2)
                    diagonal = (cell[0] + d1[0] + d2[0], cell[1] + d1[1] + d2[1])
                    if not (self.is_open(cell, n1) and self.is_open(cell, n2)):
                        continue
                    if not (self.wall_between(n1, diagonal) and self.wall_between(n2, diagonal)):
                        continue
                    cx, cy = self.centre(*cell)
                    (x1, y1), (x2, y2) = self.direction_xy(d1), self.direction_xy(d2)
                    open_sides = sum(self.is_open(cell, self.step(cell, d)) for d in directions)
                    corners.append(dict(maze=self.name, cell=cell, d1=d1, d2=d2,
                                        x=cx + (x1 + x2) * self.cell / 2, y=cy + (y1 + y2) * self.cell / 2,
                                        kind='bend' if open_sides == 2 else 'junction'))
        return corners

    def outside_corners(self):
        """Points where two walls of an open cell meet (concave pockets), one per cell corner."""
        points = []
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for cell in sorted(self.valid):
            for d1 in directions:
                for d2 in directions:
                    if d1 >= d2 or d1[0] * d2[0] + d1[1] * d2[1] != 0:
                        continue
                    if self.wall_between(cell, self.step(cell, d1)) and self.wall_between(cell, self.step(cell, d2)):
                        cx, cy = self.centre(*cell)
                        (x1, y1), (x2, y2) = self.direction_xy(d1), self.direction_xy(d2)
                        points.append((cx + (x1 + x2) * self.cell / 2, cy + (y1 + y2) * self.cell / 2))
        return points

    def corridor_area_near(self, points, radius, step=0.02):
        """Share of the open floor (cell squares of valid cells, 2 cm grid, at least 4 cm from walls)
        that lies within `radius` of any of the points. A 'what if the close calls were random' baseline."""
        near = total = 0
        for col, row in self.valid:
            cx, cy = self.centre(col, row)
            k = int(self.cell / step)
            for i in range(k):
                for j in range(k):
                    x, y = cx - self.cell / 2 + (i + 0.5) * step, cy - self.cell / 2 + (j + 0.5) * step
                    if self.clearance(x, y) < 0.04:
                        continue
                    total += 1
                    if any(math.hypot(x - px, y - py) < radius for px, py in points):
                        near += 1
        return near, total


def main():
    import pandas as pd

    mazes = [Maze(name) for name in all_mazes()]
    print('inside corners per maze (bend = cell with exactly 2 open sides, junction = 3 or more):')
    corners = {}
    for m in mazes:
        corners[m.name] = m.inside_corners()
        bends = sum(c['kind'] == 'bend' for c in corners[m.name])
        print(f'  {m.name}: cell {m.cell} m, {len(m.valid)} cells, {len(m.boxes)} wall pieces, '
              f'{len(corners[m.name])} inside corners ({bends} bends, {len(corners[m.name]) - bends} junction)')
    total = sum(len(v) for v in corners.values())
    print(f'  total: {total} inside corners in {len(mazes)} mazes')

    radius = 0.25
    hotspots = pd.read_csv(os.path.join(PROJECT, 'eval', 'close_call_analysis', 'hotspots.csv'))
    events = pd.read_csv(os.path.join(PROJECT, 'eval', 'close_call_analysis', 'close_calls.csv'))
    by_name = {m.name: m for m in mazes}

    def nearest(points, x, y):
        return min((math.hypot(x - px, y - py) for px, py in points), default=math.inf)

    inside_pts = {name: [(c['x'], c['y']) for c in cs] for name, cs in corners.items()}
    outside_pts = {m.name: m.outside_corners() for m in mazes}
    h_in = [nearest(inside_pts[h.world], h.x, h.y) for h in hotspots.itertuples()]
    h_out = [nearest(outside_pts[h.world], h.x, h.y) for h in hotspots.itertuples()]
    print(f'\nhotspots (close-call places, {len(hotspots)}): within {radius * 100:.0f} cm of an inside corner: '
          f'{sum(d < radius for d in h_in)}; of an outside corner: {sum(d < radius for d in h_out)}; '
          f'of either: {sum(min(a, b) < radius for a, b in zip(h_in, h_out))}')
    print(f'   median distance to the nearest inside corner: {sorted(h_in)[len(h_in) // 2] * 100:.0f} cm')
    e_in = [nearest(inside_pts[e.world], e.x_at_min, e.y_at_min) for e in events.itertuples()]
    print(f'all {len(events)} close-call events: within {radius * 100:.0f} cm of an inside corner: {sum(d < radius for d in e_in)}')

    near = total_area = 0
    for m in mazes:
        a, b = m.corridor_area_near(inside_pts[m.name], radius)
        near, total_area = near + a, total_area + b
    print(f'chance baseline: {100 * near / total_area:.0f}% of the open floor (pooled over the mazes) is within '
          f'{radius * 100:.0f} cm of an inside corner')
    print('\nhotspot list (distance to the nearest inside corner, cm):')
    for h, d in zip(hotspots.itertuples(), h_in):
        print(f'  {h.world:14s} events {h.events:2d}  {d * 100:5.1f}')


if __name__ == '__main__':
    main()
