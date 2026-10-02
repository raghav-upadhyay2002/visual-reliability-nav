"""Run log for new_main -- for analysing what the robot does in the simulation.
Nothing here is read back by the controller or used for training.

One folder per run: controllers/new_main/logs/<world>_<time>/
  README.txt        what every file and column means
  run_info.json     settings of the run (thresholds, steering mode, model, world, ...)
  steps.csv         one row per simulation step: pose, speeds, what it is doing, distances, scan, network
  events.csv        one row per turn / wall contact, with a picture in events/
  events/           camera | network guess | camera scan, saved when a turn starts or a wall is touched
  trajectory.png    top-down map: walls, path (blue = driving, orange = turning), turns, wall contacts
  scan_overlay.png  top-down map: camera-scan points (red) and depth-teacher points (green) on the real walls
  scan.npz          every 4th camera scan with the robot pose, to redraw or re-analyse later
  summary.json      totals for the run
  map.png           the robot's own map (its start frame: up = start direction), refreshed every ~4 s
  map_vs_truth.png  the robot's own map drawn on top of the real walls (red = map wall, green = map floor)
  map.npz           the same map as numbers (logodds), with the robot's own pose, its path and visited frontiers
The pictures, scan.npz and summary.json are refreshed every few seconds of sim time and at the end."""

import csv
import datetime
import json
import math
import os
import time

import cv2
import numpy as np

from camera_scan import draw_scan

CAM_FORWARD_M = 0.03           # the camera is 3 cm in front of the robot's centre (protos/E-puck.proto)
COLLISION_CLEARANCE_M = 0.04   # robot centre closer than this to a wall = touching (e-puck radius is ~0.037 m)
MAP_PX = 500
PAD = 12
HEADER_PX = 78
SNAPSHOT_EVERY = 64            # steps between refreshes of the pictures / summary
FLUSH_EVERY = 16               # steps between CSV flushes
SCAN_STORE_EVERY = 4           # steps between scans kept in scan.npz
SCAN_DOTS_EVERY = 8            # steps between scans drawn on scan_overlay.png
EVENT_CAP = 150                # event pictures per kind

DRIVE_COLOR, TURN_COLOR = (200, 100, 0), (0, 140, 255)      # BGR
WALL_COLOR, SCAN_COLOR, TEACHER_COLOR = (80, 80, 80), (0, 0, 220), (0, 170, 0)

COLUMNS = [
    'sim_time_s', 'step', 'wall_clock_s',
    'x', 'y', 'heading_rad', 'grid_row', 'grid_col', 'path_length_m',
    'lin_speed_mps', 'ang_speed_radps', 'left_cmd', 'right_cmd',
    'action', 'turn_dir', 'turn_steps_left', 'turn_reason', 'steer',
    'vision_wall_m', 'depth_wall_m', 'too_close',
    'true_wall_m', 'collided',
    'scan_hits', 'scan_min_m', 'scan_min_angle_deg', 'scan_left_min_m', 'scan_center_min_m', 'scan_right_min_m',
    'scan_vs_truth_cm', 'scan_vs_depth_cm',
    'net_agree_pct', 'robot_level', 'bottom_ratio', 'net_ms', 'image_change', 'pairs_saved',
    'nav_state', 'odo_x', 'odo_y', 'odo_heading_rad', 'odo_err_cm', 'odo_err_deg',
    'map_known_m2', 'map_wall_ok_pct', 'plan_points',
    'ball_seen', 'ball_pixels', 'ball_est_m', 'ball_true_m', 'ball_radius_m', 'ball_method',
    'trial_dist_m', 'trial_clearance_m',
]
PRECISE = {'ball_est_m', 'ball_true_m', 'ball_radius_m', 'trial_dist_m', 'trial_clearance_m'}   # 5 decimals
EVENT_COLUMNS = ['sim_time_s', 'step', 'kind', 'x', 'y', 'heading_rad', 'vision_wall_m', 'depth_wall_m',
                 'true_wall_m', 'picture']

README = """steps.csv, one row per simulation step (a step is 64 ms of sim time)
  sim_time_s, step, wall_clock_s   sim time, step number, real seconds since the run started
  x, y, heading_rad                true pose from the simulator (m, rad counter-clockwise from +x)
  grid_row, grid_col, path_length_m  maze cell (same convention as maze_nav) and distance driven so far
  lin_speed_mps, ang_speed_radps   actual speed of the robot (from the simulator)
  left_cmd, right_cmd              wheel speeds the controller commanded (rad/s)
  action                           forward or turn
  turn_dir                         +1 turning left (counter-clockwise), -1 right, 0 not turning
  turn_steps_left                  steps of the current turn still to come
  turn_reason                      set on the step a turn starts (wander: wall / random) or the step the
                                   explore state changes (same names as nav_state)
  steer                            camera or depth: which sensor decides when to turn
  vision_wall_m                    wall distance straight ahead from the network + camera geometry
  depth_wall_m                     same from the depth sensor (empty if the world has none)
  too_close                        1 if the steering sensor said "too close" on this step
  true_wall_m                      true distance from the robot centre to the nearest wall (world file)
  collided                         1 if true_wall_m is below 0.04 m (touching a wall)
  scan_hits                        directions (of 64) where the camera scan saw a wall within 1.5 m
  scan_min_m, scan_min_angle_deg   nearest wall in the scan, and its direction (+ = right of straight ahead)
  scan_left/center/right_min_m     nearest wall in the sectors < -15, -15..15, > 15 degrees
  scan_vs_truth_cm                 median distance from the scan's wall points to the nearest real wall
                                   (works in every world; the outer boundary is measured to the arena line)
  scan_vs_depth_cm                 median difference between the camera scan and the depth-teacher scan
                                   (only with a depth sensor and a level robot)
  net_agree_pct                    how much the network agrees with the depth answer (only with depth)
  robot_level, bottom_ratio        level check used for the depth comparison (only with depth)
  net_ms                           milliseconds the network took for this picture
  image_change                     mean brightness change per pixel (0-255) of the 64x48 grey picture since the
                                   previous step: ~0 = the view did not move (empty on the first step)
  pairs_saved                     training pairs saved so far (normally 0)
  nav_state                        what the robot is doing: settle, look around, follow, wall (too close, turning
                                   away), back up, no plan, explored -- or wander (old random driving)
  odo_x, odo_y, odo_heading_rad    the robot's OWN pose estimate (dead reckoning), in its start frame
                                   (x forward at the start, y to the left) -- this is what the map and planner use
  odo_err_cm, odo_err_deg          how far that estimate is from the truth (analysis only)
  map_known_m2                     area the map is sure about (floor or wall)
  map_wall_ok_pct                  share of map wall squares within 3 cm of a real wall (every 64th step only)
  plan_points                      length of the current planned path in 4 cm squares (0 = no path)
  ball_seen, ball_pixels           1 if the camera sees the red target ball on this step, and its size in pixels
  ball_est_m                       the robot's own estimate of the distance robot centre -> ball centre
  ball_true_m                      true distance robot centre -> ball centre, where the ball is now (analysis only)
  ball_radius_m                    ball radius the robot has measured so far from the camera (empty = not yet)
  ball_method                      how this picture's ball distance was measured: outline (circle fit),
                                   lowest point (close up / cut off), blob size (tiny and far)
  trial_dist_m, trial_clearance_m  timed trials only, the maze_nav scoring numbers (trial_judge.py): distance
                                   robot centre -> the ball's STARTING position (< 0.10 m = success) and
                                   robot centre -> nearest wall surface (< 0.04 m = collision)
Empty cells mean "not available on this step".
"""


def read_world_meta(self_node):
    """Parse the E-puck's customData ("key=value;key=value;...") into a dict."""
    field = self_node.getField('customData')
    raw = field.getSFString() if field else ''
    meta = {}
    for kv in raw.split(';'):
        if '=' not in kv:
            continue
        key, value = kv.split('=', 1)
        if ',' in value:
            try:
                meta[key] = tuple(float(x) for x in value.split(','))
            except ValueError:
                meta[key] = value
            continue
        try:
            meta[key] = int(value)
        except ValueError:
            try:
                meta[key] = float(value)
            except ValueError:
                meta[key] = value
    return meta


def collect_wall_boxes(robot):
    """(x, y, half_size_x, half_size_y, angle) for every interior Wall node."""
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
            _ax, _ay, az, angle = child.getField('rotation').getSFRotation()
            boxes.append((tx, ty, sx / 2, sy / 2, angle if az >= 0 else -angle))
    return boxes


def distance_to_walls(points, boxes, arena):
    """points: (N, 2) world positions. Distance (m) from each to the nearest wall surface or the
    arena boundary; the arena spans [-arena, 0] on both axes."""
    x, y = points[:, 0], points[:, 1]
    dist = np.minimum.reduce([x + arena, -x, y + arena, -y])
    for wx, wy, hx, hy, angle in boxes:
        ox, oy = x - wx, y - wy
        c, s = math.cos(-angle), math.sin(-angle)
        lx, ly = ox * c - oy * s, ox * s + oy * c
        dist = np.minimum(dist, np.hypot(np.maximum(np.abs(lx) - hx, 0.0), np.maximum(np.abs(ly) - hy, 0.0)))
    return np.maximum(dist, 0.0)


def _cell(value):
    if value is None:
        return ''
    if isinstance(value, (bool, np.bool_)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return '' if not math.isfinite(value) else f'{value:.4f}'
    return value


class RunLog:
    def __init__(self, robot, world_name, out_root, info):
        self.node = robot.getSelf()
        meta = read_world_meta(self.node)
        self.boxes = collect_wall_boxes(robot)
        self.ball_node = robot.getFromDef('TARGET_BALL')
        self.ball_true = None
        self.outcome = None                         # set by new_main (timed trials): 'success', 'collided', 'timeout'
        self.outcome_time = None
        self.grid, self.cell = int(meta.get('grid_size', 0)), float(meta.get('cell_size', 0.0))
        self.arena = self.grid * self.cell if self.grid and self.cell else 3.0
        self.world_name = world_name

        self.dir = os.path.join(out_root, f"{world_name}_{datetime.datetime.now():%Y%m%d_%H%M%S}")
        os.makedirs(os.path.join(self.dir, 'events'), exist_ok=True)
        self.steps_file = open(os.path.join(self.dir, 'steps.csv'), 'w', newline='')
        self.steps_csv = csv.writer(self.steps_file)
        self.steps_csv.writerow(COLUMNS)
        self.events_file = open(os.path.join(self.dir, 'events.csv'), 'w', newline='')
        self.events_csv = csv.writer(self.events_file)
        self.events_csv.writerow(EVENT_COLUMNS)

        with open(os.path.join(self.dir, 'README.txt'), 'w') as f:
            f.write(README)
        run_info = dict(info, world=world_name, arena_m=self.arena, grid_size=self.grid, cell_size_m=self.cell,
                        wall_boxes=len(self.boxes), started=datetime.datetime.now().isoformat(timespec='seconds'),
                        conventions='x,y in metres, arena spans [-arena, 0]; heading counter-clockwise from +x; '
                                    'scan angle + = right of straight ahead; camera is 3 cm in front of the centre')
        with open(os.path.join(self.dir, 'run_info.json'), 'w') as f:
            json.dump(run_info, f, indent=2, default=str)

        self.background = self._walls_image()
        self.trail = self.background.copy()
        self.scan_map = self.background.copy()
        self.t0 = time.time()
        self.n = 0
        self.prev_xy = self.prev_px = None
        self.path = 0.0
        self.start_px = None
        self.last = None                         # last pose and time, for the live marker and the pictures
        self.was_collided = False
        self.event_counts = {}
        self.stats = dict(turning_steps=0, wall_turns=0, random_turns=0, collision_episodes=0, collision_steps=0,
                          min_true_wall_m=float('inf'), lin_speed_sum=0.0, net_ms_sum=0.0, log_ms_sum=0.0)
        self.err_truth, self.err_depth, self.agree = [], [], []
        self.scan_store = dict(t=[], x=[], y=[], h=[], dist=[], hit=[], t_dist=[], t_hit=[])
        self.scan_angle = None
        print('run log:', self.dir)

    # ---- map helpers -------------------------------------------------------------------------------
    def px(self, x, y):
        return (int(PAD + (x + self.arena) / self.arena * MAP_PX), int(PAD - y / self.arena * MAP_PX))

    def _walls_image(self):
        size = MAP_PX + 2 * PAD
        img = np.full((size, size, 3), 255, dtype=np.uint8)
        cv2.rectangle(img, self.px(-self.arena, 0.0), self.px(0.0, -self.arena), WALL_COLOR, 3)
        for wx, wy, hx, hy, angle in self.boxes:
            c, s = math.cos(angle), math.sin(angle)
            corners = [self.px(wx + lx * c - ly * s, wy + lx * s + ly * c)
                       for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
            cv2.fillPoly(img, [np.array(corners, dtype=np.int32)], WALL_COLOR)
        return img

    def map_vs_truth(self, logodds, cell, start, odo, path=None):
        """The robot's own map drawn in the world on top of the real walls (analysis only):
        light green = map floor, red = map wall, grey = real walls, blue = planned path,
        green marker = true pose, red marker = where the robot thinks it is."""
        img = self.background.copy()
        sx, sy, sh = start
        n = logodds.shape[0]
        half = max(1, int(round(cell / self.arena * MAP_PX / 2)))
        for mask, color in ((logodds < -1.0, (170, 235, 170)), (logodds > 1.0, (0, 0, 230))):
            rows, cols = np.nonzero(mask)
            cx, cy = (cols - n // 2 + 0.5) * cell, (rows - n // 2 + 0.5) * cell
            wx = sx + cx * math.cos(sh) - cy * math.sin(sh)
            wy = sy + cx * math.sin(sh) + cy * math.cos(sh)
            px = (PAD + (wx + self.arena) / self.arena * MAP_PX).astype(int)
            py = (PAD - wy / self.arena * MAP_PX).astype(int)
            for dx in range(-half, half + 1):
                for dy in range(-half, half + 1):
                    ok = (px + dx >= 0) & (px + dx < img.shape[1]) & (py + dy >= 0) & (py + dy < img.shape[0])
                    img[py[ok] + dy, px[ok] + dx] = color

        def world(p):
            return (sx + p[0] * math.cos(sh) - p[1] * math.sin(sh), sy + p[0] * math.sin(sh) + p[1] * math.cos(sh))
        if path:
            pts = [self.px(*world(p)) for p in path]
            for a, b in zip(pts, pts[1:]):
                cv2.line(img, a, b, (255, 120, 0), 2)
        if self.last:
            self._marker(img, self.last['x'], self.last['y'], self.last['heading'], (0, 170, 0))
        ox, oy = world(odo[:2])
        self._marker(img, ox, oy, sh + odo[2], (0, 0, 255))
        return self._page(img, [
            f"{self.world_name}   the robot's own map placed in the world, sim time {self.last['t'] if self.last else 0:.1f} s",
            "light green = map floor, red = map wall, grey = real walls, blue = planned path",
            "green marker = true pose, red marker = where the robot thinks it is (dead reckoning)"])

    def _marker(self, img, x, y, heading, color):
        p = self.px(x, y)
        cv2.circle(img, p, 7, color, -1)
        tip = (int(p[0] + 16 * math.cos(heading)), int(p[1] - 16 * math.sin(heading)))
        cv2.line(img, p, tip, (0, 0, 0), 2)

    def live_image(self):
        img = self.trail.copy()
        if self.last:
            self._marker(img, self.last['x'], self.last['y'], self.last['heading'],
                         (0, 0, 255) if self.was_collided else (0, 170, 0))
        return img

    # ---- one simulation step -----------------------------------------------------------------------
    def step(self, values, scan, teacher, frame, net_colors):
        """values: dict with the controller's own numbers (see COLUMNS); scan / teacher: (angle, dist, hit)
        from camera_scan; frame: camera picture; net_colors: the network's coloured guess."""
        t_start = time.perf_counter()
        v = dict(values)
        pos, ori, vel = self.node.getPosition(), self.node.getOrientation(), self.node.getVelocity()
        x, y, heading = pos[0], pos[1], math.atan2(ori[3], ori[0])
        if self.prev_xy is not None:
            self.path += math.dist(self.prev_xy, (x, y))
        self.prev_xy = (x, y)
        if self.grid:
            grid_col = min(max(int(-x // self.cell), 0), self.grid - 1)
            grid_row = min(max(int((y + self.arena) // self.cell), 0), self.grid - 1)
        else:
            grid_col = grid_row = None
        true_wall = float(distance_to_walls(np.array([[x, y]]), self.boxes, self.arena)[0])
        ball_true = math.dist((x, y), self.ball_node.getPosition()[:2]) if self.ball_node else None
        self.ball_true = ball_true                 # read by new_main to end timed trials on success
        collided = true_wall < COLLISION_CLEARANCE_M

        # camera scan -> world points -> distance to the real walls, and sector summaries
        angle, dist, hit = scan
        self.scan_angle = angle
        cam_x, cam_y = x + CAM_FORWARD_M * math.cos(heading), y + CAM_FORWARD_M * math.sin(heading)
        pts = np.stack([cam_x + dist * np.cos(heading - angle), cam_y + dist * np.sin(heading - angle)], axis=1)
        scan_truth_cm = None
        sector = {'min': None, 'angle': None, 'left': None, 'center': None, 'right': None}
        if hit.any():
            scan_truth_cm = float(np.median(100 * distance_to_walls(pts[hit], self.boxes, self.arena)))
            deg = np.degrees(angle)
            nearest = np.flatnonzero(hit)[np.argmin(dist[hit])]
            sector.update(min=float(dist[nearest]), angle=float(deg[nearest]))
            for name, mask in (('left', deg < -15), ('center', np.abs(deg) <= 15), ('right', deg > 15)):
                if (hit & mask).any():
                    sector[name] = float(dist[hit & mask].min())

        row = dict(v, sim_time_s=v['sim_time'], wall_clock_s=time.time() - self.t0, x=x, y=y,
                   heading_rad=heading, grid_row=grid_row, grid_col=grid_col, path_length_m=self.path,
                   lin_speed_mps=math.hypot(vel[0], vel[1]), ang_speed_radps=vel[5],
                   true_wall_m=true_wall, collided=collided, scan_hits=int(hit.sum()),
                   scan_min_m=sector['min'], scan_min_angle_deg=sector['angle'], scan_left_min_m=sector['left'],
                   scan_center_min_m=sector['center'], scan_right_min_m=sector['right'],
                   scan_vs_truth_cm=scan_truth_cm, ball_true_m=ball_true)
        self.steps_csv.writerow([f'{row[c]:.5f}' if c in PRECISE and isinstance(row.get(c), float) else _cell(row.get(c))
                                 for c in COLUMNS])

        # running totals
        s = self.stats
        self.n += 1
        s['lin_speed_sum'] += row['lin_speed_mps']
        s['net_ms_sum'] += v.get('net_ms') or 0.0
        s['min_true_wall_m'] = min(s['min_true_wall_m'], true_wall)
        if v.get('action') == 'turn':
            s['turning_steps'] += 1
        if scan_truth_cm is not None:
            self.err_truth.append(scan_truth_cm)
        if v.get('scan_vs_depth_cm') is not None:
            self.err_depth.append(v['scan_vs_depth_cm'])
        if v.get('net_agree_pct') is not None:
            self.agree.append(v['net_agree_pct'])

        # top-down map: path coloured by action, turns, wall contacts
        cur = self.px(x, y)
        if self.start_px is None:
            self.start_px = cur
        if self.prev_px is not None:
            cv2.line(self.trail, self.prev_px, cur, TURN_COLOR if v.get('action') == 'turn' else DRIVE_COLOR, 2)
        self.prev_px = cur
        kinds = []
        if v.get('turn_reason'):
            kinds.append('turn_' + v['turn_reason'])
            s['wall_turns' if v['turn_reason'] == 'wall' else 'random_turns'] += 1
            cv2.circle(self.trail, cur, 5, (0, 0, 0) if v['turn_reason'] == 'wall' else (150, 150, 150), 1)
        if collided:
            s['collision_steps'] += 1
            cv2.circle(self.trail, cur, 2, (0, 0, 255), -1)
            if not self.was_collided:
                s['collision_episodes'] += 1
                kinds.append('touch_wall')
                cv2.circle(self.trail, cur, 6, (0, 0, 255), -1)
        self.was_collided = collided
        self.last = dict(x=x, y=y, heading=heading, t=v['sim_time'])
        for kind in kinds:
            self._event(kind, row, frame, net_colors, scan)

        # scan dots on the real maze (every few steps) and scan.npz
        if self.n % SCAN_DOTS_EVERY == 0:
            if teacher is not None:
                self._dots(self.scan_map, teacher, cam_x, cam_y, heading, TEACHER_COLOR)
            self._dots(self.scan_map, scan, cam_x, cam_y, heading, SCAN_COLOR)
        if self.n % SCAN_STORE_EVERY == 0:
            st = self.scan_store
            st['t'].append(v['sim_time']); st['x'].append(x); st['y'].append(y); st['h'].append(heading)
            st['dist'].append(dist.astype(np.float32)); st['hit'].append(hit.copy())
            st['t_dist'].append(teacher[1].astype(np.float32) if teacher is not None else np.full(len(dist), np.nan, np.float32))
            st['t_hit'].append(teacher[2].copy() if teacher is not None else np.zeros(len(hit), bool))

        if self.n % FLUSH_EVERY == 0:
            self.steps_file.flush()
            self.events_file.flush()
        if self.n % SNAPSHOT_EVERY == 0:
            self.snapshot()
        s['log_ms_sum'] += 1000 * (time.perf_counter() - t_start)

    def _dots(self, img, scan, cam_x, cam_y, heading, color):
        angle, dist, hit = scan
        for a, d in zip(angle[hit], dist[hit]):
            cv2.circle(img, self.px(cam_x + d * math.cos(heading - a), cam_y + d * math.sin(heading - a)), 1, color, -1)

    def _event(self, kind, row, frame, net_colors, scan):
        picture = ''
        if self.event_counts.get(kind, 0) < EVENT_CAP:
            self.event_counts[kind] = self.event_counts.get(kind, 0) + 1
            h = frame.shape[0]
            panels = [frame, cv2.addWeighted(frame, 0.5, net_colors, 0.5, 0),
                      cv2.resize(draw_scan(*scan), (h, h))]
            img = np.hstack(panels)
            text = f"t={row['sim_time_s']:.2f}s {kind}  vision {_cell(row.get('vision_wall_m'))} m  " \
                   f"depth {_cell(row.get('depth_wall_m'))} m  true {row['true_wall_m']:.3f} m"
            cv2.putText(img, text, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
            picture = os.path.join('events', f"t{row['sim_time_s']:08.2f}_{kind}.png")
            cv2.imwrite(os.path.join(self.dir, picture), img)
        self.events_csv.writerow([_cell(x) for x in (
            row['sim_time_s'], row['step'], kind, row['x'], row['y'], row['heading_rad'],
            row.get('vision_wall_m'), row.get('depth_wall_m'), row['true_wall_m'], picture)])

    # ---- pictures, scan.npz, summary ---------------------------------------------------------------
    def _page(self, canvas, lines):
        """canvas under a white header; lines[0] and lines[1] are the title, the rest is small print."""
        band = np.full((HEADER_PX, canvas.shape[1], 3), 255, dtype=np.uint8)
        for i, line in enumerate(lines):
            big = i < 2
            cv2.putText(band, line, (6, 16 + 15 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.45 if big else 0.37,
                        (0, 0, 0) if big else (90, 90, 90), 1, cv2.LINE_AA)
        return np.vstack([band, canvas])

    def summary(self):
        s, n = self.stats, max(self.n, 1)
        sim_t = self.last['t'] if self.last else 0.0
        med = lambda a: float(np.median(a)) if a else None
        return dict(
            world=self.world_name, steps=self.n, sim_time_s=sim_t, wall_clock_s=time.time() - self.t0,
            path_length_m=self.path, mean_speed_mps=s['lin_speed_sum'] / n,
            turning_fraction=s['turning_steps'] / n, wall_turns=s['wall_turns'], random_turns=s['random_turns'],
            touch_episodes=s['collision_episodes'], touch_steps=s['collision_steps'],
            min_true_wall_m=None if s['min_true_wall_m'] == float('inf') else s['min_true_wall_m'],
            scan_vs_truth_cm_median=med(self.err_truth),
            scan_vs_truth_cm_mean=float(np.mean(self.err_truth)) if self.err_truth else None,
            scan_vs_truth_cm_p90=float(np.percentile(self.err_truth, 90)) if self.err_truth else None,
            scan_vs_depth_cm_median=med(self.err_depth),
            net_agree_pct_mean=float(np.mean(self.agree)) if self.agree else None,
            net_ms_mean=s['net_ms_sum'] / n, log_ms_per_step=s['log_ms_sum'] / n,
            event_pictures=dict(self.event_counts),
            outcome=self.outcome, outcome_time_s=self.outcome_time, ball_true_end_m=self.ball_true)

    def snapshot(self):
        sm = self.summary()
        traj = self.trail.copy()
        if self.start_px:
            cv2.circle(traj, self.start_px, 9, (0, 170, 0), 2)
        if self.last:
            self._marker(traj, self.last['x'], self.last['y'], self.last['heading'], (0, 0, 255) if self.was_collided else (0, 170, 0))
        cv2.imwrite(os.path.join(self.dir, 'trajectory.png'), self._page(traj, [
            f"{self.world_name}   sim time {sm['sim_time_s']:.1f} s   path {sm['path_length_m']:.2f} m   "
            f"mean speed {100 * sm['mean_speed_mps']:.1f} cm/s",
            f"turning {100 * sm['turning_fraction']:.0f}% of the time   turns: {sm['wall_turns']} wall, "
            f"{sm['random_turns']} random   wall contacts: {sm['touch_episodes']}",
            "blue = driving, orange = turning, green circle = start, arrow = heading",
            "black ring = turn because of a wall, grey ring = random turn, red = touching a wall (<4 cm)"]))
        e = self.err_truth
        far = (f"median {np.median(e):.1f} cm, mean {np.mean(e):.1f} cm, 90% under {np.percentile(e, 90):.1f} cm"
               if e else "n/a")
        cv2.imwrite(os.path.join(self.dir, 'scan_overlay.png'), self._page(self.scan_map, [
            f"{self.world_name}   camera scan points (red) vs depth teacher (green)",
            f"every {SCAN_DOTS_EVERY}th step, sim time {sm['sim_time_s']:.1f} s",
            "points should sit on the walls (0 cm = on or inside a wall); distance of the camera scan",
            f"to the nearest real wall, per step: {far}"]))
        st = self.scan_store
        if st['t']:
            np.savez_compressed(os.path.join(self.dir, 'scan.npz'), angle=self.scan_angle, t=np.array(st['t']),
                                x=np.array(st['x']), y=np.array(st['y']), heading=np.array(st['h']),
                                dist=np.array(st['dist']), hit=np.array(st['hit']),
                                teacher_dist=np.array(st['t_dist']), teacher_hit=np.array(st['t_hit']))
        with open(os.path.join(self.dir, 'summary.json'), 'w') as f:
            json.dump(sm, f, indent=2)

    def close(self):
        if self.n:
            self.snapshot()
        self.steps_file.close()
        self.events_file.close()
        print('run log saved:', self.dir)
