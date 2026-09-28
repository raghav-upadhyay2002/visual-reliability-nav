"""Webots controller: collect floor/obstacle training labels.

Runs ONLY in perception_worlds/ (made by tools/make_perception_worlds.py),
never in training_worlds/ or testing_worlds/. It does not navigate: it
teleports the robot to random free poses, lets the scene render, and saves
for the front and right cameras:
    rgb/NNNNNN.png    the camera frame exactly as maze_nav would see it (clean)
    label/NNNNNN.png  0 = floor, 1 = obstacle, 255 = ignore (sky / no return)
    depth/NNNNNN.png  uint16 planar depth in millimetres from the aligned
                      RangeFinder (0 = no return); for measuring distance error later
plus index.csv (one row per sample), a few preview overlays, and run_info.json
(alignment check, floor calibration, counts, warnings or the error that stopped
the run). Webots does not pass controller output through to a redirected
stdout here, so run_info.json is the record to check after a batch run.

Simulator information (pose, wall geometry, depth) is used here only to build
TRAINING LABELS. None of it is an input to the navigation method.

Environment variables (all optional):
    LABELS_N_SAMPLES        samples per world (default 400)
    LABELS_NEAR_WALL_SHARE  share of samples 4.5-15 cm from a wall (default 0.5)
    LABELS_SEED             RNG seed (default: derived from the world name)
    LABELS_OUT_DIR          output root (default <repo>/perception_data)
    LABELS_FLOOR_Z          skip floor calibration and use this floor height (m)
    LABELS_AUTO_QUIT        '1' to quit Webots when done (for batch runs)
"""

import csv
import json
import math
import os
import random
import sys
import traceback
import zlib
from pathlib import Path

import cv2
import numpy as np
from controller import Supervisor

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / 'controllers' / 'maze_nav'))  # read-only reuse, nothing there is modified
from world_meta import read_world_meta  # noqa: E402
from wall_geometry import collect_wall_boxes, nearest_wall_distance_m  # noqa: E402
from depth_labels import depth_to_labels, label_stats, colorize  # noqa: E402

N_SAMPLES = int(os.environ.get('LABELS_N_SAMPLES', 400))
NEAR_WALL_SHARE = float(os.environ.get('LABELS_NEAR_WALL_SHARE', 0.5))
OUT_ROOT = Path(os.environ.get('LABELS_OUT_DIR', REPO / 'perception_data'))
AUTO_QUIT = os.environ.get('LABELS_AUTO_QUIT') == '1'

MIN_CLEARANCE_M = 0.045   # robot centre to wall surface; body radius is ~0.037
NEAR_WALL_MAX_M = 0.15
SETTLE_STEPS = 3          # steps after a teleport before reading the sensors
MAX_POSE_DRIFT_M = 0.005  # skip the sample if physics pushed the robot further than this
CALIBRATION_POSES = 30
PREVIEW_EVERY = 25

# (tag, camera device, range-finder device) -- the range finders are added to
# the E-puck's turretSlot by make_perception_worlds.py at the same pose as
# the camera they pair with.
PAIRS = [('front', 'camera', 'depth_front'), ('right', 'camera_right', 'depth_right')]

# Everything worth checking after an unattended run; written to run_info.json.
RUN_INFO = {'status': 'started', 'alignment': {}, 'floor_calibration': {}, 'warnings': []}


def write_run_info(out_dir):
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / 'run_info.json').write_text(json.dumps(RUN_INFO, indent=2))
    except Exception as exc:  # never let the report hide the real error
        print(f'[collect_labels] could not write run_info.json: {exc}')


def read_bgr(camera):
    w, h = camera.getWidth(), camera.getHeight()
    return np.frombuffer(camera.getImage(), np.uint8).reshape(h, w, 4)[:, :, :3].copy()


def read_depth(rf):
    # RangeFinder has no working 'buffer' mode in this API build (unlike
    # Camera.getImage()): data_type='list' is the only mode that actually
    # slices the underlying ctypes float pointer to width*height.
    w, h = rf.getWidth(), rf.getHeight()
    return np.array(rf.getRangeImage(data_type='list'), dtype=np.float32).reshape(h, w)


def device_pose(node):
    return np.array(node.getOrientation(), dtype=np.float64).reshape(3, 3), np.array(node.getPosition())


def check_alignment(robot, tag, cam, rf):
    """Camera and range finder must share pose and intrinsics, or the labels
    will not line up with the pixels. Returns True/False, None if unknown."""
    same_size = (cam.getWidth(), cam.getHeight()) == (rf.getWidth(), rf.getHeight())
    same_fov = abs(cam.getFov() - rf.getFov()) < 1e-6
    try:
        (Rc, tc), (Rr, tr) = device_pose(robot.getFromDevice(cam._tag)), device_pose(robot.getFromDevice(rf._tag))
        dp, dR = float(np.linalg.norm(tc - tr)), float(np.abs(Rc - Rr).max())
    except Exception as exc:  # e.g. an older Webots without getFromDevice
        print(f'[collect_labels] {tag}: could not compare poses ({exc}); check alignment by eye in the previews')
        RUN_INFO['alignment'][tag] = {'result': 'unknown', 'error': repr(exc),
                                      'size_match': same_size, 'fov_match': same_fov}
        return None if (same_size and same_fov) else False
    ok = same_size and same_fov and dp < 1e-3 and dR < 1e-3
    RUN_INFO['alignment'][tag] = {'result': 'OK' if ok else 'MISALIGNED', 'size_match': same_size,
                                  'fov_match': same_fov, 'position_offset_mm': round(dp * 1000, 4),
                                  'max_orientation_diff': dR}
    print(f'[collect_labels] {tag}: size match={same_size} fov match={same_fov} '
          f'position offset={dp * 1000:.2f} mm max orientation diff={dR:.2e} -> {"OK" if ok else "MISALIGNED"}')
    return ok


def parse_valid_cells(meta):
    raw = meta.get('valid_cells')
    if not isinstance(raw, str) or not raw:
        return None
    return [tuple(int(v) for v in pair.split(':')) for pair in raw.split('|')]


def toward_nearest_wall(x, y, boxes, n, cell):
    best_d, best_a = None, 0.0
    for k in range(16):
        a = 2 * math.pi * k / 16
        d = nearest_wall_distance_m((x + 0.03 * math.cos(a), y + 0.03 * math.sin(a)), boxes, n, cell)
        if best_d is None or d < best_d:
            best_d, best_a = d, a
    return best_a


def sample_pose(rng, meta, boxes, want_near, max_tries=5000):
    """Random free (x, y, heading). Cell layout follows maze_nav/spawn.py:
    x = -(c + u) * cell, y = -(n * cell) + (r + v) * cell."""
    n, cell = meta['grid_size'], meta['cell_size']
    cells = parse_valid_cells(meta)
    for _ in range(max_tries):
        if cells:
            c, r = rng.choice(cells)
        else:
            c, r = rng.randrange(n), rng.randrange(n)
        x = -(c + rng.random()) * cell
        y = -(n * cell) + (r + rng.random()) * cell
        d = nearest_wall_distance_m((x, y), boxes, n, cell)
        if d < MIN_CLEARANCE_M or (want_near and d > NEAR_WALL_MAX_M):
            continue
        heading = rng.uniform(-math.pi, math.pi)
        if want_near and rng.random() < 0.5:  # half of the near-wall views look roughly at the wall
            heading = toward_nearest_wall(x, y, boxes, n, cell) + rng.uniform(-1.0, 1.0)
        return x, y, heading, d
    return None


def teleport(robot, self_node, ts, x, y, z, heading):
    self_node.getField('translation').setSFVec3f([x, y, z])
    self_node.getField('rotation').setSFRotation([0, 0, 1, heading])
    self_node.resetPhysics()
    for _ in range(SETTLE_STEPS):
        robot.step(ts)
    px, py, _ = self_node.getPosition()
    return math.hypot(px - x, py - y) <= MAX_POSE_DRIFT_M


def calibrate_floor_z(robot, self_node, ts, rng, meta, boxes, z_rest, front):
    """Floor height from the bottom rows of the front range finder at open
    poses: those rows see floor unless a wall is within a few cm, and any
    contamination only raises the value, so keep flat, low patches."""
    _tag, _cam, rf, rf_node = front
    fov = rf.getFov()
    from depth_labels import depth_to_points  # local import keeps the top tidy
    estimates = []
    for _ in range(CALIBRATION_POSES):
        pose = sample_pose(rng, meta, boxes, want_near=False)
        if pose is None or not teleport(robot, self_node, ts, pose[0], pose[1], z_rest, pose[2]):
            continue
        depth = read_depth(rf)
        R, t = device_pose(rf_node)
        pts = depth_to_points(np.where(np.isfinite(depth), depth, 0.0).astype(np.float64), fov, R, t)
        z = pts[-8:, :, 2][np.isfinite(depth[-8:, :])]
        if z.size > 100 and float(np.std(z)) < 5e-4:
            estimates.append(float(np.median(z)))
    if not estimates:
        raise RuntimeError('floor calibration failed: no open pose with a flat bottom strip; set LABELS_FLOOR_Z')
    floor_z = float(np.median(estimates))
    RUN_INFO['floor_calibration'] = {'floor_z_m': floor_z, 'poses_used': len(estimates),
                                     'spread_mm': 1000 * (max(estimates) - min(estimates))}
    print(f'[collect_labels] floor_z = {floor_z:.5f} m from {len(estimates)} poses '
          f'(spread {1000 * (max(estimates) - min(estimates)):.3f} mm)')
    return floor_z


def main():
    robot = Supervisor()
    world = Path(robot.getWorldPath()).stem
    RUN_INFO['world'] = world
    try:
        run(robot, world)
        RUN_INFO['status'] = 'done'
    except Exception as exc:
        RUN_INFO['status'] = 'error'
        RUN_INFO['error'] = ''.join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        print(RUN_INFO['error'])
    finally:
        write_run_info(OUT_ROOT / world)
    # In a batch run, quit even after an error -- otherwise Webots sits on
    # this world forever and the loop over worlds never moves on.
    if AUTO_QUIT:
        robot.simulationQuit(0 if RUN_INFO['status'] == 'done' else 1)


def run(robot, world):
    ts = int(robot.getBasicTimeStep())
    for name in ('left wheel motor', 'right wheel motor'):
        motor = robot.getDevice(name)
        motor.setPosition(float('inf'))
        motor.setVelocity(0.0)

    sensors = []
    for tag, cam_name, rf_name in PAIRS:
        cam, rf = robot.getDevice(cam_name), robot.getDevice(rf_name)
        if cam is None or rf is None:
            print(f'[collect_labels] {tag}: missing {cam_name} or {rf_name}, skipping this pair')
            continue
        cam.enable(ts)
        rf.enable(ts)
        # getFromDevice() wants the device's integer tag, not the Device
        # object -- this build's Python API has no public getTag(), so use
        # the private _tag it stores internally (device.py's Device.__init__).
        sensors.append((tag, cam, rf, robot.getFromDevice(rf._tag)))
    if not sensors or sensors[0][0] != 'front':
        raise RuntimeError('front camera/range-finder pair not found -- is this a perception world?')

    for _ in range(10):  # let the robot settle on the floor before reading its resting height
        robot.step(ts)
    for tag, cam, rf, _ in sensors:
        if check_alignment(robot, tag, cam, rf) is False:
            raise RuntimeError(f'{tag} camera and range finder are not aligned; fix the turretSlot pose')

    self_node = robot.getSelf()
    meta = read_world_meta(self_node)
    boxes = collect_wall_boxes(robot)
    z_rest = self_node.getPosition()[2]

    seed = os.environ.get('LABELS_SEED') or str(zlib.crc32(world.encode()))
    rng = random.Random(seed)

    floor_env = os.environ.get('LABELS_FLOOR_Z')
    floor_z = float(floor_env) if floor_env else calibrate_floor_z(
        robot, self_node, ts, rng, meta, boxes, z_rest, sensors[0])
    if floor_env:
        RUN_INFO['floor_calibration'] = {'floor_z_m': floor_z, 'source': 'LABELS_FLOOR_Z'}

    out = OUT_ROOT / world
    for tag, *_ in sensors:
        for sub in ('rgb', 'label', 'depth'):
            (out / tag / sub).mkdir(parents=True, exist_ok=True)
    (out / 'preview').mkdir(parents=True, exist_ok=True)

    columns = ['idx', 'world', 'x', 'y', 'heading', 'clearance_m', 'near_wall_sample', 'floor_z']
    for tag, *_ in sensors:
        columns += [f'{tag}_{k}' for k in ('floor_share', 'obstacle_share', 'ignore_share',
                                            'floor_height_median_m', 'below_floor_share')]
    index_file = open(out / 'index.csv', 'w', newline='')
    index = csv.writer(index_file)
    index.writerow(columns)

    saved, skipped, worst_below = 0, 0, 0.0
    while saved < N_SAMPLES and robot.step(ts) != -1:
        want_near = rng.random() < NEAR_WALL_SHARE
        pose = sample_pose(rng, meta, boxes, want_near)
        if pose is None or not teleport(robot, self_node, ts, pose[0], pose[1], z_rest, pose[2]):
            skipped += 1
            continue
        x, y, heading, clearance = pose

        frames = []
        for tag, cam, rf, rf_node in sensors:
            bgr, depth = read_bgr(cam), read_depth(rf)
            R, t = device_pose(rf_node)
            labels, height = depth_to_labels(depth, rf.getFov(), rf.getMaxRange(), R, t, floor_z=floor_z)
            frames.append((tag, bgr, depth, labels, label_stats(labels, height)))

        # inside a decorative prop (not in the wall geometry): the view is a solid close surface
        if float(np.mean(np.isfinite(frames[0][2]) & (frames[0][2] < 0.02))) > 0.3:
            skipped += 1
            continue

        row = [saved, world, round(x, 4), round(y, 4), round(heading, 4), round(clearance, 4), int(want_near),
               round(floor_z, 5)]
        for tag, bgr, depth, labels, stats in frames:
            name = f'{saved:06d}'
            cv2.imwrite(str(out / tag / 'rgb' / f'{name}.png'), bgr)
            cv2.imwrite(str(out / tag / 'label' / f'{name}.png'), labels)
            depth_mm = np.clip(np.rint(np.nan_to_num(depth, nan=0.0, posinf=0.0) * 1000.0), 0, 65535).astype(np.uint16)
            cv2.imwrite(str(out / tag / 'depth' / f'{name}.png'), depth_mm)
            row += [round(stats['floor_share'], 4), round(stats['obstacle_share'], 4), round(stats['ignore_share'], 4),
                    round(stats['floor_height_median_m'], 6), round(stats['below_floor_share'], 5)]
            worst_below = max(worst_below, stats['below_floor_share'])
            if saved % PREVIEW_EVERY == 0:
                preview = np.hstack([bgr, colorize(labels, bgr)])
                cv2.imwrite(str(out / 'preview' / f'{name}_{tag}.png'), preview)
        index.writerow(row)
        saved += 1
        if saved % 50 == 0:
            index_file.flush()
            print(f'[collect_labels] {world}: {saved}/{N_SAMPLES} saved, {skipped} skipped')

    index_file.close()
    print(f'[collect_labels] {world}: done, {saved} saved, {skipped} skipped -> {out}')
    RUN_INFO.update({'saved': saved, 'skipped': skipped, 'worst_below_floor_share': worst_below})
    if worst_below > 0.01:
        msg = (f'up to {100 * worst_below:.1f}% of pixels came out >2 cm below the floor. '
               'The axis convention or floor_z is wrong; do not train on this data.')
        print(f'[collect_labels] WARNING: {msg}')
        RUN_INFO['warnings'].append(msg)


if __name__ == '__main__':
    main()
