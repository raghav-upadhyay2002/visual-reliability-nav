from controller import Supervisor
import numpy as np
import random
import os
import cv2
import torch 
import torch.nn as nn
from torchvision.models.segmentation import lraspp_mobilenet_v3_large
from torchvision.models import MobileNet_V3_Large_Weights
from torchvision.models.segmentation import lraspp_mobilenet_v3_large
import time
import math
from camera_scan import camera_scan, draw_scan, wall_floor_boundary
from run_log import RunLog
from odometry import Odometry
from occupancy_map import OccupancyMap, CELL as occ_map_cell
from explorer import plan_to_frontier, plan_to_point, follow_path, draw_path, plan_cells_near, line_is_clear, is_frontier, plan_to_best_frontier
from ball import find_ball, BallSize, DEFAULT_RADIUS
from trial_judge import TrialJudge
from run_log import distance_to_walls

robot = Supervisor()
TIME_STEP = 64

camera = robot.getDevice('camera')
camera.enable(TIME_STEP)
width = camera.getWidth()
height = camera.getHeight()
print('camera width:', width, ' height:', height)



depth_sensor = robot.getDevice('depth_front')
HAS_DEPTH = depth_sensor is not None
if HAS_DEPTH:
    depth_sensor.enable(TIME_STEP)
    max_range = depth_sensor.getMaxRange()
    print('depth size:', depth_sensor.getWidth(), 'x', depth_sensor.getHeight(),
          ' max range:', max_range, 'm')
else:
    print('no depth sensor in this world: camera only')

MAX_SPEED= 6.0
left_motor= robot.getDevice('left wheel motor')
right_motor= robot.getDevice("right wheel motor")
left_motor.setPosition(float('inf'))
right_motor.setPosition(float('inf'))

CAM_HEIGHT= 0.0279
CAM_PITCH= 0.3
FLOOR, WALL, IGNORE= 0,1, 255


f= (width/2)/np.tan(camera.getFov()/2)
rows= np.arange(height)+0.5 - height/2
down= np.sin(CAM_PITCH) + np.cos(CAM_PITCH)*rows/f
floor_depth= np.where(down>0, CAM_HEIGHT/down, np.inf)


FORWARD_SPEED = float(os.environ.get('NAV_FORWARD', 0.5 * MAX_SPEED))
FAST_SPEED = float(os.environ.get('NAV_FAST', 5.8))   # rad/s on straight stretches of a planned path (motor limit 6.28)
TURN_SPEED = float(os.environ.get('NAV_TURN', 0.3 * MAX_SPEED))
WALL_TOO_CLOSE = 0.08
VISION_TOO_CLOSE = 0.09
NAV_MODE = os.environ.get('NAV_MODE', 'explore')   # 'explore' (drive to unknown areas) or 'wander' (old random driving)
MAX_MAP_RELAX = 3                                   # times the walls may be weakened when exploring finds no ball
LOOK_AROUND_STEPS = 80                              # first ~5 s: one full turn on the spot to see around
REPLAN_EVERY = 16                                   # steps between new plans (~1 s)
SETTLE_STEPS = 10           # first ~0.6 s: stand still -- the robot is still settling onto the floor and can't turn yet
MAX_WHEEL_CHANGE = 1.5      # rad/s per step: change wheel speeds gradually, so the robot doesn't rock (rocking fakes walls)
BLOCKED_STEPS = 30          # ~2 s of "wall too close" without getting free -> back up a little
BACKUP_STEPS = 10           # ~0.6 s of backing up
MAX_SIM_TIME = float(os.environ.get('NAV_MAX_TIME', '0'))   # timed trial: sim-time limit (0 = run freely)
# timed trials end like maze_nav (collision / success / timeout, see trial_judge.py); NAV_END_TRIAL=0 keeps the
# robot running after a success or collision (the first outcome is still recorded). Old name: NAV_END_ON_SUCCESS
END_TRIAL = os.environ.get('NAV_END_TRIAL', os.environ.get('NAV_END_ON_SUCCESS', '1')) == '1'
SPAWN_SEED = os.environ.get('MAZE_NAV_SPAWN_SEED')         # same start placement as a maze_nav eval trial
BALL_STOP = 0.094           # m: stop when the ball centre is measured this close to the robot centre (success is < 0.10)
ROBOT_RADIUS = 0.037        # m, e-puck body (only to keep the stop point clear of a bigger ball)
BALL_SERVO = 0.35           # m: closer than this, ball in view and a clear line on the map -> steer straight at it
LINE_CLEARANCE = 0.045      # m: map walls must be at least this far from the straight line to the ball
CAM_FORWARD = 0.03          # m, the camera is this far in front of the robot centre
GOOD_BALL_PIXELS = 150      # a smaller ball blob is only a glimpse: its distance is not trusted
GLIMPSE_DIST = 0.5          # m: after a glimpse, drive at most this far towards the ball to get a proper look
turn_steps_left = 0
turn_direction = 1



SAVE_EVERY = 8
# Batch runs set these from outside (defaults keep the interactive behaviour):
#   LEARN_MAX_PAIRS  how many pairs to save (0 = save none)
#   LEARN_BATCH      '1' hides the OpenCV windows and quits Webots once MAX_PAIRS are saved
MAX_PAIRS = int(os.environ.get('LEARN_MAX_PAIRS', '0'))
BATCH = os.environ.get('LEARN_BATCH') == '1'
#   LEARN_STEER      'depth' steers by the depth sensor instead of the camera, for collecting pairs in
#                    worlds where the network can't be trusted yet (ignored if the world has no depth sensor)
STEER_WITH_DEPTH = os.environ.get('LEARN_STEER') == 'depth' and HAS_DEPTH
if STEER_WITH_DEPTH:
    print('steering by the depth sensor (LEARN_STEER=depth)')
#   LEARN_LOG        '1' / '0' writes / skips the run log in controllers/new_main/logs (for analysis only;
#                    default: on, but off in batch runs)
LOGGING = os.environ.get('LEARN_LOG', '0' if BATCH else '1') == '1'


def show(name, image):
    if not BATCH:
        cv2.imshow(name, image)


world_name = os.path.splitext(os.path.basename(robot.getWorldPath()))[0]
data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'learn_data', world_name)
if HAS_DEPTH:
    os.makedirs(os.path.join(data_dir, 'rgb'), exist_ok=True)
    os.makedirs(os.path.join(data_dir, 'label'), exist_ok=True)
    print('saving pairs to:', os.path.abspath(data_dir))
step = 0
pairs_saved = 0
nearest_wall = float('inf')   # depth distance of the previous step; only read when STEER_WITH_DEPTH

model = lraspp_mobilenet_v3_large(weights=None, weights_backbone=None, num_classes=2)
model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'learn_data', 'floor_wall_mobilenet.pt')
model.load_state_dict(torch.load(model_path))
model.eval()
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
NET_SIZE = (128, 96)
print('network loaded from', os.path.abspath(model_path))

# timed trials are scored exactly like maze_nav (simulator truth; ends the trial, never steers)
judge = None
if MAX_SIM_TIME or SPAWN_SEED is not None:
    judge = TrialJudge(robot, TIME_STEP, MAX_SIM_TIME, SPAWN_SEED)
    print('trial scoring: like maze_nav (collision < 4 cm, success < 10 cm from the ball start, timeout '
          f'{MAX_SIM_TIME:.0f} s)' + (f', spawn seed {SPAWN_SEED}' if SPAWN_SEED is not None else ''))
    for problem in judge.problems:
        print('!!! TRIAL SCORING WARNING:', problem)

run_log = None
if LOGGING:
    try:
        run_log = RunLog(robot, world_name, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs'), dict(
            steering='depth' if STEER_WITH_DEPTH else 'camera', has_depth=HAS_DEPTH,
            vision_too_close_m=VISION_TOO_CLOSE, wall_too_close_m=WALL_TOO_CLOSE,
            forward_speed=FORWARD_SPEED, turn_speed=TURN_SPEED, time_step_ms=TIME_STEP,
            model=model_path, model_bytes=os.path.getsize(model_path),
            model_modified=time.ctime(os.path.getmtime(model_path)),
            max_pairs=MAX_PAIRS, batch=BATCH, camera_height_m=CAM_HEIGHT, camera_pitch_rad=CAM_PITCH,
            camera_size=[width, height], camera_fov=camera.getFov()))
    except Exception as err:
        print('run log disabled:', err)

left_sensor = robot.getDevice('left wheel sensor')
right_sensor = robot.getDevice('right wheel sensor')
left_sensor.enable(TIME_STEP)
right_sensor.enable(TIME_STEP)
odo_cmd = Odometry()          # estimate A: from the speeds we commanded
odo_enc = Odometry()          # estimate B: from the wheel encoders
occ_map = OccupancyMap()
path = None
no_plan_steps = 0
nav_state = prev_nav_state = ''   # what the robot is doing: settle, look around, follow, wall, back up, no plan, explored, wander
wall_side = 0                     # turn direction kept while a wall is too close (no flip-flopping)
blocked_steps = 0                 # how long a wall has been too close in a row
backup_left = 0                   # steps of backing up still to do
map_relaxed = 0                   # how often the map's walls were weakened after running out of frontiers
frontier_goal = None              # the frontier the robot is driving to (kept until reached or seen past)
done_frontiers = set()            # planning squares of frontiers already visited (never chosen as a goal again)
ball_xy = None                    # where the robot thinks the ball is (its own map frame), once seen
ball_est = None                   # estimated distance robot centre -> ball centre
ball_xy_good = False              # True once ball_xy comes from a proper view (not just a glimpse)
search_steps = 0                  # steps spent turning at the remembered ball spot without seeing the ball
path_to_ball = False              # True while the current path leads to the ball
at_ball_steps = 0                 # steps spent at the ball
ball_size = BallSize()            # the ball's radius, measured from the camera while it is in full view
prev_enc = None
prev_gray = None              # small grey copy of the previous camera picture
left_cmd = right_cmd = 0.0    # speeds set on the previous step (none yet)

# truth, for checking only (never used for driving)
self_node = robot.getSelf()
start = None
true_turned = 0.0
prev_true_heading = None


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def ramp(current, target, max_change=MAX_WHEEL_CHANGE):
    """move a wheel speed towards its target, at most max_change per step"""
    return current + max(-max_change, min(max_change, target - current))


while robot.step(TIME_STEP) != -1:
    if not judge and MAX_SIM_TIME and robot.getTime() >= MAX_SIM_TIME:
        print(f'time limit reached ({MAX_SIM_TIME:.0f} s of sim time)')
        break
    step += 1
    turn_reason = ''
    teacher = None
    agree = robot_level = bottom_ratio = scan_vs_depth_cm = None   # only set when there is a depth sensor

    # 0. dead reckoning: how did we move during the last 64 ms? (wheels only)
    dt = TIME_STEP / 1000
    odo_cmd.move(left_cmd * dt, right_cmd * dt)
    enc = (left_sensor.getValue(), right_sensor.getValue())
    if prev_enc is not None:
        odo_enc.move(enc[0] - prev_enc[0], enc[1] - prev_enc[1])
    prev_enc = enc

    # 1. camera picture
    raw = camera.getImage()
    img = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 4))
    img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    gray_small = cv2.cvtColor(cv2.resize(img_bgr, (64, 48), interpolation=cv2.INTER_AREA),
                              cv2.COLOR_BGR2GRAY).astype(np.float32)
    image_change = None if prev_gray is None else float(np.abs(gray_small - prev_gray).mean())
    prev_gray = gray_small
    show('camera', img_bgr)

    # 2. network guess: floor or wall for every pixel (camera only)
    small = cv2.resize(img_bgr, NET_SIZE, interpolation=cv2.INTER_AREA)
    small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    x = torch.tensor(small, dtype=torch.float32).permute(2, 0, 1)[None] / 255.0
    t0 = time.perf_counter()
    with torch.no_grad():
        guess_small = model((x - MEAN) / STD)['out'].argmax(dim=1)[0].numpy().astype(np.uint8)
    net_ms = 1000 * (time.perf_counter() - t0)
    guess = cv2.resize(guess_small, (width, height), interpolation=cv2.INTER_NEAREST)

    # 2b. the target ball: find it, and don't let it count as a wall (it is the goal)
    ball = find_ball(img_bgr, camera.getFov(), CAM_PITCH, CAM_HEIGHT, ball_size.value())
    ball_size.add(ball)                       # measure the ball's size while it is in full view
    if ball is not None:
        guess[ball['mask'] & (guess == WALL)] = FLOOR

    net_colors = np.zeros((height, width, 3), dtype=np.uint8)
    net_colors[guess == FLOOR] = (0, 200, 0)
    net_colors[guess == WALL] = (0, 0, 220)
    show('network guess', cv2.addWeighted(img_bgr, 0.5, net_colors, 0.5, 0))

    # 3. how far is the wall straight ahead (camera only)
    middle_guess = guess[:, width // 3 : 2 * width // 3]
    lowest_wall_row, _ = wall_floor_boundary(middle_guess == WALL)   # robust to small wrong blobs near the bottom
    has_wall = lowest_wall_row >= 0
    column_dist = np.full(lowest_wall_row.shape, np.inf)
    column_dist[has_wall] = floor_depth[lowest_wall_row[has_wall]]
    vision_wall = np.percentile(column_dist, 10, method='lower')

    scan_angle, scan_dist, scan_hit = camera_scan(guess, CAM_HEIGHT, CAM_PITCH, camera.getFov())
    occ_map.add_scan(odo_cmd.x, odo_cmd.y, odo_cmd.heading, scan_angle, scan_dist, scan_hit)
    occ_map.clear_footprint(odo_cmd.x, odo_cmd.y)
    ball_now = None                               # distance robot centre -> ball centre, from this picture
    if ball is not None:
        search_steps = 0
        ahead = CAM_FORWARD + ball['dist'] * math.cos(ball['bearing'])   # ball centre in the robot's frame
        aside = ball['dist'] * math.sin(ball['bearing'])
        ball_now = math.hypot(ahead, aside)
        # remember where the ball is, in the robot's own map frame (also when it runs off the picture
        # edge: close up that is the normal view of it)
        good = ball['pixels'] >= GOOD_BALL_PIXELS
        if not good:
            # a glimpse (small, maybe half hidden behind a wall end): its distance is unreliable, often
            # far too long. Remember a point in the ball's DIRECTION instead, no farther than the open
            # floor the camera sees that way: driving there gives a proper look at the ball.
            beam = int(np.argmin(np.abs(scan_angle - ball['bearing'])))
            free = scan_dist[beam] if scan_hit[beam] else GLIMPSE_DIST
            d = min(ball['dist'], max(0.15, free - 0.1), GLIMPSE_DIST)
            ahead, aside = CAM_FORWARD + d * math.cos(ball['bearing']), d * math.sin(ball['bearing'])
        seen = (odo_cmd.x + ahead * math.cos(odo_cmd.heading) + aside * math.sin(odo_cmd.heading),
                odo_cmd.y + ahead * math.sin(odo_cmd.heading) - aside * math.cos(odo_cmd.heading))
        if good and ball_xy_good:
            ball_xy = (0.5 * (ball_xy[0] + seen[0]), 0.5 * (ball_xy[1] + seen[1]))
        elif good or not ball_xy_good:            # a proper view replaces glimpses; a newer glimpse an older one
            ball_xy = seen
        ball_xy_good = ball_xy_good or good
    if ball_now is not None:                      # the picture is the best guess while the ball is in view
        ball_est = ball_now
    else:                                         # otherwise use the remembered spot
        ball_est = None if ball_xy is None else math.hypot(ball_xy[0] - odo_cmd.x, ball_xy[1] - odo_cmd.y)
    map_img = occ_map.draw(odo_cmd.x, odo_cmd.y, odo_cmd.heading)
    if path:
        draw_path(map_img, path, odo_cmd.x, odo_cmd.y)
    show('map', map_img)
    show('camera scan', draw_scan(scan_angle, scan_dist, scan_hit))

    # 4. steering (camera only, unless LEARN_STEER=depth)
    too_close = nearest_wall < WALL_TOO_CLOSE if STEER_WITH_DEPTH else vision_wall < VISION_TOO_CLOSE
    radius_now = ball_size.value() or DEFAULT_RADIUS
    stop_at = max(BALL_STOP, ROBOT_RADIUS + radius_now + 0.004)   # never closer than 4 mm from touching
    # route to the ball on the map (once it has been seen), replanned every REPLAN_EVERY steps. With no
    # known route yet the robot keeps exploring (below) and tries again at the next replan.
    ball_route_ok = False
    if ball_xy is not None and at_ball_steps == 0 and not (STEER_WITH_DEPTH or NAV_MODE == 'wander'):
        near = math.hypot(ball_xy[0] - odo_cmd.x, ball_xy[1] - odo_cmd.y) < 0.15
        if path_to_ball and path and step % REPLAN_EVERY != 0:
            ball_route_ok = True
        elif near:                                   # route done: face the ball and creep up to it
            path, path_to_ball, ball_route_ok = None, False, True
        elif step % REPLAN_EVERY == 0 or path_to_ball or (path is None and ball is not None):
            route = plan_to_point(occ_map, odo_cmd.x, odo_cmd.y, ball_xy[0], ball_xy[1], reach=0.12)
            if route is not None:
                path, path_to_ball, ball_route_ok = route, True, True
            elif path_to_ball:
                path, path_to_ball = None, False
    # steer straight at the ball only if it is in view, close, and the map shows a clear line to it
    # (a wall corner between robot and ball would otherwise be scraped)
    servo_ok = False
    if ball_xy is not None and ball is not None and ball_est <= BALL_SERVO:
        h = odo_cmd.heading
        bx = odo_cmd.x + ball_est * math.cos(h - ball['bearing'])
        by = odo_cmd.y + ball_est * math.sin(h - ball['bearing'])
        servo_ok = line_is_clear(occ_map, odo_cmd.x, odo_cmd.y, bx, by, end_gap=stop_at, clearance=LINE_CLEARANCE)
        wall_before_ball = too_close and vision_wall < ball['dist'] - radius_now
        servo_ok = servo_ok and not wall_before_ball
    if step <= SETTLE_STEPS:
        # start: stand still while the robot settles onto the floor (it can't turn yet; this would fool the odometry)
        nav_state = 'settle'
        target_left = target_right = 0.0
    elif STEER_WITH_DEPTH or NAV_MODE == 'wander':
        # old random wandering (still used for collecting training pairs)
        nav_state = 'wander'
        if turn_steps_left == 0 and (too_close or random.random() < 0.02):
            turn_direction = random.choice([1, -1])
            turn_steps_left = random.randint(5, 25)
            turn_reason = 'wall' if too_close else 'random'
        if turn_steps_left > 0:
            target_left, target_right = -turn_direction * TURN_SPEED, turn_direction * TURN_SPEED
            turn_steps_left -= 1
        else:
            target_left = target_right = FORWARD_SPEED
    elif step <= SETTLE_STEPS + LOOK_AROUND_STEPS and ball_xy is None:
        # then one full turn on the spot so the map knows what is around
        nav_state = 'look around'
        target_left, target_right = -TURN_SPEED, TURN_SPEED
    elif at_ball_steps > 0 or (ball is not None and ball_est <= stop_at):
        # at the ball: stop (the trial is a success if the ball centre is within 10 cm)
        nav_state = 'at ball'
        target_left = target_right = 0.0
        at_ball_steps += 1
    elif backup_left > 0:
        # stuck in front of a "wall" for too long: back up a little, then plan again
        nav_state = 'back up'
        target_left = target_right = -0.5 * FORWARD_SPEED
        backup_left -= 1
        if backup_left == 0:
            path = None
    elif servo_ok:
        # ball close, in view, and the map shows a clear straight line to it: steer straight at it, slowly
        nav_state = 'to ball'
        path, path_to_ball = None, False
        angle = -ball['bearing']                    # + = ball on the left
        if abs(angle) > 0.5:
            side = 1 if angle > 0 else -1
            target_left, target_right = -side * TURN_SPEED, side * TURN_SPEED
        else:                                       # slow down as the ball gets near
            forward = FORWARD_SPEED * min(0.5, max(0.15, (ball_est - BALL_STOP) / 0.2))
            target_left = forward - TURN_SPEED * angle
            target_right = forward + TURN_SPEED * angle
    elif ball_xy is not None and ball_route_ok:
        # ball seen before and the map has a route to it: follow the route
        nav_state = 'to ball'
        wheels = follow_path(path, odo_cmd.x, odo_cmd.y, odo_cmd.heading, FORWARD_SPEED, TURN_SPEED,
                             fast_speed=FAST_SPEED) if path else None
        if wheels is None and ball is None and math.hypot(ball_xy[0] - odo_cmd.x, ball_xy[1] - odo_cmd.y) < 0.15:
            # at the remembered spot but the ball is not in view (a glimpse was misjudged, or the ball is
            # not where it seemed): turn on the spot to look for it; after a full turn, forget the spot
            # and go back to exploring (the next sighting sets a new one)
            nav_state = 'search ball'
            path, path_to_ball = None, False
            target_left, target_right = -TURN_SPEED, TURN_SPEED
            search_steps += 1
            if search_steps > LOOK_AROUND_STEPS:
                ball_xy, ball_xy_good, search_steps = None, False, 0
        elif wheels is None:                        # path ended or no path: face the ball and creep to it
            path, path_to_ball = None, False
            if ball is not None:                    # in view: aim at what the camera sees
                angle = -ball['bearing']
            else:
                angle = wrap(math.atan2(ball_xy[1] - odo_cmd.y, ball_xy[0] - odo_cmd.x) - odo_cmd.heading)
            if abs(angle) > 0.3:
                side = 1 if angle > 0 else -1
                target_left, target_right = -side * TURN_SPEED, side * TURN_SPEED
            else:                                   # keep steering at it while creeping (not just straight)
                target_left = 0.5 * FORWARD_SPEED - TURN_SPEED * angle
                target_right = 0.5 * FORWARD_SPEED + TURN_SPEED * angle
        else:
            target_left, target_right = wheels
        if too_close and target_left > 0 and target_right > 0:   # never drive straight into a close wall
            if wall_side == 0:
                wall_side = 1 if target_right >= target_left else -1
            target_left, target_right = -wall_side * TURN_SPEED, wall_side * TURN_SPEED
            blocked_steps += 1
            if blocked_steps >= BLOCKED_STEPS:
                backup_left = BACKUP_STEPS
                wall_side = blocked_steps = 0
        elif not too_close:
            wall_side = blocked_steps = 0
    else:
        # explore: drive to the nearest edge of the unknown
        path_to_ball = False
        if path is None or step % REPLAN_EVERY == 0:
            # keep driving to the same frontier while it is still one (switching goals every replan made
            # the robot zig-zag between nearby frontiers); pick a new one when it is seen past or unreachable
            path = None
            if frontier_goal is not None and is_frontier(occ_map, *frontier_goal):
                path = plan_to_point(occ_map, odo_cmd.x, odo_cmd.y, *frontier_goal, reach=0.06)
            if path is None:
                path = plan_to_best_frontier(occ_map, odo_cmd.x, odo_cmd.y, odo_cmd.heading, ignore=done_frontiers)
            if path is None:                     # nothing farther away: also try frontiers close by
                path = plan_to_frontier(occ_map, odo_cmd.x, odo_cmd.y, min_distance=0.06, ignore=done_frontiers)
            frontier_goal = path[-1] if path else None
        wheels = follow_path(path, odo_cmd.x, odo_cmd.y, odo_cmd.heading, FORWARD_SPEED, TURN_SPEED,
                             fast_speed=FAST_SPEED) if path else None
        if wheels is None:
            if path:                             # goal reached: never pick this spot again
                done_frontiers |= plan_cells_near(occ_map, *path[-1])
            frontier_goal = None
            path = None                          # goal reached, or nothing reachable: look around
            no_plan_steps += 1
            wall_side = blocked_steps = 0
            if no_plan_steps <= LOOK_AROUND_STEPS:
                nav_state = 'no plan'
                target_left, target_right = -TURN_SPEED, TURN_SPEED
            elif map_relaxed < MAX_MAP_RELAX:
                # nothing left to explore, but no ball: some 'walls' on the map are probably wrong (a wall
                # end smeared across an opening closes a passage). Weaken all walls and forget the visited
                # frontiers: real walls come back as soon as the camera sees them again, false ones don't
                nav_state = 'relax map'
                occ_map.logodds[occ_map.logodds > 0] *= 0.3
                done_frontiers.clear()
                no_plan_steps = 0
                map_relaxed += 1
                target_left = target_right = 0.0
            else:
                nav_state = 'explored'
                target_left = target_right = 0.0
        else:
            no_plan_steps = 0
            nav_state = 'follow'
            target_left, target_right = wheels
            if too_close and target_left > 0 and target_right > 0:   # never drive straight into a close wall
                if wall_side == 0:                                   # pick a side once and keep it
                    wall_side = 1 if target_right >= target_left else -1
                nav_state = 'wall'
                target_left, target_right = -wall_side * TURN_SPEED, wall_side * TURN_SPEED
                blocked_steps += 1
                if blocked_steps >= BLOCKED_STEPS:
                    backup_left = BACKUP_STEPS
                    wall_side = blocked_steps = 0
            elif not too_close:
                wall_side = blocked_steps = 0
    left_cmd = ramp(left_cmd, target_left)
    right_cmd = ramp(right_cmd, target_right)
    if nav_state != prev_nav_state and nav_state not in ('wander', 'settle'):
        turn_reason = nav_state                  # logged once, on the step the state changes
    prev_nav_state = nav_state
    left_motor.setVelocity(left_cmd)
    right_motor.setVelocity(right_cmd)

    # 5. checking against depth (only in worlds that have the depth sensor)
    if HAS_DEPTH:
        depth = np.array(depth_sensor.getRangeImage(data_type="list"), dtype=np.float32).reshape((height, width))
        depth_view = np.clip(depth / 1.0, 0, 1)
        depth_view = (255 * (1 - depth_view)).astype(np.uint8)
        show('depth', depth_view)

        valid = np.isfinite(depth) & (depth < 0.999 * max_range)
        is_wall = depth < 0.98 * floor_depth[:, None]
        labels = np.full((height, width), IGNORE, dtype=np.uint8)
        labels[valid & ~is_wall] = FLOOR
        labels[valid & is_wall] = WALL
        bottom_ratio = np.median(depth[175:, :] / floor_depth[175:, None])
        robot_level = 0.995 < bottom_ratio < 1.005
        teacher = camera_scan(labels, CAM_HEIGHT, CAM_PITCH, camera.getFov())
        teacher_angle, teacher_dist, teacher_hit = teacher
        both = scan_hit & teacher_hit
        if robot_level and both.any():
            scan_vs_depth_cm = 100 * np.median(np.abs(scan_dist[both] - teacher_dist[both]))
            if step % 16 == 0:
                print(f'scan vs depth: median error {scan_vs_depth_cm:.1f} cm over {both.sum()} directions')

        known = labels != IGNORE
        agree = (guess[known] == labels[known]).mean()

        middle = labels[:, width // 3 : 2 * width // 3]
        middle_depth = depth[:, width // 3 : 2 * width // 3]
        wall_pixels = middle == WALL
        if wall_pixels.any():
            nearest_wall = middle_depth[wall_pixels].min()
        else:
            nearest_wall = float('inf')

        if step % 16 == 0:
            if robot_level:
                print(f'network agrees with depth answer: {100 * agree:.1f}%   ({net_ms:.0f} ms per guess)')
            else:
                print('robot tipped: depth answer not trustworthy, skipping this check')
            print(f'wall distance   depth: {nearest_wall:.3f} m   vision: {vision_wall:.3f} m')

        colors = np.zeros((height, width, 3), dtype=np.uint8)
        colors[labels == FLOOR] = (0, 200, 0)
        colors[labels == WALL] = (0, 0, 220)
        colors[labels == IGNORE] = (128, 128, 128)
        show('floor/wall', cv2.addWeighted(img_bgr, 0.5, colors, 0.5, 0))

        if step > 20 and robot_level and step % SAVE_EVERY == 0 and pairs_saved < MAX_PAIRS:
            name = f"{pairs_saved:06d}.png"
            cv2.imwrite(os.path.join(data_dir, 'rgb', name), img_bgr)
            cv2.imwrite(os.path.join(data_dir, 'label', name), labels)
            pairs_saved += 1
            if pairs_saved == MAX_PAIRS:
                print('done: saved', MAX_PAIRS, 'pairs')
                if BATCH:
                    robot.simulationQuit(0)
                    break

    elif step % 16 == 0:
        print(f'wall ahead (vision only): {vision_wall:.3f} m   ({net_ms:.0f} ms per guess)')

    # 6. check dead reckoning and the map against the truth (analysis only)
    pos, ori = self_node.getPosition(), self_node.getOrientation()
    true_heading = math.atan2(ori[3], ori[0])
    if start is None:
        start = (pos[0], pos[1], true_heading)
    dx, dy = pos[0] - start[0], pos[1] - start[1]
    true_x = dx * math.cos(start[2]) + dy * math.sin(start[2])
    true_y = -dx * math.sin(start[2]) + dy * math.cos(start[2])
    true_h = wrap(true_heading - start[2])
    if prev_true_heading is not None:
        true_turned += abs(wrap(true_heading - prev_true_heading))
    prev_true_heading = true_heading
    odo_err_cm = 100 * math.hypot(odo_cmd.x - true_x, odo_cmd.y - true_y)
    odo_err_deg = math.degrees(wrap(odo_cmd.heading - true_h))
    map_ok_pct = None
    if step % 32 == 0:
        for name, o in (('commanded', odo_cmd), ('encoders ', odo_enc)):
            err_cm = 100 * math.hypot(o.x - true_x, o.y - true_y)
            err_deg = math.degrees(wrap(o.heading - true_h))
            best_base = o.b * o.turned / true_turned if true_turned > 0 else float('nan')
            print(f'{name}  error {err_cm:5.1f} cm  {err_deg:+6.1f} deg   (wheel base that would fit: {1000 * best_base:.1f} mm)')
    if step % 64 == 0 and run_log:
        walls = occ_map.wall_points()
        if len(walls):
            sx, sy, sh = start
            wx = sx + walls[:, 0] * math.cos(sh) - walls[:, 1] * math.sin(sh)
            wy = sy + walls[:, 0] * math.sin(sh) + walls[:, 1] * math.cos(sh)
            off = distance_to_walls(np.stack([wx, wy], axis=1), run_log.boxes, run_log.arena)
            map_ok_pct = 100 * np.mean(off <= 0.03)
            print(f'map: {occ_map.known_area():.2f} m2 known, {len(walls)} wall squares, '
                  f'{map_ok_pct:.0f}% within 3 cm of a real wall (median {100 * np.median(off):.1f} cm)')
        cv2.imwrite(os.path.join(run_log.dir, 'map.png'),
                    occ_map.draw_all(odo_cmd.x, odo_cmd.y, odo_cmd.heading, path))
        cv2.imwrite(os.path.join(run_log.dir, 'map_vs_truth.png'), run_log.map_vs_truth(
            occ_map.logodds, occ_map_cell, start, (odo_cmd.x, odo_cmd.y, odo_cmd.heading), path))
        np.savez_compressed(os.path.join(run_log.dir, 'map.npz'), logodds=occ_map.logodds.astype(np.float16),
                            odo=np.array([odo_cmd.x, odo_cmd.y, odo_cmd.heading]), start_true=np.array(start),
                            path=np.array(path if path else np.zeros((0, 2))),
                            done=np.array(sorted(done_frontiers)).reshape(-1, 2), sim_time=robot.getTime())

    # trial over? (maze_nav's rules, see trial_judge.py). maze_nav checks at the top of its loop; here it is
    # checked at the end, so this step's row is still written. Nothing has moved since the camera picture
    # of this step (the simulator only advances in robot.step), so the outcome is exactly the same.
    outcome = judge.check(robot.getTime()) if judge else None

    # 7. run log (analysis only; records what happened on this step, changes nothing)
    if run_log:
        run_log.step(dict(
            step=step, sim_time=robot.getTime(),
            action='turn' if left_cmd != right_cmd else 'forward',
            turn_dir=turn_direction if left_cmd != right_cmd else 0, turn_steps_left=turn_steps_left,
            turn_reason=turn_reason, steer='depth' if STEER_WITH_DEPTH else 'camera',
            left_cmd=left_cmd, right_cmd=right_cmd,
            vision_wall_m=vision_wall, depth_wall_m=nearest_wall if HAS_DEPTH else None, too_close=too_close,
            scan_vs_depth_cm=scan_vs_depth_cm,
            net_agree_pct=100 * agree if agree is not None and robot_level else None, robot_level=robot_level,
            bottom_ratio=bottom_ratio, net_ms=net_ms,
            image_change=image_change,
            nav_state=nav_state, odo_x=odo_cmd.x, odo_y=odo_cmd.y, odo_heading_rad=odo_cmd.heading,
            odo_err_cm=odo_err_cm, odo_err_deg=odo_err_deg, map_known_m2=occ_map.known_area(),
            map_wall_ok_pct=map_ok_pct, plan_points=len(path) if path else 0,
            ball_seen=ball is not None, ball_pixels=ball['pixels'] if ball else None,
            ball_est_m=ball_est, ball_radius_m=ball_size.value(),
            ball_method=ball['method'] if ball else None,
            trial_dist_m=judge.dist if judge else None, trial_clearance_m=judge.clearance if judge else None,
            pairs_saved=pairs_saved,
        ), (scan_angle, scan_dist, scan_hit), teacher, img_bgr, net_colors)
        show('maze map', run_log.live_image())

    if not BATCH:
        cv2.waitKey(1)
    if outcome and (END_TRIAL or outcome == 'timeout'):
        print(f'TRIAL OUTCOME: {outcome} at {robot.getTime():.1f} s (distance to the ball start '
              f'{100 * judge.dist:.2f} cm)', flush=True)
        break
    if at_ball_steps == 16:
        print(f'at the ball after {robot.getTime():.1f} s (the robot thinks so; ball radius measured '
              f'{100 * radius_now:.2f} cm)')
        if judge:
            # the robot has stopped for good: nothing can change any more, so a timed trial ends here.
            # Same result maze_nav's rules would give: success if within 10 cm, else (later) a timeout.
            outcome = judge.check(robot.getTime()) or judge.outcome or 'timeout'
            judge.outcome = judge.outcome or outcome
            judge.outcome_time = judge.outcome_time or robot.getTime()
            print(f'TRIAL OUTCOME: {judge.outcome} (robot stopped; distance to the ball start {100 * judge.dist:.2f} cm)', flush=True)
            break

if run_log:
    if judge:
        run_log.outcome = judge.outcome or 'timeout'
        run_log.outcome_time = judge.outcome_time
    run_log.close()
if MAX_SIM_TIME:
    robot.simulationQuit(0)
