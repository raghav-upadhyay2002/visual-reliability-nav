"""Warning monitor (closed-loop pilot). A SEPARATE layer on top of the navigator: the navigator is not changed.

Switched on by the environment variable NAV_MONITOR (off when it is not set; new_main.py then drives as before):
    ours        warning method = picture + robot signals predictor ("close call within 3 s", frozen setup)
    ours_pic    the same, picture only
    ood         OOD-KL (variational information bottleneck network trained on clean pictures)
    random      warnings at random, NAV_MONITOR_RATE = probability of a warning per picture
    slow        no warnings: all wheel speeds are multiplied by NAV_MONITOR_SPEED (the "just drive slower" control)
Other settings:
    NAV_MONITOR_SEED   which of the 5 trained models (default 0)
    NAV_MONITOR_RATE   (random) warnings per picture
    NAV_MONITOR_SPEED  (slow) speed factor, 0..1

What it does (every 8th control step = 0.512 s, as when the predictors were trained):
    the robot's own picture (what the camera gave, after the camera corruption) and its own signals of the last 0.9 s
    (wheel commands, wall straight ahead, wall share of the picture) -> score -> 4-picture moving average
    -> alarm ON while the average is >= the threshold (the 1 false-alarm/min threshold, chosen offline on validation data,
       thresholds.json) -> one warning when the alarm starts and then every 2 s while it stays ON.
    A warning makes the robot STOP for 1.0 s (both wheels 0); then the navigator drives again.
The navigator keeps running during the stop (its odometry sees that the robot is standing still); the monitor only replaces
the wheel commands after the navigator has set them. Inputs are only the robot's own picture and log signals, never the
simulator's truth. The models belong to the fold of the test maze, so they never saw this maze.

Files written next to the run's step log (NAV_LOG_DIR): monitor.csv (one row per picture) and monitor_summary.json.
"""

import json
import math
import os
import random
import sys

import cv2
import numpy as np

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PVO = os.path.join(PROJECT, 'eval', 'predictor_vs_ood')
ROUND5 = os.path.join(PVO, 'round5')

PICTURE_EVERY = 8          # control steps between two pictures (0.512 s)
SMOOTH = 4                 # moving average over this many pictures
WARN_EVERY_S = 2.0         # while the alarm is ON: one warning this often
STOP_S = 1.0               # response to a warning: stand still this long
SIGNAL_STEPS, SIGNAL_STRIDE = 8, 2
METHODS = {'ours': ('sig_cc_H3', True), 'ours_pic': ('pic_cc_H3', False), 'ood': ('ood_vib', None)}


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
        if kind in METHODS:
            self.load(METHODS[kind])
        elif kind not in ('random', 'slow'):
            raise ValueError(f'NAV_MONITOR={kind!r}: use ours, ours_pic, ood, random or slow')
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
        thresholds = json.load(open(os.path.join(ROUND5, 'thresholds.json')))
        self.alarm = Alarm(thresholds[name][str(self.seed)][str(self.fold)])
        self.use_signals = use_signals
        path = os.path.join(ROUND5, 'models', f'main__{name}_s{self.seed}__fold{self.fold}.pt')
        self.model = nets.VIB() if use_signals is None else nets.PictureNet(use_signals)
        self.model.load_state_dict(torch.load(path, map_location='cpu'))
        self.model.eval()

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
        if step % PICTURE_EVERY == 0:
            self.on_picture(step, now)
        if now < self.stop_until:
            self.stop_time += nav.step_ms / 1000
            nav.left_motor.setVelocity(0.0)
            nav.right_motor.setVelocity(0.0)

    def on_picture(self, step, now):
        score = smoothed = float('nan')
        alarm_on = warning = False
        if self.kind == 'random':
            warning = now >= self.stop_until and self.rng.random() < self.rate
        else:
            score = self.score(step)
            self.scores.append(score)
            smoothed = float(np.mean(self.scores[-SMOOTH:]))
            alarm_on, warning = self.alarm.update(smoothed, now)
        stopped = False
        if warning and now >= self.stop_until:             # (a warning during a stop is ignored)
            self.stop_until = now + STOP_S
            self.stops += 1
            stopped = True
        self.rows.append((step, round(now, 3), score, smoothed, int(alarm_on), int(warning), int(stopped)))

    def score(self, step):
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
            f.write('step,time_s,score,smoothed,alarm,warning,stop\n')
            f.writelines(','.join(str(v) for v in row) + '\n' for row in self.rows)
        summary = dict(method=self.kind, fold=self.fold, seed=self.seed, pictures=len(self.rows), stops=self.stops,
                       stop_time_s=round(self.stop_time, 3), threshold=self.alarm.threshold if self.alarm else None,
                       rate=self.rate, speed=self.speed)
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
