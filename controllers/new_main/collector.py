"""Simple training-data collector.

new_main.py runs collect() when the environment variable NAV_COLLECT is "1".
The robot does not drive. For every sample it:
  1. paints all walls one random colour and the floor another random colour,
  2. teleports the robot to a random spot in a corridor, facing a random direction,
  3. waits a few simulation steps so the camera shows the new view,
  4. saves the camera picture and its mask (the answer: which pixels are wall).

Output (one folder per maze):
    data/<maze>/images/0000.png ... 0469.png    camera pictures
    data/<maze>/masks/0000.png  ... 0469.png    white (255) = wall, black (0) = everything else

Test mazes are collected only with NAV_COLLECT=test (collect(..., test=True)). Their pictures go to a
separate folder, test_data/<maze>/, used only for the final score and never for training.

Running the same maze again gives the same pictures (the random numbers are seeded with the maze name).
"""

import colorsys
import math
import os
import random
import sys
import zlib

import cv2
import numpy as np

N_SAMPLES = 470       # pictures per maze
MIN_WALL = 0.045      # robot centre at least 4.5 cm from every wall (the robot radius is 3.7 cm)
NEAR_WALL = 0.15      # every second picture is taken at most 15 cm from a wall (that is where collisions happen)
SETTLE_STEPS = 3      # simulation steps to wait after a teleport before reading the camera

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(PROJECT, 'data')              # training and val mazes
TEST_DATA = os.path.join(PROJECT, 'test_data')    # test mazes, only for the final score


def find_walls_and_arena(robot):
    """Look through the whole scene and return every Wall and the RectangleArena (position, size, node)."""
    walls, arena = [], None

    def look_inside(node):
        nonlocal arena
        if node.getTypeName() == 'Wall':
            x, y, _ = node.getField('translation').getSFVec3f()
            size_x, size_y, _ = node.getField('size').getSFVec3f()
            _, _, axis_z, angle = node.getField('rotation').getSFRotation()
            walls.append(dict(node=node, x=x, y=y, size_x=size_x, size_y=size_y,
                              angle=angle if axis_z >= 0 else -angle))
        elif node.getTypeName() == 'RectangleArena':
            x, y, _ = node.getField('translation').getSFVec3f()
            size_x, size_y = node.getField('floorSize').getSFVec2f()
            arena = dict(node=node, x=x, y=y, size_x=size_x, size_y=size_y)
        children = node.getField('children')
        if children is not None:
            for i in range(children.getCount()):
                look_inside(children.getMFNode(i))

    top = robot.getRoot().getField('children')
    for i in range(top.getCount()):
        look_inside(top.getMFNode(i))
    return walls, arena


def distance_to_nearest_wall(x, y, walls, arena):
    """Metres from point (x, y) to the closest wall surface or arena edge."""
    best = min(x - (arena['x'] - arena['size_x'] / 2), (arena['x'] + arena['size_x'] / 2) - x,
               y - (arena['y'] - arena['size_y'] / 2), (arena['y'] + arena['size_y'] / 2) - y)
    for w in walls:
        # turn the point into the wall's own frame, then measure the distance to the wall's rectangle
        dx, dy = x - w['x'], y - w['y']
        c, s = math.cos(-w['angle']), math.sin(-w['angle'])
        local_x, local_y = dx * c - dy * s, dx * s + dy * c
        out_x = max(abs(local_x) - w['size_x'] / 2, 0.0)
        out_y = max(abs(local_y) - w['size_y'] / 2, 0.0)
        best = min(best, math.hypot(out_x, out_y))
    return max(best, 0.0)


def corridor_cells(robot_node):
    """Rectangles (x0, x1, y0, y1) of the corridor cells, read from the robot's customData.
    Used only to choose where to take pictures; the robot never sees this while driving."""
    info = dict(item.split('=', 1) for item in robot_node.getField('customData').getSFString().split(';') if '=' in item)
    grid, cell = int(info['grid_size']), float(info['cell_size'])
    cells = []
    for text in info['valid_cells'].split('|'):
        col, row = (int(v) for v in text.split(':'))
        cells.append((-(col + 1) * cell, -col * cell, -(grid - row) * cell, -(grid - 1 - row) * cell))
    return cells


def random_colour(rng):
    """A random colour that is not red (red belongs to the target ball)."""
    while True:
        hue, sat, val = rng.random(), rng.uniform(0.0, 0.9), rng.uniform(0.3, 0.95)
        near_red = min(hue, 1.0 - hue) * 360 < 30
        if near_red and sat > 0.25:
            continue
        return list(colorsys.hsv_to_rgb(hue, sat, val))


def set_colour(node, appearance_field, rgb):
    """Paint one appearance. Textured ones use colorOverride, plain ones baseColor."""
    appearance = node.getField(appearance_field).getSFNode()
    for name in ('colorOverride', 'baseColor'):
        field = appearance.getField(name)
        if field is not None:
            field.setSFColor(rgb)
            return


def random_spot(rng, cells, walls, arena, near):
    """A random (x, y) inside a corridor cell, at least MIN_WALL from walls (and at most NEAR_WALL if near=True)."""
    while True:
        x0, x1, y0, y1 = rng.choice(cells)
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        d = distance_to_nearest_wall(x, y, walls, arena)
        if d < MIN_WALL:
            continue
        if near and d > NEAR_WALL:
            continue
        return x, y


def collect(robot, time_step, test=False):
    maze = os.path.splitext(os.path.basename(robot.getWorldPath()))[0]
    if maze.startswith('test') and not test:
        print('collector: this is a test maze. Use NAV_COLLECT=test to collect it into test_data/')
        sys.exit(1)
    if test and not maze.startswith('test'):
        print('collector: NAV_COLLECT=test is only for test mazes. Use NAV_COLLECT=1 for this maze')
        sys.exit(1)
    folder = os.path.join(TEST_DATA if test else DATA, maze)
    if os.path.exists(folder):
        print(f'collector: {folder} already exists. Delete it first if you want to collect again.')
        sys.exit(1)
    os.makedirs(os.path.join(folder, 'images'))
    os.makedirs(os.path.join(folder, 'masks'))

    camera = robot.getDevice('camera')
    camera.enable(time_step)
    camera.recognitionEnable(time_step)
    camera.enableRecognitionSegmentation()
    width, height = camera.getWidth(), camera.getHeight()
    for name in ('left wheel motor', 'right wheel motor'):     # the robot stands still the whole time
        motor = robot.getDevice(name)
        motor.setPosition(float('inf'))
        motor.setVelocity(0.0)

    me = robot.getSelf()
    translation, rotation = me.getField('translation'), me.getField('rotation')
    z = translation.getSFVec3f()[2]
    walls, arena = find_walls_and_arena(robot)
    cells = corridor_cells(me)
    rng = random.Random(zlib.crc32(maze.encode('utf-8')))
    print(f'collector: {maze}, {N_SAMPLES} pictures -> {folder}')

    saved = 0
    while saved < N_SAMPLES:
        # 1. random colours (walls and arena border get the same colour)
        wall_rgb, floor_rgb = random_colour(rng), random_colour(rng)
        for w in walls:
            set_colour(w['node'], 'appearance', wall_rgb)
        set_colour(arena['node'], 'wallAppearance', wall_rgb)
        set_colour(arena['node'], 'floorAppearance', floor_rgb)

        # 2. random spot and direction (every second picture near a wall)
        x, y = random_spot(rng, cells, walls, arena, near=(saved % 2 == 0))
        heading = rng.uniform(0.0, 2.0 * math.pi)
        translation.setSFVec3f([x, y, z])
        rotation.setSFRotation([0, 0, 1, heading])
        me.resetPhysics()

        # 3. wait for the camera
        for _ in range(SETTLE_STEPS):
            if robot.step(time_step) == -1:
                sys.exit(0)
        px, py, _ = me.getPosition()
        if math.hypot(px - x, py - y) > 0.005:      # physics pushed the robot away: skip this one
            continue

        # 4. save picture and mask. Webots gives BGRA bytes; we keep BGR (what cv2.imwrite expects).
        picture = np.frombuffer(camera.getImage(), np.uint8).reshape(height, width, 4)[:, :, :3]
        segmentation = np.frombuffer(camera.getRecognitionSegmentationImage(), np.uint8).reshape(height, width, 4)
        b, g, r = segmentation[:, :, 0], segmentation[:, :, 1], segmentation[:, :, 2]
        is_wall = (r == 255) & (g == 0) & (b == 0)          # walls are pure red in the segmentation picture
        mask = np.where(is_wall, 255, 0).astype(np.uint8)
        cv2.imwrite(os.path.join(folder, 'images', f'{saved:04d}.png'), np.ascontiguousarray(picture))
        cv2.imwrite(os.path.join(folder, 'masks', f'{saved:04d}.png'), mask)
        saved += 1
        if saved % 50 == 0:
            print(f'collector: {saved} / {N_SAMPLES}')

    print(f'collector: done, {saved} pictures in {folder}')
    robot.simulationQuit(0)
    sys.exit(0)
