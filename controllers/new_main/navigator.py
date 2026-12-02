"""Navigator: drive through an unknown maze and find the red ball, using the camera to see.

What the robot uses:
    camera                  -> wall network (walls) and a colour check (ball)
    wheel encoders + gyro   -> odometry (where am I, relative to my start)
Nothing else. The simulator's truth is only used by run_judge.py to score the run, never to drive.

Every step (64 ms):
    1. odometry update
    2. camera picture -> wall mask (network) -> fake lidar scan -> add to the map
    3. look for the ball, remember where it is on the map
    4. decide wheel speeds:
         start:     stand still a moment, then turn once on the spot to look around
         ball seen: plan a path to it, and drive straight at it for the last part
         otherwise: explore -- plan a path to the nearest frontier (edge of the unexplored space)
       and a safety rule on top: never drive forward into a wall the camera sees right in front
    5. the run judge checks success / collision / timeout (scoring only)

Settings (environment variables):
    NAV_WALLS=true  DIAGNOSTIC ONLY: use the simulator's true wall mask instead of the network,
                    to measure how good the controller is with perfect wall perception
                    (the true mask does not get worse under a camera corruption; only the ball check does)
    NAV_SHOW=0      no live windows (faster batch runs)
    NAV_BATCH=1     quit Webots when the run is over
    NAV_CORRUPTION, NAV_SEVERITY   make the camera picture worse on purpose, see camera_corruption.py
    NAV_LOG_DIR     record every step into this folder (data for the failure predictor), see run_logger.py
    and the run judge's settings (NAV_START, NAV_MAX_TIME, NAV_RESULTS), see run_judge.py
"""

import math
import os
import sys

import cv2
import numpy as np

from ball import find_ball
from camera_corruption import CameraCorruption
from grid_map import GridMap
from odometry import Odometry, wrap
from planner import Planner, TIGHT_CLEARANCE
from run_judge import RunJudge
from run_logger import RunLogger
from wall_scan import WallScan

# ---- settings ----
STEP_MS = 64            # one control step
FORWARD = 4.0           # rad/s wheel speed when driving (e-puck maximum 6.28; 4.0 rad/s = 8 cm/s)
FAST = 6.0              # rad/s on straight stretches
MAX_SPEED = 6.28        # rad/s, the motors' limit
TURN = 2.0              # rad/s wheel speed when turning on the spot
MAX_CHANGE = 1.5        # rad/s, largest wheel-speed change per step (sudden changes make the robot rock,
                        #    and a rocking camera sees fake walls)
SETTLE_S = 0.6          # s, stand still at the start (the robot is still settling onto the floor)
REPLAN_S = 1.0          # s, make a new plan this often
LOOKAHEAD = 0.08        # m, the path follower aims at the path point this far ahead (small = corners are not cut)
STOP_AHEAD = 0.06       # m from the camera: a wall this close straight ahead blocks driving forward
BLOCKED_S = 2.0         # s, blocked this long -> back up a little
BACKUP_S = 0.6          # s of backing up
BALL_NEAR = 0.35        # m, closer than this (ball in view, clear line): steer straight at the ball
BALL_CONFIRM = 3        # trust a ball only after seeing it this many pictures in a row, in the same direction
BALL_DONE = 0.075       # m, robot centre this close to the ball's estimated spot: the robot believes it is there
                        #    and stops (the run judge usually ends the run earlier, at 10 cm from the ball)

WALLS = os.environ.get('NAV_WALLS', 'network')
SHOW = os.environ.get('NAV_SHOW', '1') != '0'
BATCH = os.environ.get('NAV_BATCH') == '1'


def load_wall_network():
    """The trained wall network (network/network.py), on the GPU if there is one."""
    import torch
    project = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, os.path.join(project, 'network'))
    from network import WallNet, to_tensor
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = WallNet(pretrained=False).to(device)
    net.load_state_dict(torch.load(os.path.join(project, 'network', 'wall_net_full.pt'), map_location=device))
    net.eval()
    print(f'navigator: wall network loaded on {device}')

    def wall_mask(picture):
        with torch.no_grad():
            scores = net(to_tensor(picture[None]).to(device))
        return (scores[0, 0] > 0).cpu().numpy()
    return wall_mask


def true_wall_mask(camera):
    """DIAGNOSTIC ONLY: walls from the simulator's segmentation picture (pure red = wall)."""
    w, h = camera.getWidth(), camera.getHeight()
    seg = np.frombuffer(camera.getRecognitionSegmentationImage(), np.uint8).reshape(h, w, 4)
    return (seg[:, :, 2] == 255) & (seg[:, :, 1] == 0) & (seg[:, :, 0] == 0)


class Navigator:
    def __init__(self, robot, basic_step):
        self.robot = robot
        self.step_ms = max(basic_step, STEP_MS // basic_step * basic_step)
        self.camera = robot.getDevice('camera')
        self.camera.enable(self.step_ms)
        if WALLS == 'true':
            self.camera.recognitionEnable(self.step_ms)
            self.camera.enableRecognitionSegmentation()
            self.wall_mask = lambda picture: self.corruption.visible_part(true_wall_mask(self.camera))
            print('navigator: DIAGNOSTIC RUN, true wall masks from the simulator (NAV_WALLS=true)')
        else:
            self.wall_mask = load_wall_network()
        self.width, self.height = self.camera.getWidth(), self.camera.getHeight()
        self.left_motor = robot.getDevice('left wheel motor')
        self.right_motor = robot.getDevice('right wheel motor')
        for motor in (self.left_motor, self.right_motor):
            motor.setPosition(float('inf'))
            motor.setVelocity(0.0)

        self.judge = RunJudge(robot, walls=WALLS)   # scoring only (may also move robot/ball to the chosen start)
        self.corruption = CameraCorruption(self.judge.world, self.judge.start_name)
        self.logger = RunLogger(robot, self.camera, self.step_ms, self.judge, WALLS) if 'NAV_LOG_DIR' in os.environ else None
        self.odometry = Odometry(robot, self.step_ms)
        self.scanner = WallScan(self.corruption.view_width(self.width), self.height,
                                self.corruption.view_fov(self.width, self.camera.getFov()))   # (narrower in reduced_fov)
        self.map = GridMap()
        self.planner = Planner(self.map)

        self.left = self.right = 0.0            # wheel speeds set last step
        self.state = 'settle'                   # what the robot is doing (shown in the camera window)
        self.turned = 0.0                       # how far we turned on the spot so far (look around / search)
        self.last_heading = 0.0
        self.path = None                        # list of (x, y) points to drive along
        self.goal = None                        # what the path leads to: 'frontier', 'ball' or 'ball, no path yet'
        self.tight = False                      # True while the path needs the tight wall margin (drive slowly)
        self.next_plan = 0.0                    # time of the next replan
        self.done_frontiers = set()             # frontier goals already reached (never chosen again)
        self.ball_streak = 0                    # pictures in a row with the ball in the same direction
        self.ball_direction = None              # direction (map frame) of the ball in the last picture
        self.ball_xy = None                     # where the ball is believed to be (map frame)
        self.blocked_since = None               # time a wall started blocking the way ahead
        self.wall_ahead = math.inf              # distance to the wall straight ahead (camera), for the logger
        self.backup_until = 0.0

    # ---------- one step ----------
    def step(self):
        """One control step. Returns False when the run is over."""
        if self.robot.step(self.step_ms) == -1:
            return False
        now = self.robot.getTime()
        self.odometry.update()
        pose = self.odometry.pose()
        x, y, heading = pose
        self.turned += abs(wrap(heading - self.last_heading))
        self.last_heading = heading

        # see: walls -> scan -> map; ball
        clean_picture = np.frombuffer(self.camera.getImage(), np.uint8).reshape(self.height, self.width, 4)[:, :, :3].copy()
        picture = self.corruption.apply(clean_picture)          # what the robot gets to see
        walls = self.wall_mask(picture)
        angle, dist, hit = self.scanner.scan(walls)
        self.map.add_scan(pose, angle, dist, hit)
        self.map.clear_under_robot(x, y)
        ball = self.confirmed(find_ball(picture, self.scanner), heading)
        if ball is not None and not ball['touching']:
            direction = heading + ball['bearing']
            self.ball_xy = (x + ball['dist'] * math.cos(direction), y + ball['dist'] * math.sin(direction))

        # decide
        left, right = self.decide(now, pose, ball)
        left, right = self.safety(now, left, right, angle, dist, hit)
        self.set_wheels(left, right)

        if SHOW:
            self.show(picture, walls, ball, pose)
        outcome = self.judge.check()
        if self.logger:
            self.logger.step(self, clean_picture, picture, walls, (angle, dist, hit), ball)
        if outcome:
            return self.finish()
        if self.state == 'at ball':
            return self.finish(note=self.state)
        return True

    # ---------- behaviour ----------
    def decide(self, now, pose, ball):
        if now < SETTLE_S:
            return 0.0, 0.0
        if self.state == 'settle':                     # first: one full turn on the spot to see around
            self.state, self.turned = 'look around', 0.0
        if self.state == 'look around':
            # (also when the ball is already in view: the map needs the walls around the robot first)
            if self.turned < 2 * math.pi:
                return -TURN, TURN
            self.state = 'explore'

        if now < self.backup_until:                   # backing up after being blocked
            return -0.5 * FORWARD, -0.5 * FORWARD
        if self.ball_xy is not None:
            return self.go_to_ball(now, pose, ball)
        return self.explore(now, pose)

    def go_to_ball(self, now, pose, ball):
        x, y, _ = pose
        bx, by = self.ball_xy
        ball_dist = math.hypot(bx - x, by - y)
        if ball_dist < BALL_DONE:
            self.state = 'at ball'
            return 0.0, 0.0

        # close, in view, nothing in between: steer straight at it, slowly
        if ball is not None and ball_dist < BALL_NEAR and self.line_clear(x, y, bx, by):
            self.state, self.next_plan = 'to ball (straight)', 0.0     # (plan again if this stops)
            return self.steer(ball['bearing'], 0.5 * FORWARD)

        # the path to the ball has ended but the ball is not reached: creep to it while it is in view;
        # when it is out of view, turn once on the spot to find it, else forget it (it was not there)
        if self.state == 'search ball':
            if ball is not None:
                self.turned = 0.0                       # the search turn counts from when it was last seen
                return self.steer(ball['bearing'], 0.3 * FORWARD)
            if self.turned < 2 * math.pi:
                return -TURN, TURN
            print('navigator: ball not found where expected, exploring again')
            self.ball_xy, self.path, self.goal, self.state = None, None, None, 'explore'
            return 0.0, 0.0

        # plan a path to it (again every REPLAN_S); no known way there yet -> keep exploring meanwhile
        if self.goal not in ('ball', 'ball, no path yet') or now >= self.next_plan:
            self.path = self.plan(lambda: self.planner.to_point(x, y, bx, by, reach=0.15))
            self.goal = 'ball' if self.path is not None else 'ball, no path yet'
            self.next_plan = now + REPLAN_S
        if self.goal == 'ball, no path yet':
            return self.explore(now, pose, plan_frontier_when_due=False)
        self.state = 'to ball (path)'
        wheels = self.follow(pose)
        if wheels is not None:
            return wheels
        self.state, self.turned = 'search ball', 0.0  # end of the path reached
        return 0.0, 0.0

    def explore(self, now, pose, plan_frontier_when_due=True):
        """Drive to the nearest frontier. plan_frontier_when_due=False: only plan when there is no path
        (used by go_to_ball, which then decides itself when to plan again)."""
        x, y, _ = pose
        due = plan_frontier_when_due and (self.goal != 'frontier' or now >= self.next_plan)
        if self.path is None or due:
            self.path = self.plan(lambda: self.planner.to_frontier(x, y, skip=self.done_frontiers))
            if plan_frontier_when_due:
                self.goal, self.next_plan = 'frontier', now + REPLAN_S
            if self.path is not None:
                self.state = 'explore'
        if self.path is not None:
            wheels = self.follow(pose)
            if wheels is not None:
                return wheels
            self.done_frontiers |= self.nearby_squares(*self.path[-1])   # reached: never choose it again
            self.path = None
            return 0.0, 0.0

        # no frontier left: turn once on the spot, then weaken the walls (a wrong wall may close a passage)
        # and explore again. The robot never gives up; the run ends at the time limit.
        if self.state != 'no frontier':
            self.state, self.turned = 'no frontier', 0.0
        if self.turned < 2 * math.pi:
            return -TURN, TURN
        print('navigator: nothing left to explore, weakening the walls on the map')
        self.map.weaken_walls()
        self.done_frontiers.clear()
        self.state = 'explore'
        return 0.0, 0.0

    def plan(self, make_path):
        """Plan with the normal wall margin; if there is no way, try the tight margin (narrow gaps),
        and then drive slowly (self.tight)."""
        self.planner.update()
        path = make_path()
        self.tight = False
        if path is None:
            self.planner.update(TIGHT_CLEARANCE)
            path = make_path()
            self.tight = path is not None
        return path

    def confirmed(self, ball, heading):
        """The ball sighting if it is the BALL_CONFIRM-th picture in a row showing it in (nearly) the same
        direction, else None. One-off red specks in a bad picture are not trusted this way."""
        if ball is None:
            self.ball_streak, self.ball_direction = 0, None
            return None
        direction = heading + ball['bearing']
        same = self.ball_direction is not None and abs(wrap(direction - self.ball_direction)) < 0.15
        self.ball_streak = self.ball_streak + 1 if same else 1
        self.ball_direction = direction
        return ball if self.ball_streak >= BALL_CONFIRM else None

    # ---------- driving helpers ----------
    def follow(self, pose):
        """Wheel speeds to follow self.path. None when there is no path or its end is reached."""
        x, y, heading = pose
        if self.path is None or math.dist(self.path[-1], (x, y)) < 0.06:
            return None
        # aim at the first path point at least LOOKAHEAD ahead of the closest one
        nearest = min(range(len(self.path)), key=lambda i: math.dist(self.path[i], (x, y)))
        target = self.path[-1]
        for p in self.path[nearest:]:
            if math.dist(p, (x, y)) >= LOOKAHEAD:
                target = p
                break
        error = wrap(math.atan2(target[1] - y, target[0] - x) - heading)
        if self.tight:                                # squeezing through a narrow gap: slowly
            return self.steer(error, 0.5 * FORWARD)
        straight = abs(error) < 0.1 and math.dist(target, (x, y)) >= LOOKAHEAD
        return self.steer(error, FAST if straight else FORWARD)

    def steer(self, error, speed):
        """Turn on the spot if the direction is far off, else drive forward and steer gently."""
        if abs(error) > 0.5:
            return (-TURN, TURN) if error > 0 else (TURN, -TURN)
        turn = max(-1.0, min(1.0, 3.0 * error))       # rad/s difference, + = turn left
        if speed > FORWARD:
            turn = max(-0.3, min(0.3, turn))          # fast: only gentle steering (big differences make it wobble)
        return speed - turn, speed + turn

    def safety(self, now, left, right, angle, dist, hit):
        """Never drive forward into a wall the camera sees right in front of the robot.
        Blocked for too long: back up a little and plan again."""
        ahead = dist * np.cos(angle)
        side = dist * np.sin(angle)
        in_front = hit & (np.abs(side) < 0.045)        # beams that land in the robot's own lane
        wall_ahead = self.wall_ahead = ahead[in_front].min() if in_front.any() else math.inf
        if left > 0 and right > 0 and wall_ahead < STOP_AHEAD:
            if self.blocked_since is None:
                self.blocked_since = now
            if now - self.blocked_since > BLOCKED_S:
                self.backup_until = now + BACKUP_S
                self.blocked_since, self.next_plan = None, 0.0     # back up, then plan again
            # turn on the spot towards the side we were steering to (left if straight)
            return (-TURN, TURN) if right >= left else (TURN, -TURN)
        if not (left > 0 and right > 0):
            self.blocked_since = None
        return left, right

    def set_wheels(self, left, right):
        """change the wheel speeds gradually (at most MAX_CHANGE per step)"""
        self.left += max(-MAX_CHANGE, min(MAX_CHANGE, left - self.left))
        self.right += max(-MAX_CHANGE, min(MAX_CHANGE, right - self.right))
        self.left = max(-MAX_SPEED, min(MAX_SPEED, self.left))
        self.right = max(-MAX_SPEED, min(MAX_SPEED, self.right))
        self.left_motor.setVelocity(self.left)
        self.right_motor.setVelocity(self.right)

    def line_clear(self, x, y, bx, by):
        self.planner.update()
        return self.planner.line_clear(x, y, bx, by)

    def nearby_squares(self, x, y, radius=2):
        r, c = self.planner.square(x, y)
        return {(r + dr, c + dc) for dr in range(-radius, radius + 1) for dc in range(-radius, radius + 1)}

    # ---------- end and display ----------
    def finish(self, note=''):
        self.left_motor.setVelocity(0.0)
        self.right_motor.setVelocity(0.0)
        self.judge.finish(note=note)
        if self.logger:
            self.logger.close()
        return False

    def show(self, picture, walls, ball, pose):
        view = picture.copy()
        view[walls] = (0.5 * view[walls] + 0.5 * np.array([0, 0, 255])).astype(np.uint8)   # walls tinted red
        if ball is not None:
            bx, by, bw, bh = ball['box']
            cv2.rectangle(view, (bx, by), (bx + bw, by + bh), (0, 255, 255), 2)
        cv2.putText(view, self.state, (5, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.imshow('camera (walls tinted red)', view)
        cv2.imshow('map', self.map.picture(pose, self.path, self.ball_xy))
        cv2.waitKey(1)


def drive(robot, basic_step, every_step=None):
    """Run the navigator until the run is over (success, collision, timeout, or it stops by itself).
    every_step: optional function called after every step (e.g. the sensor logger)."""
    navigator = Navigator(robot, basic_step)
    while navigator.step():
        if every_step:
            every_step()
    if BATCH:
        robot.simulationQuit(0)
    return navigator
