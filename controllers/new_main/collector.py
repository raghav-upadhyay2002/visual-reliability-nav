"""Training-data collector. new_main.py calls collect() when COLLECT = True.

The robot does NOT drive. For each sample it recolours the maze at random, teleports to a random free spot facing a
random direction, waits for the camera to update, and saves the camera picture, its segmentation mask and one row of
information. After N_CORRIDOR + N_OFF_CORRIDOR samples it quits Webots.

One folder per maze per run:  controllers/new_main/logs/collect_<world>_<date>_<time>/
    images/000000.png ...   camera picture
    masks/000000.png ...    segmentation of the same picture (same number): wall red, floor green, ball blue, rest black
    samples.csv             one row per sample
    run_info.json           world, split, seed, settings, git commit, counts, timing, how the run ended

samples.csv columns:
    sample, world, split, x, y, heading_rad, nearest_wall_m, near_wall, in_corridor, wall_rgb, floor_rgb, image, mask
x, y, heading_rad (0..2pi) and nearest_wall_m are the pose read back AFTER the settle steps; near_wall = 1 when
nearest_wall_m <= NEAR_MAX_M (measured, so an "anywhere" sample can be near too); in_corridor = 1 when the sample was
placed in a corridor cell, 0 when in a non-corridor cell (the class it was drawn from). wall_rgb / floor_rgb = the colour written into the appearance fields ("r g b", 0..1);
for textured appearances (colorOverride) that tints the texture, it is not the final pixel colour.
Pose and distance columns are for analysis only, never model input.

Where the robot is put: N_CORRIDOR (400) samples in a random spot inside a corridor cell (the world's valid_cells, read from
the E-puck's customData) plus N_OFF_CORRIDOR (70) in non-corridor cells, as separate counts, so a "without off-corridor"
model can train on exactly the corridor samples and a "with" model on a fixed mix of the same total size. Within each
class, NEAR_FRACTION (half) are drawn 4.5-15 cm from a wall and the other half anywhere in the cell (at least 4.5 cm from
a wall). The counts are exact (see _schedule), and the 4.5 cm wall limit applies everywhere.
Which worlds may be collected is decided by splits.json (train / val). The test split and unknown worlds are refused.
Seed = zlib.crc32(world name), so running a maze again gives the same samples.
"""

import colorsys
import csv
import json
import math
import os
import random
import subprocess
import sys
import time
import zlib
from collections import Counter

import cv2
import numpy as np

# ---- settings (also written into every run_info.json) ----
N_CORRIDOR = int(os.environ.get('COLLECT_CORRIDOR', '400'))          # samples placed in corridor cells
N_OFF_CORRIDOR = int(os.environ.get('COLLECT_OFF_CORRIDOR', '70'))   # samples placed in non-corridor cells (the env vars are only for small test runs)
N_SAMPLES = N_CORRIDOR + N_OFF_CORRIDOR
SETTLE_STEPS = 3             # Robot.step() calls after a teleport before the camera is read
MAX_MOVE_M = 0.005           # robot moved more than this after the teleport -> physics pushed it -> skip the sample
MIN_WALL_M = 0.045           # robot centre at least this far from any wall (robot radius is 0.037 m)
NEAR_MAX_M = 0.15            # "near" samples are drawn MIN_WALL_M..NEAR_MAX_M from a wall; the others anywhere (>= MIN_WALL_M)
NEAR_FRACTION = 0.5          # share of each class (corridor / off-corridor) drawn in the near band
SAT_MAX = 0.9                # random HSV: any hue, saturation 0..SAT_MAX, value VAL_MIN..VAL_MAX
VAL_MIN, VAL_MAX = 0.3, 0.95
RED_HUE_DEG, RED_MIN_SAT = 30, 0.25    # redraw hues within RED_HUE_DEG of red if saturation > RED_MIN_SAT (red is the ball's)
MAX_POSE_TRIES = 20000       # random points tried per sample before giving up on it
MAX_ATTEMPT_FACTOR = 5       # stop after N_SAMPLES * this many attempts even if samples are still missing
INFO_EVERY = 25              # run_info.json is refreshed every this many samples
QUIT_WHEN_DONE = True        # Robot.simulationQuit(0) at the end (batch runs); False leaves Webots open with the robot idle

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_ROOT = os.path.join(HERE, 'logs')
SPLITS_FILE = os.path.join(HERE, 'splits.json')
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
COLUMNS = ['sample', 'world', 'split', 'x', 'y', 'heading_rad', 'nearest_wall_m', 'near_wall', 'in_corridor',
           'wall_rgb', 'floor_rgb', 'image', 'mask']


def _split_of(world):
    with open(SPLITS_FILE, encoding='utf-8') as f:
        for split, worlds in json.load(f).items():
            if world in worlds:
                return split
    return None


def _write_json_atomic(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, default=str)
    os.replace(tmp, path)


def _git():
    def run(args):
        return subprocess.run(['git'] + args, cwd=REPO_ROOT, capture_output=True, text=True, timeout=10,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout.strip()
    try:
        status = run(['status', '--porcelain']).splitlines()
        return dict(commit=run(['rev-parse', 'HEAD']), branch=run(['rev-parse', '--abbrev-ref', 'HEAD']),
                    dirty=bool(status), changed_files=[s.strip() for s in status])
    except Exception as e:                                  # git not on PATH inside Webots
        return dict(commit=None, branch=None, dirty=None, error=repr(e))


def _webots_version():
    home = os.environ.get('WEBOTS_HOME') or r'C:\Program Files\Webots'
    try:
        with open(os.path.join(home, 'resources', 'version.txt'), encoding='utf-8') as f:
            return f.read().strip()
    except OSError:
        return None


def _scan_scene(robot):
    """Every Wall node and the RectangleArena: geometry for the distance maths plus the node, to recolour it."""
    walls, arena = [], None

    def walk(node):
        nonlocal arena
        type_name = node.getTypeName()
        if type_name == 'Wall':
            tx, ty, _ = node.getField('translation').getSFVec3f()
            sx, sy, _sz = node.getField('size').getSFVec3f()
            _ax, _ay, az, angle = node.getField('rotation').getSFRotation()
            walls.append(dict(node=node, x=tx, y=ty, size_x=sx, size_y=sy, angle_rad=angle if az >= 0 else -angle))
        elif type_name == 'RectangleArena':
            tx, ty, _ = node.getField('translation').getSFVec3f()
            fx, fy = node.getField('floorSize').getSFVec2f()
            arena = dict(node=node, center_x=tx, center_y=ty, size_x=fx, size_y=fy)
        children = node.getField('children')
        if children is not None:
            for i in range(children.getCount()):
                walk(children.getMFNode(i))

    root_children = robot.getRoot().getField('children')
    for i in range(root_children.getCount()):
        walk(root_children.getMFNode(i))
    return walls, arena


def _nearest_wall_m(x, y, walls, arena):
    """Distance from (x, y) to the nearest wall surface or the arena boundary (same maths as the temp logger)."""
    best = min(x - (arena['center_x'] - arena['size_x'] / 2), (arena['center_x'] + arena['size_x'] / 2) - x,
               y - (arena['center_y'] - arena['size_y'] / 2), (arena['center_y'] + arena['size_y'] / 2) - y)
    for w in walls:
        ox, oy = x - w['x'], y - w['y']
        c, s = math.cos(-w['angle_rad']), math.sin(-w['angle_rad'])
        lx, ly = ox * c - oy * s, ox * s + oy * c
        best = min(best, math.hypot(max(abs(lx) - w['size_x'] / 2, 0.0), max(abs(ly) - w['size_y'] / 2, 0.0)))
    return max(best, 0.0)


def _random_colour(rng):
    while True:
        h, s, v = rng.random(), rng.uniform(0.0, SAT_MAX), rng.uniform(VAL_MIN, VAL_MAX)
        if min(h, 1.0 - h) * 360.0 < RED_HUE_DEG and s > RED_MIN_SAT:
            continue                                        # too close to red: red belongs to the ball
        return colorsys.hsv_to_rgb(h, s, v)


def _colour_field(holder, field_name):
    """The appearance's colour field: colorOverride (textured) or baseColor (plain PBR). Fetched fresh every time,
    so it still works if Webots rebuilt the appearance node after the previous change."""
    field = holder.getField(field_name)
    app = field.getSFNode() if field is not None else None
    if app is None:
        return None, None
    for name in ('colorOverride', 'baseColor'):
        colour_field = app.getField(name)
        if colour_field is not None:
            return colour_field, (app.getTypeName(), name)
    return None, (app.getTypeName(), None)


def _cell_layout(robot_node, arena):
    """Corridor and non-corridor cell rectangles (x0, x1, y0, y1), from the E-puck's customData (grid_size, cell_size,
    valid_cells). Cell (col, row): x runs from -col*cell toward -x, row grid-1 is the top (y near 0). Simulator knowledge
    used only to choose where to take training pictures, never by the robot while driving."""
    meta = dict(kv.split('=', 1) for kv in robot_node.getField('customData').getSFString().split(';') if '=' in kv)
    grid, cell = int(meta['grid_size']), float(meta['cell_size'])
    expected = (-grid * cell / 2, -grid * cell / 2, grid * cell, grid * cell)
    actual = (arena['center_x'], arena['center_y'], arena['size_x'], arena['size_y'])
    if any(abs(a - b) > 1e-6 for a, b in zip(actual, expected)):
        raise ValueError(f'arena {actual} is not the [-grid*cell, 0] square this cell layout assumes {expected}')
    valid = {tuple(int(v) for v in s.split(':')) for s in meta['valid_cells'].split('|')}
    rect = lambda col, row: (-(col + 1) * cell, -col * cell, -(grid - row) * cell, -(grid - 1 - row) * cell)
    corridor = [rect(c, r) for (c, r) in sorted(valid)]
    other = [rect(c, r) for c in range(grid) for r in range(grid) if (c, r) not in valid]
    return dict(grid=grid, cell=cell, corridor=corridor, other=other, valid=sorted(valid))


def _schedule(rng, n_corridor, n_off):
    """One (near, in_corridor) class per sample slot: exactly n_corridor corridor slots and n_off off-corridor slots, and
    within each class exactly round(NEAR_FRACTION * n) 'near' slots (the rest are 'anywhere'). Everything is shuffled by
    the seeded rng, so a stopped run still holds a mix. A skipped attempt redraws a pose for the same slot, so skips
    never change these counts."""
    slots = []
    for in_corridor, n in ((True, n_corridor), (False, n_off)):
        n_near = round(NEAR_FRACTION * n)
        flags = [True] * n_near + [False] * (n - n_near)
        rng.shuffle(flags)
        slots += [(near, in_corridor) for near in flags]
    rng.shuffle(slots)
    return slots


def _pick_pose(rng, arena, walls, near, rects):
    for _ in range(MAX_POSE_TRIES):
        x0, x1, y0, y1 = rng.choice(rects)                  # a random cell of the wanted kind, then a random spot in it
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        d = _nearest_wall_m(x, y, walls, arena)
        if d < MIN_WALL_M or (near and d > NEAR_MAX_M):     # always >= MIN_WALL_M; a 'near' sample must also be <= NEAR_MAX_M
            continue
        return x, y, rng.uniform(0.0, 2.0 * math.pi)
    return None


def collect(robot, time_step):
    world = os.path.splitext(os.path.basename(robot.getWorldPath()))[0]
    split = _split_of(world)
    if split not in ('train', 'val'):
        print(f'collector: REFUSED. "{world}" is {"in the sealed test split" if split == "test" else "not listed in splits.json"}; '
              f'only train and val mazes can be collected.')
        sys.exit(1)

    camera = robot.getDevice('camera')
    camera.enable(time_step)
    camera.recognitionEnable(time_step)
    camera.enableRecognitionSegmentation()
    width, height = camera.getWidth(), camera.getHeight()
    for name in ('left wheel motor', 'right wheel motor'):  # the robot never drives while collecting
        motor = robot.getDevice(name)
        motor.setPosition(float('inf'))
        motor.setVelocity(0.0)

    me = robot.getSelf()
    translation, rotation = me.getField('translation'), me.getField('rotation')
    z_start = translation.getSFVec3f()[2]
    walls, arena = _scan_scene(robot)
    assert arena is not None and walls, 'no RectangleArena / Wall nodes found'
    try:
        layout = _cell_layout(me, arena)
    except (KeyError, ValueError, AttributeError) as e:
        print(f'collector: REFUSED. Cannot read the corridor cells of "{world}" (customData grid_size / cell_size / valid_cells): {e!r}')
        sys.exit(1)
    assert layout['corridor'] and layout['other'], 'need both corridor and non-corridor cells'

    # which fields will be recoloured (and by what kind of appearance), counted once up front
    wall_targets = [(w['node'], 'appearance') for w in walls] + [(arena['node'], 'wallAppearance')]
    floor_targets = [(arena['node'], 'floorAppearance')]
    kinds, no_field = Counter(), 0
    for node, field_name in wall_targets + floor_targets:
        colour_field, kind = _colour_field(node, field_name)
        if colour_field is None:
            no_field += 1
        kinds[f'{field_name}:{kind[0]}.{kind[1]}' if kind else f'{field_name}:none'] += 1

    seed = zlib.crc32(world.encode('utf-8'))
    rng = random.Random(seed)
    schedule = _schedule(rng, N_CORRIDOR, N_OFF_CORRIDOR)   # (near, in_corridor) per sample slot
    started =time.strftime('%Y-%m-%d %H:%M:%S')
    base = os.path.join(LOG_ROOT, f'collect_{world}_{time.strftime("%Y%m%d_%H%M%S")}')
    folder, n = base, 1
    while os.path.exists(folder):
        n += 1
        folder = f'{base}_{n}'
    os.makedirs(os.path.join(folder, 'images'))
    os.makedirs(os.path.join(folder, 'masks'))

    counts = Counter()
    timing = Counter()
    info = dict(
        status='running', started=started, folder=folder, world=world, split=split, seed=seed,
        seed_rule='zlib.crc32(world name)', git=_git(), webots_version=_webots_version(), python=sys.version.split()[0],
        collection_switch=dict(
            how='new_main.py turns collection on only when the environment variable NAV_COLLECT is exactly "1"',
            NAV_COLLECT=os.environ.get('NAV_COLLECT'),                    # "1" for every real collection run
            COLLECT_CORRIDOR=os.environ.get('COLLECT_CORRIDOR'),          # None unless the corridor count was overridden
            COLLECT_OFF_CORRIDOR=os.environ.get('COLLECT_OFF_CORRIDOR')), # None unless the off-corridor count was overridden
        settings=dict(n_samples=N_SAMPLES, n_corridor=N_CORRIDOR, n_off_corridor=N_OFF_CORRIDOR, settle_steps=SETTLE_STEPS,
                      max_move_m=MAX_MOVE_M, min_wall_m=MIN_WALL_M, near_max_m=NEAR_MAX_M, near_fraction=NEAR_FRACTION,
                      near_rule='near = 4.5-15 cm from a wall; the other half of each class = anywhere in the cell, >= 4.5 cm', sat_max=SAT_MAX, val_min=VAL_MIN, val_max=VAL_MAX, red_hue_deg=RED_HUE_DEG,
                      red_min_sat=RED_MIN_SAT, max_pose_tries=MAX_POSE_TRIES, max_attempt_factor=MAX_ATTEMPT_FACTOR,
                      time_step_ms=time_step, picture=dict(width=width, height=height), z_start=z_start),
        scene=dict(wall_count=len(walls), arena={k: v for k, v in arena.items() if k != 'node'},
                   recoloured_appearances=dict(kinds), appearances_without_colour_field=no_field,
                   cell_layout=dict(grid_size=layout['grid'], cell_size=layout['cell'], corridor_cells=layout['valid'],
                                    corridor_cell_count=len(layout['corridor']), non_corridor_cell_count=len(layout['other']),
                                    rule='cell (col,row): x from -col*cell toward -x; row grid-1 is the top (y near 0)')),
        result={},
    )

    def write_info(status=None, ended=None):
        done = counts['saved']
        info['result'] = dict(
            samples_saved=done, attempts=counts['attempts'], skipped={k[5:]: v for k, v in counts.items() if k.startswith('skip_')},
            near_wall_saved=counts['near_saved'], far_wall_saved=done - counts['near_saved'],
            drawn_as_near=counts['drawn_near'], drawn_as_anywhere=done - counts['drawn_near'],
            corridor_saved=counts['corridor_saved'], off_corridor_saved=done - counts['corridor_saved'], ended=ended,
            wall_clock_s=round(time.time() - t_start, 2),
            timing_total_s={k: round(v, 3) for k, v in timing.items()},
            timing_ms_per_attempt={k: round(1000 * v / max(counts['attempts'], 1), 2) for k, v in timing.items()})
        if status:
            info['status'] = status
        _write_json_atomic(os.path.join(folder, 'run_info.json'), info)

    t_start = time.time()
    write_info()
    csv_file = open(os.path.join(folder, 'samples.csv'), 'w', newline='', encoding='utf-8')
    writer = csv.writer(csv_file)
    writer.writerow(COLUMNS)
    csv_file.flush()
    print(f'collector: {world} ({split}), seed {seed}, {N_CORRIDOR} corridor + {N_OFF_CORRIDOR} off-corridor samples -> {folder}')

    ended = None
    while counts['saved'] < N_SAMPLES:
        if counts['attempts'] >= N_SAMPLES * MAX_ATTEMPT_FACTOR:
            ended = f'gave up: {counts["attempts"]} attempts but only {counts["saved"]} samples saved'
            break
        counts['attempts'] += 1
        near, in_corridor = schedule[counts['saved']]       # a skipped attempt redraws for the same slot, so shares stay exact
        pose = _pick_pose(rng, arena, walls, near, layout['corridor'] if in_corridor else layout['other'])
        if pose is None:
            counts['skip_no_pose_found'] += 1
            continue
        x, y, heading = pose
        wall_rgb, floor_rgb = _random_colour(rng), _random_colour(rng)

        t = time.perf_counter()
        for node, field_name in wall_targets:
            colour_field, _ = _colour_field(node, field_name)
            if colour_field is not None:
                colour_field.setSFColor(list(wall_rgb))
        for node, field_name in floor_targets:
            colour_field, _ = _colour_field(node, field_name)
            if colour_field is not None:
                colour_field.setSFColor(list(floor_rgb))
        timing['recolour'] += time.perf_counter() - t

        t = time.perf_counter()
        translation.setSFVec3f([x, y, z_start])
        rotation.setSFRotation([0, 0, 1, heading])
        me.resetPhysics()
        stopped = False
        for _ in range(SETTLE_STEPS):
            if robot.step(time_step) == -1:
                stopped = True
                break
        timing['teleport_and_settle_steps'] += time.perf_counter() - t
        if stopped:
            ended = 'Webots stopped the simulation (robot.step returned -1)'
            break

        px, py, _pz = me.getPosition()
        if math.hypot(px - x, py - y) > MAX_MOVE_M:         # physics pushed the robot (e.g. into a wall)
            counts['skip_moved_after_teleport'] += 1
            continue
        raw, raw_mask = camera.getImage(), camera.getRecognitionSegmentationImage()
        if not raw or not raw_mask or len(raw) != height * width * 4 or len(raw_mask) != height * width * 4:
            counts['skip_no_image_or_mask'] += 1
            continue

        t = time.perf_counter()
        sample = counts['saved']
        image_name, mask_name = f'images/{sample:06d}.png', f'masks/{sample:06d}.png'
        for name, data in ((image_name, raw), (mask_name, raw_mask)):
            picture = np.frombuffer(data, np.uint8).reshape((height, width, 4))[:, :, :3]
            cv2.imwrite(os.path.join(folder, name), np.ascontiguousarray(picture), [cv2.IMWRITE_PNG_COMPRESSION, 1])
        orient = me.getOrientation()
        heading_read = math.atan2(orient[3], orient[0]) % (2.0 * math.pi)
        wall_dist = _nearest_wall_m(px, py, walls, arena)
        writer.writerow([sample, world, split, round(px, 5), round(py, 5), round(heading_read, 5), round(wall_dist, 5),
                         int(wall_dist <= NEAR_MAX_M), int(in_corridor), '%.4f %.4f %.4f' % wall_rgb, '%.4f %.4f %.4f' % floor_rgb,
                         image_name, mask_name])
        csv_file.flush()                                    # every row is on disk at once, so a stopped run keeps everything
        timing['save_files'] += time.perf_counter() - t
        counts['saved'] += 1
        counts['near_saved'] += int(wall_dist <= NEAR_MAX_M)
        counts['corridor_saved'] += int(in_corridor)
        counts['drawn_near'] += int(near)
        if counts['saved'] % INFO_EVERY == 0:
            write_info()

    ended = ended or f'collected all {N_SAMPLES} samples'
    csv_file.close()
    write_info(status='finished', ended=ended)
    print(f'collector: done. {counts["saved"]} saved, {counts["attempts"]} attempts, skipped: '
          f'{ {k[5:]: v for k, v in counts.items() if k.startswith("skip_")} or "none"}. {ended}. '
          f'{info["result"]["wall_clock_s"]} s')
    if QUIT_WHEN_DONE:
        robot.simulationQuit(0)
    sys.exit(0)
