"""Warning monitor (closed-loop pilot). A SEPARATE layer on top of the navigator: the navigator is not changed.

Switched on by the environment variable NAV_MONITOR (off when it is not set; new_main.py then drives as before):
    ours        warning method = picture + robot signals predictor ("close call within 3 s", frozen setup)
    ours_pic    the same, picture only
    ood         OOD-KL (variational information bottleneck network trained on clean pictures)
    random      warnings at random, NAV_MONITOR_RATE = probability of a warning per picture
    slow        no warnings: all wheel speeds are multiplied by NAV_MONITOR_SPEED (the "just drive slower" control)
    oracle      ** DIAGNOSTIC ONLY, not a method: the warning is read from the SIMULATOR'S TRUTH ** (round 7, upper bound of
                what the "stop and look" response can do with perfect warnings; needs NAV_RESPONSE=look). Checked every control
                step: ON while the true centre-to-wall distance is below 8 cm, or while keeping the navigator's current wheel
                commands for 1 s would bring the robot within 6 cm of a true wall. A look starts whenever the warning is ON (not
                only when it switches on), still only while the navigator is driving and not within 3 s of the last look.
    r9          round-9 methods, chosen by NAV_R9_METHOD: ours_sig (picture + signals, re-trained with the label fix), ours_sig_rel (the same
                with the RELATIVE rule: smoothed score minus the median of this run's smoothed scores over the previous 20 s), or a
                simple rule: brightness, blur, wall_share, wall_rise, lr (eval/predictor_vs_ood/round9/r9_features.py, parameters in
                round9/simple_params.json). NAV_R9_LABEL / NAV_R9_RATE pick the threshold in NAV_MONITOR_THRESHOLDS
                (round9/thresholds_closed_loop.json: label -> warnings per driving minute -> fold).
Other settings:
    NAV_MONITOR_SEED   which of the 5 trained models (default 0)
    NAV_MONITOR_RATE   (random) warnings per picture
    NAV_MONITOR_SPEED  (slow) speed factor, 0..1
    NAV_RESPONSE       stop (default, round 5), look (round 6, "stop and look", see LookResponse below) or repeat (round 7/8:
                       the same, but a look starts whenever the warning is ON, not only when it switches on; the 3 s between
                       looks and the speed cap stay)
    NAV_MONITOR_THRESHOLDS     (ours, ood) a thresholds file to use instead of round5/thresholds.json (round 8: ours' threshold
                       chosen for the closed loop)
    NAV_MONITOR_RATE_IDLE      (random) warnings per picture while the navigator is not driving (default: NAV_MONITOR_RATE)
    NAV_MONITOR_DURATIONS  (random with look) lengths in pictures, comma separated, to draw each random warning's length from

What it does (every 8th control step = 0.512 s, as when the predictors were trained):
    the robot's own picture (what the camera gave, after the camera corruption) and its own signals of the last 0.9 s
    (wheel commands, wall straight ahead, wall share of the picture) -> score -> 4-picture moving average
    -> alarm ON while the average is >= the threshold (the 1 false-alarm/min threshold, chosen offline on validation data,
       thresholds.json) -> one warning when the alarm starts and then every 2 s while it stays ON.
    With NAV_RESPONSE=stop a warning makes the robot STOP for 1.0 s (both wheels 0); then the navigator drives again.
The navigator keeps running during the stop (its odometry sees that the robot is standing still); the monitor only replaces
the wheel commands after the navigator has set them. Inputs are only the robot's own picture and log signals, never the
simulator's truth (the one exception is the diagnostic 'oracle' above, which is not a method the robot could use). The models
belong to the fold of the test maze, so they never saw this maze.

Files written next to the run's step log (NAV_LOG_DIR): monitor.csv (one row per picture) and monitor_summary.json.
"""

import json
import math
import os
import random
import sys

import cv2
import numpy as np

from grid_map import WALL as WALL_SCORE      # (read only: counting the wall squares of the navigator's map)
from odometry import WHEEL_RADIUS

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PVO = os.path.join(PROJECT, 'eval', 'predictor_vs_ood')
ROUND5 = os.path.join(PVO, 'round5')
ROUND9 = os.path.join(PVO, 'round9')

PICTURE_EVERY = 8          # control steps between two pictures (0.512 s)
SMOOTH = 4                 # moving average over this many pictures
WARN_EVERY_S = 2.0         # while the alarm is ON: one warning this often
STOP_S = 1.0               # response to a warning: stand still this long
SIGNAL_STEPS, SIGNAL_STRIDE = 8, 2
LOOK_SETTLE_S = 0.3        # "stop and look": stand still this long first,
LOOK_ANGLE = math.radians(40)  # turn this far towards the side the planned path bends to, and back,
LOOK_SPEED = 1.0           # rad/s wheel speed while looking (half the navigator's turning speed)
LOOK_MAX_S = 6.0           # give up a look after this long (the robot cannot turn)
LOOK_PAUSE_S = 3.0         # no new look this long after a look
PATH_AHEAD = 0.20          # m, the path point that far ahead decides the side
CAP = 0.4 * 6.28           # rad/s, fastest wheel while driving forward with a warning on (40% of the motors' limit)
RAMP = 1.5                 # rad/s, largest wheel-speed change per step (as in the navigator: sudden changes rock the camera)
DRIVING = ('explore', 'to ball (path)', 'to ball (straight)')    # a look only starts while the navigator is driving
METHODS = {'ours': ('sig_cc_H3', True), 'ours_pic': ('pic_cc_H3', False), 'ood': ('ood_vib', None)}
RELATIVE_WINDOW_S = 20.0   # round 9 relative rule: median of the smoothed scores over this many previous seconds
RISE_STEPS = 32            # round 9 wall_rise rule: the wall share now minus the share 32 control steps (2.05 s) ago
ORACLE_NEAR = 0.08         # m, DIAGNOSTIC oracle: warning ON while the TRUE centre-to-wall distance is below this,
ORACLE_AHEAD_S = 1.0       #   or while keeping the current wheel commands this long (s)
ORACLE_HIT = 0.06          #   would bring the robot within this distance (m) of a true wall
AXLE = 0.052               # m between the two wheels (E-puck.proto: wheels at y = +-0.026)


def rollout(x, y, heading, left, right, seconds=ORACLE_AHEAD_S, parts=16):
    """The positions over the next `seconds` of a two-wheel robot whose wheel speeds (rad/s) stay as they are
    (a straight line or an arc), at `parts` equally spaced times."""
    speed = WHEEL_RADIUS * (left + right) / 2
    turn = WHEEL_RADIUS * (right - left) / AXLE
    dt = seconds / parts
    points = []
    for _ in range(parts):
        middle = heading + turn * dt / 2
        x, y, heading = x + speed * dt * math.cos(middle), y + speed * dt * math.sin(middle), heading + turn * dt
        points.append((x, y))
    return points


class Alarm:
    """Alarm and warnings from the smoothed score, picture by picture (the online version of alarms.py: a single picture below
    the threshold does not switch the alarm off)."""

    def __init__(self, threshold):
        self.threshold = threshold
        self.on = False
        self.below = 0
        self.next_warning = 0.0

    def update(self, smoothed, now):
        """returns (alarm ON, warning now)"""
        if smoothed >= self.threshold:
            self.below = 0
            if not self.on:
                self.on, self.next_warning = True, now
        elif self.on:
            self.below += 1
            if self.below >= 2:
                self.on = False
        warning = self.on and smoothed >= self.threshold and now >= self.next_warning - 1e-9     # (a warning due in a dip waits for the next ON picture)
        if warning:
            self.next_warning += WARN_EVERY_S
            while self.next_warning <= now + 1e-9:        # (never more than one warning per picture)
                self.next_warning += WARN_EVERY_S
        return self.on, warning


def picture_for_model(picture_bgr):
    """What the robot saw -> 64 x 48 x 3 uint8 exactly as in the training data: half size (INTER_AREA), JPEG quality 90 (as the
    logged pictures), then 64 x 48 (box average; a narrow reduced_fov strip is stretched to the full size, bilinear)."""
    from PIL import Image
    half = cv2.resize(picture_bgr, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    ok, jpg = cv2.imencode('.jpg', half, [cv2.IMWRITE_JPEG_QUALITY, 90])
    rgb = cv2.cvtColor(cv2.imdecode(jpg, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    narrow = rgb.shape[1] != 128
    return np.asarray(Image.fromarray(rgb).resize((64, 48), Image.BILINEAR if narrow else Image.BOX))


class LookResponse:
    """Round 6 response, the same for every warning method:
    when a warning STARTS (alarm goes ON) while the navigator is driving: stop, turn on the spot about 40 degrees towards the
    side the planned path bends to, turn back, and hand the wheels back to the navigator. While the warning stays ON, forward
    driving is capped at 40% of the motors' limit. After a look, no new look for 3 s.
    The navigator keeps running the whole time (it processes the pictures and maps while the robot turns); only the wheel
    commands are replaced. Angles are measured with the robot's own odometry."""

    def __init__(self, nav):
        self.nav = nav
        self.applied = (0.0, 0.0)
        self.phase = None                 # None, 'settle', 'out', 'back'
        self.started = self.ended = -math.inf
        self.side, self.heading0, self.reached = 1, 0.0, 0.0
        self.looks, self.look_time, self.capped_time, self.lost_time = 0, 0.0, 0.0, 0.0
        self.rows = []                    # one row per look (with what the navigator's map gained during it)

    def side_of_path(self):
        """+1 = left, -1 = right: where the path point PATH_AHEAD ahead lies (left if there is no path)"""
        x, y, heading = self.nav.odometry.pose()
        path = self.nav.path
        if not path:
            return 1
        nearest = min(range(len(path)), key=lambda i: math.dist(path[i], (x, y)))
        target = next((p for p in path[nearest:] if math.dist(p, (x, y)) >= PATH_AHEAD), path[-1])
        bearing = math.atan2(target[1] - y, target[0] - x) - heading
        return 1 if math.sin(bearing) >= 0 else -1

    def start(self, now):
        """a warning has started: look now, if the navigator is driving and the last look is long enough ago"""
        if self.phase or self.nav.state not in DRIVING or now - self.ended < LOOK_PAUSE_S:
            return False
        self.phase, self.started, self.side = 'settle', now, self.side_of_path()
        self.heading0, self.reached = self.nav.odometry.pose()[2], 0.0
        self.walls0 = self.nav.map.score > WALL_SCORE
        self.seen0 = self.nav.map.seen.copy()
        self.looks += 1
        return True

    def finish(self, now):
        walls = self.nav.map.score > WALL_SCORE
        self.rows.append(dict(start_s=round(self.started, 3), end_s=round(now, 3), side=self.side,
                              turned_deg=round(math.degrees(self.reached), 1), walls_before=int(self.walls0.sum()),
                              walls_new=int((walls & ~self.walls0).sum()), walls_lost=int((self.walls0 & ~walls).sum()),
                              seen_new=int((self.nav.map.seen & ~self.seen0).sum())))
        self.phase, self.ended = None, now

    def wheels(self, now, warning_on):
        """the wheel speeds for this step, from the navigator's own (nav.left, nav.right)"""
        nav, dt = self.nav, self.nav.step_ms / 1000
        target = (nav.left, nav.right)
        if self.phase:
            d = self.nav.odometry.pose()[2] - self.heading0
            turned = self.side * math.atan2(math.sin(d), math.cos(d))       # + = towards the side of the look
            self.reached = max(self.reached, turned)
            if self.phase == 'settle' and now - self.started >= LOOK_SETTLE_S:
                self.phase = 'out'
            if self.phase == 'out' and turned >= LOOK_ANGLE:
                self.phase = 'back'
            if (self.phase == 'back' and turned <= 0.0) or now - self.started > LOOK_MAX_S:
                self.finish(now)
        if self.phase:
            way = {'settle': 0, 'out': self.side, 'back': -self.side}[self.phase]
            target = (-way * LOOK_SPEED, way * LOOK_SPEED)
            self.look_time += dt
            self.lost_time += dt
        elif warning_on and nav.left + nav.right > 0 and max(nav.left, nav.right) > CAP:
            scale = CAP / max(nav.left, nav.right)
            target = (scale * nav.left, scale * nav.right)
            self.capped_time += dt
            self.lost_time += (1 - scale) * dt
        self.applied = tuple(t if abs(t - a) <= RAMP + 1e-9 else a + math.copysign(RAMP, t - a) for t, a in zip(target, self.applied))
        if self.applied != (nav.left, nav.right):          # (without a warning the navigator's commands stay untouched)
            nav.left_motor.setVelocity(self.applied[0])
            nav.right_motor.setVelocity(self.applied[1])


class Monitor:
    def __init__(self, nav, kind):
        self.nav, self.kind = nav, kind
        self.robot = nav.robot
        world = nav.judge.world
        self.fold = int(world[-2:]) - 1 if world.startswith('test_maze_') else None
        self.seed = int(os.environ.get('NAV_MONITOR_SEED', '0'))
        self.step_count = 0
        self.history = []                                  # per step: left, right, wall ahead (0..1), wall share
        self.share = 0.0
        self.picture = None
        self.scores = []
        self.stop_until = -1.0
        self.stops = 0
        self.stop_time = 0.0
        self.rows = []
        self.model = None
        self.alarm = None
        self.rng = random.Random(f'{world}_{nav.judge.start_name}_{os.environ.get("NAV_CORRUPTION", "clean")}')
        self.rate = float(os.environ.get('NAV_MONITOR_RATE', '0'))
        self.speed = float(os.environ.get('NAV_MONITOR_SPEED', '1'))
        response = os.environ.get('NAV_RESPONSE', 'stop')
        if response not in ('stop', 'look', 'repeat'):
            raise ValueError(f'NAV_RESPONSE={response!r}: use stop, look or repeat')
        self.look = LookResponse(nav) if response in ('look', 'repeat') and kind != 'slow' else None
        self.repeat = response == 'repeat'                  # a look whenever the warning is ON
        self.rate_idle = float(os.environ.get('NAV_MONITOR_RATE_IDLE', self.rate))
        self.warning_on = False
        self.durations = [int(d) for d in os.environ.get('NAV_MONITOR_DURATIONS', '').split(',') if d]
        self.random_left = 0                                # (random with look) pictures the current random warning still lasts
        if self.look and kind == 'random' and not self.durations:
            raise ValueError('NAV_MONITOR=random with NAV_RESPONSE=look needs NAV_MONITOR_DURATIONS')
        self.r9 = os.environ.get('NAV_R9_METHOD') if kind == 'r9' else None
        self.relative = self.r9 == 'ours_sig_rel'
        self.smoothed_history = []                          # (time, smoothed score) of this run, for the relative rule
        if kind == 'r9':
            self.load9()
        elif kind in METHODS:
            self.load(METHODS[kind])
        elif kind == 'oracle':
            if not self.look:
                raise ValueError('NAV_MONITOR=oracle (diagnostic) needs NAV_RESPONSE=look')
            from wall_geometry import nearest_wall_distance_m      # (maze_nav's, put on the path by run_judge)
            self.true_distance = nearest_wall_distance_m
            print('monitor: DIAGNOSTIC RUN, ORACLE warnings from the simulator\'s truth (NAV_MONITOR=oracle)', flush=True)
        elif kind not in ('random', 'slow'):
            raise ValueError(f'NAV_MONITOR={kind!r}: use ours, ours_pic, ood, r9, random, slow or oracle (diagnostic)')
        # the monitor reads the picture and the wall mask the navigator itself uses (it does not run the network a second time)
        original = nav.wall_mask

        def wall_mask(picture):
            walls = original(picture)
            self.picture, self.share = picture, float(walls.mean())
            return walls
        nav.wall_mask = wall_mask

    def load(self, spec):
        import torch
        torch.set_num_threads(1)
        sys.path.insert(0, PVO)
        import models as nets
        self.torch, self.nets = torch, nets
        name, use_signals = spec
        if self.fold is None:
            raise RuntimeError('the monitor models exist for the 5 test mazes only (test_maze_01 .. 05)')
        thresholds = json.load(open(os.environ.get('NAV_MONITOR_THRESHOLDS') or os.path.join(ROUND5, 'thresholds.json')))
        self.alarm = Alarm(thresholds[name][str(self.seed)][str(self.fold)])
        self.use_signals = use_signals
        path = os.path.join(ROUND5, 'models', f'main__{name}_s{self.seed}__fold{self.fold}.pt')
        self.model = nets.VIB() if use_signals is None else nets.PictureNet(use_signals)
        self.model.load_state_dict(torch.load(path, map_location='cpu'))
        self.model.eval()

    def load9(self):
        """round-9 methods: the threshold of this fold, the re-trained model (ours) or the parameters of the simple rule"""
        if self.fold is None:
            raise RuntimeError('the round-9 methods exist for the 5 test mazes only (test_maze_01 .. 05)')
        thresholds = json.load(open(os.environ['NAV_MONITOR_THRESHOLDS']))
        self.alarm = Alarm(thresholds[os.environ['NAV_R9_LABEL']][os.environ['NAV_R9_RATE']][str(self.fold)])
        if self.r9 in ('ours_sig', 'ours_sig_rel'):
            import torch
            torch.set_num_threads(1)
            sys.path.insert(0, PVO)
            import models as nets
            self.torch, self.nets, self.use_signals = torch, nets, True
            self.model = nets.PictureNet(True)
            self.model.load_state_dict(torch.load(os.path.join(ROUND9, 'models', f'fixed__sig_cc_H3_s{self.seed}__fold{self.fold}.pt'), map_location='cpu'))
            self.model.eval()
        else:
            self.rule = json.load(open(os.path.join(ROUND9, 'simple_params.json')))[str(self.fold)]

    # ---------- every step ----------
    def after_step(self):
        """Call after navigator.step() (the navigator has set the wheels): record, maybe warn, override the wheels."""
        nav = self.nav
        step, self.step_count = self.step_count, self.step_count + 1
        ahead = nav.wall_ahead if math.isfinite(nav.wall_ahead) else 1.0
        self.history.append((nav.left, nav.right, min(max(ahead, 0.0), 1.0), self.share))
        now = self.robot.getTime()
        if self.kind == 'slow':
            nav.left_motor.setVelocity(self.speed * nav.left)
            nav.right_motor.setVelocity(self.speed * nav.right)
            return
        if self.kind == 'oracle':
            self.on_oracle(step, now)
        elif step % PICTURE_EVERY == 0:
            self.on_picture(step, now)
        if self.repeat and self.warning_on:                 # (LookResponse keeps the 3 s between looks)
            self.look.start(now)
        if self.look:
            self.look.wheels(now, self.warning_on)
            return
        if now < self.stop_until:
            self.stop_time += nav.step_ms / 1000
            nav.left_motor.setVelocity(0.0)
            nav.right_motor.setVelocity(0.0)

    def on_oracle(self, step, now):
        """DIAGNOSTIC ONLY, SIMULATOR TRUTH. Every control step: is the robot close to a wall, or about to be if the wheels
        kept the navigator's current commands? A look starts whenever that is so (LookResponse keeps the 3 s between looks)."""
        judge = self.nav.judge                                   # (it has just read the true position for this step)
        o = judge.node.getOrientation()
        ahead = min(self.true_distance(p, judge.wall_boxes, *judge.grid)
                    for p in rollout(*judge.last_xy, math.atan2(o[3], o[0]), self.nav.left, self.nav.right))
        on = judge.clearance < ORACLE_NEAR or ahead < ORACLE_HIT
        onset = on and not self.warning_on
        self.warning_on = on
        stopped = on and self.look.start(now)
        self.rows.append((step, round(now, 3), round(judge.clearance, 4), round(ahead, 4), int(on), int(onset), int(stopped), self.nav.state))

    def on_picture(self, step, now):
        score = smoothed = float('nan')
        alarm_on = warning = False
        if self.kind == 'random' and self.look:                  # random warnings that last as long as ours do
            if self.random_left > 0:
                alarm_on, self.random_left = True, self.random_left - 1
            elif not self.warning_on and self.rng.random() < (self.rate if self.nav.state in DRIVING else self.rate_idle):
                alarm_on, self.random_left = True, self.rng.choice(self.durations) - 1
        elif self.kind == 'random':
            warning = now >= self.stop_until and self.rng.random() < self.rate
        else:
            score = self.score(step)
            self.scores.append(score)
            smoothed = float(np.mean(self.scores[-SMOOTH:]))
            if self.relative:
                smoothed = self.relative_of(smoothed, now)
            alarm_on, warning = self.alarm.update(smoothed, now)
        stopped = False
        if self.look:                                      # round 6: a warning STARTS when the alarm goes ON
            warning = alarm_on and not self.warning_on
            self.warning_on = alarm_on
            stopped = warning and self.look.start(now)
        elif warning and now >= self.stop_until:           # (a warning during a stop is ignored)
            self.stop_until = now + STOP_S
            self.stops += 1
            stopped = True
        self.rows.append((step, round(now, 3), score, smoothed, int(alarm_on), int(warning), int(stopped), self.nav.state))

    def rule_score(self, step):
        """round-9 simple rules (r9_features.py): higher = more danger"""
        name, p = self.r9, self.rule
        if name == 'wall_share':
            return p[name] * self.history[step][3]
        if name == 'wall_rise':
            return p[name] * (self.history[step][3] - self.history[step - RISE_STEPS][3] if step >= RISE_STEPS else 0.0)
        if name == 'lr':
            idx = np.maximum(step - SIGNAL_STRIDE * np.arange(SIGNAL_STEPS), 0)
            x = np.array([self.history[i] for i in idx], dtype=np.float64).reshape(-1)
            q = p['lr']
            return float(((x - np.array(q['mean'])) / np.array(q['std'])) @ np.array(q['coef']) + q['intercept'])
        pic = picture_for_model(self.picture)
        if name == 'brightness':
            return p[name] * float(pic.mean())
        return p[name] * float(cv2.Laplacian(cv2.cvtColor(pic, cv2.COLOR_RGB2GRAY), cv2.CV_64F).var())

    def relative_of(self, smoothed, now):
        """smoothed score minus the median of this run's smoothed scores over the previous 20 s (0 for the first picture)"""
        before = [v for t, v in self.smoothed_history if now - RELATIVE_WINDOW_S - 1e-9 <= t < now - 1e-9]
        self.smoothed_history.append((now, smoothed))
        return smoothed - float(np.median(before)) if before else 0.0

    def score(self, step):
        if self.r9 and self.model is None:
            return self.rule_score(step)
        torch, nets = self.torch, self.nets
        pic = torch.from_numpy(picture_for_model(self.picture)[None])
        x = nets.to_float(pic)
        with torch.no_grad():
            if self.use_signals is None:
                return float(self.model.score(x)[0])
            signals = None
            if self.use_signals:
                idx = np.maximum(step - SIGNAL_STRIDE * np.arange(SIGNAL_STEPS), 0)
                signals = nets.prepare_signals(torch.tensor(np.array([self.history[i] for i in idx], dtype=np.float32)[None]))
            return float(torch.sigmoid(self.model(x, signals))[0])

    def close(self):
        folder = os.environ.get('NAV_LOG_DIR')
        if not folder:
            return
        with open(os.path.join(folder, 'monitor.csv'), 'w') as f:
            columns = 'true_distance_m,rollout_distance_m' if self.kind == 'oracle' else 'score,smoothed'
            f.write(f'step,time_s,{columns},alarm,warning,stop,state\n')
            f.writelines(','.join(str(v) for v in row) + '\n' for row in self.rows)
        summary = dict(method=self.kind, r9=self.r9, fold=self.fold, seed=self.seed, pictures=len(self.rows), stops=self.stops,
                       stop_time_s=round(self.stop_time, 3), threshold=self.alarm.threshold if self.alarm else None,
                       rate=self.rate, speed=self.speed)
        if self.kind == 'oracle':                  # (here one row of monitor.csv is one control step, not one picture)
            summary.update(diagnostic='ORACLE: warnings from the simulator truth, not a method', rows_are='control steps')
        if self.look:
            if self.look.phase:                            # (the run ended in the middle of a look)
                self.look.finish(self.robot.getTime())
            summary.update(response='repeat' if self.repeat else 'look', rate_idle=self.rate_idle,
                           stops=self.look.looks, stop_time_s=round(self.look.look_time, 3),
                           capped_time_s=round(self.look.capped_time, 3), lost_time_s=round(self.look.lost_time, 3))
            with open(os.path.join(folder, 'looks.csv'), 'w') as f:
                names = ['start_s', 'end_s', 'side', 'turned_deg', 'walls_before', 'walls_new', 'walls_lost', 'seen_new']
                f.write(','.join(names) + '\n')
                f.writelines(','.join(str(row[n]) for n in names) + '\n' for row in self.look.rows)
        json.dump(summary, open(os.path.join(folder, 'monitor_summary.json'), 'w'))


def drive_with_monitor(robot, basic_step, kind, every_step=None):
    """navigator.drive() with the monitor after every step"""
    from navigator import Navigator, BATCH
    navigator = Navigator(robot, basic_step)
    monitor = Monitor(navigator, kind)
    while navigator.step():
        monitor.after_step()
        if every_step:
            every_step()
    monitor.close()
    if BATCH:
        robot.simulationQuit(0)
    return navigator
