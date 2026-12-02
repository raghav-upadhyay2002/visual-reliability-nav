"""Make "corner starts": start positions just before an inside corner, and write them into the world files.

For every inside corner (see maze_corners.py) and for both ways of approaching it, the robot starts in the
corridor BEFORE the corner, facing along the corridor:
    s        distance before the corner, 0.30 / 0.55 / 0.80 m. It is measured along the corridor from the point
             where the robot would enter the corner cell, and shortened if the straight corridor is not that long
             (corridors shorter than 0.30 m + 0.12 m for the far wall give no start).
    heading  straight, or turned 0.3 rad (17 degrees) towards / away from the inside of the bend
    sideways shifted 3 cm towards / away from the inside of the bend (0 when the heading is straight)
The ball is put 1-2 cells beyond the corner (around the bend), so one run = approach, turn the corner, find the ball.

Each start becomes one entry in the E-puck's customData in the world file:
    corner01=x,y,heading,ball_x,ball_y        (metres and radians, world coordinates)
controllers/new_main/spawn.py reads it when NAV_START=corner01. Running this script again replaces
the old corner entries, so it is safe to repeat. Only the customData line of each .wbt changes.

Run:   python eval/corner_starts/make_corner_starts.py            (writes the 20 world files + corner_starts.csv)
       python eval/corner_starts/make_corner_starts.py --dry-run  (only prints and writes the csv)
"""

import csv
import math
import os
import re
import sys

import maze_corners as mc

DISTANCES = [0.30, 0.55, 0.80]                  # m before the corner
OFFSETS = [(0.0, 0.0), (0.3, 0.03), (-0.3, -0.03)]   # (heading offset rad, sideways shift m), + = towards the inside of the bend
FAR_WALL_MARGIN = 0.12                          # m kept free behind the start
MIN_CLEARANCE = 0.07                            # m from the start to any wall (a start must not be a close call)
BALL_CELLS_BEYOND = 2                           # ball up to this many cells beyond the corner cell


def straight_length(maze, cell, back):
    """How far (m) the straight corridor runs behind the corner cell, in direction `back`
    (counted from the cell boundary where the robot enters the corner cell)."""
    count, previous = 0, cell
    while True:
        nxt = maze.step(previous, back)
        if not maze.is_open(previous, nxt):
            return count * maze.cell
        count += 1
        previous = nxt


def approaches_of(maze, corner):
    """The two ways to drive into one inside corner: (direction back along the corridor, direction of the exit)."""
    return [(corner['d1'], corner['d2']), (corner['d2'], corner['d1'])]


def ball_after(maze, cell, exit_direction):
    """Centre of the cell 1-2 steps beyond the corner cell, in the exit direction."""
    ball_cell, previous = cell, cell
    for _ in range(BALL_CELLS_BEYOND):
        nxt = maze.step(previous, exit_direction)
        if not maze.is_open(previous, nxt):
            break
        ball_cell = previous = nxt
    return maze.centre(*ball_cell)


def starts_of(maze):
    """All corner starts of a maze, ordered so that the first few already differ in corner and in offset."""
    corners = maze.inside_corners()
    candidates = []
    for corner_index, corner in enumerate(corners):
        for approach_index, (back, exit_direction) in enumerate(approaches_of(maze, corner)):
            cx, cy = maze.centre(*corner['cell'])
            bx, by = maze.direction_xy(back)                 # unit vector pointing back along the corridor
            ex, ey = maze.direction_xy(exit_direction)       # unit vector of the exit (= towards the inside of the bend)
            tx, ty = -bx, -by                                # travel direction
            turn_sign = 1.0 if tx * ey - ty * ex > 0 else -1.0     # + = the bend turns left
            max_s = straight_length(maze, corner['cell'], back) - FAR_WALL_MARGIN
            ball = ball_after(maze, corner['cell'], exit_direction)
            seen = set()
            combo_index = 0
            for distance in DISTANCES:
                s = min(distance, max_s)
                if s < DISTANCES[0] - 1e-9:
                    continue                                 # corridor too short for a start 0.30 m before the corner
                for heading_offset, sideways in OFFSETS:
                    key = (round(s, 3), heading_offset, sideways)
                    if key in seen:
                        continue
                    seen.add(key)
                    x = cx + bx * (maze.cell / 2 + s) + ex * sideways
                    y = cy + by * (maze.cell / 2 + s) + ey * sideways
                    heading = math.atan2(ty, tx) + heading_offset * turn_sign
                    clearance = maze.clearance(x, y)
                    if clearance < MIN_CLEARANCE:
                        continue
                    candidates.append(dict(order=(combo_index, corner_index, approach_index), maze=maze.name,
                                           corner_cell=f'{corner["cell"][0]}:{corner["cell"][1]}', kind=corner['kind'],
                                           approach=approach_index, s=round(s, 3), heading_offset=heading_offset,
                                           sideways=sideways, x=x, y=y,
                                           heading=math.atan2(math.sin(heading), math.cos(heading)),
                                           ball_x=ball[0], ball_y=ball[1], start_clearance=clearance,
                                           corner_x=corner['x'], corner_y=corner['y']))
                    combo_index += 1
    candidates.sort(key=lambda c: c['order'])
    for number, c in enumerate(candidates, start=1):
        c['name'] = f'corner{number:02d}'
    return candidates


def entry_text(c):
    return f'{c["name"]}={c["x"]:.4f},{c["y"]:.4f},{c["heading"]:.4f},{c["ball_x"]:.4f},{c["ball_y"]:.4f}'


def write_world(maze, starts):
    """Replace the corner entries in the customData of the world file (bytes in, bytes out: line endings stay)."""
    with open(maze.path, 'rb') as f:
        data = f.read().decode('utf-8')
    match = re.search(r'(customData\s+")([^"]*)(")', data)
    parts = [p for p in match.group(2).split(';') if p and not re.match(r'corner\d+=', p)]
    parts += [entry_text(c) for c in starts]
    data = data[:match.start()] + match.group(1) + ';'.join(parts) + match.group(3) + data[match.end():]
    with open(maze.path, 'wb') as f:
        f.write(data.encode('utf-8'))


def main():
    dry = '--dry-run' in sys.argv
    rows = []
    print('maze            inside corners  corner starts')
    for name in mc.all_mazes():
        maze = mc.Maze(name)
        starts = starts_of(maze)
        rows += starts
        print(f'{name:15s} {len(maze.inside_corners()):8d} {len(starts):14d}')
        if not dry:
            write_world(maze, starts)
    fields = ['maze', 'name', 'corner_cell', 'kind', 'approach', 's', 'heading_offset', 'sideways', 'x', 'y', 'heading',
              'ball_x', 'ball_y', 'start_clearance', 'corner_x', 'corner_y']
    with open(os.path.join(mc.PROJECT, 'eval', 'corner_starts', 'corner_starts.csv'), 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    print(f'{len(rows)} corner starts in total' + (' (dry run: world files not changed)' if dry else ' written into the world files'))


if __name__ == '__main__':
    main()
