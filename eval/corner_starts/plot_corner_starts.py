"""Draw some mazes with their walls, inside corners (red), corner starts (blue arrows) and balls (green).
Run:  python eval/corner_starts/plot_corner_starts.py   ->  eval/corner_starts/corner_starts_example.png
"""
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

import maze_corners as mc
import make_corner_starts as mk

MAZES = ['test_maze_01', 'test_maze_02', 'train_maze_05', 'train_maze_13']

fig, axes = plt.subplots(1, 4, figsize=(16, 4.4))
for ax, name in zip(axes, MAZES):
    maze = mc.Maze(name)
    for x, y, hx, hy, angle in maze.boxes:
        c, s = math.cos(angle), math.sin(angle)
        corners = [(x + c * dx - s * dy, y + s * dx + c * dy) for dx, dy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
        ax.add_patch(Polygon(corners, color='0.35'))
    side = maze.n * maze.cell
    ax.plot([-side, 0, 0, -side, -side], [-side, -side, 0, 0, -side], color='0.35')
    for c in maze.inside_corners():
        ax.plot(c['x'], c['y'], 'r*', markersize=11)
    starts = mk.starts_of(maze)
    for st in starts:
        ax.arrow(st['x'], st['y'], 0.04 * math.cos(st['heading']), 0.04 * math.sin(st['heading']), color='tab:blue',
                 head_width=0.02, length_includes_head=True)
    for bx, by in {(st['ball_x'], st['ball_y']) for st in starts}:
        ax.plot(bx, by, 'go', markersize=6)
    ax.set_title(f'{name}: {len(starts)} starts', fontsize=9)
    ax.set_aspect('equal')
    ax.set_xlim(-side - 0.05, 0.05)
    ax.set_ylim(-side - 0.05, 0.05)
fig.tight_layout()
fig.savefig(os.path.join(mc.PROJECT, 'eval', 'corner_starts', 'corner_starts_example.png'), dpi=110)
