"""Run judge: decides when a run is over and how it ended. SCORING ONLY.

It uses the simulator's truth (true robot position, true wall boxes, true ball position), which the
robot itself is NOT allowed to use. Nothing here is ever passed to the navigator: the judge only
reads the world, and at the end it stops the run and writes one line of results.

It reuses maze_nav's own code (legacy/config.py, spawn.py, wall_geometry.py, world_meta.py), so the rules are
exactly the same as the earlier maze_nav evaluation. Checked every step, in this order:
    collided   robot centre closer than COLLISION_CLEARANCE_M (4 cm) to a wall surface
    success    robot centre closer than TARGET_RADIUS (10 cm) to where the ball was at the start
    timeout    the time limit (NAV_MAX_TIME, default 240 s of simulated time) is reached

Settings (environment variables):
    NAV_START     where the robot and ball start: canonical (the world's own start), swapped,
                  start1, start2, start3 (fixed starts stored in the world), or a number (random, seeded).
                  (canonical/swapped/startN also turn the robot to face along the way; a number does not)
                  Not set = the positions saved in the world file.
    NAV_MAX_TIME  time limit in simulated seconds (default 240)
    NAV_RESULTS   csv file the result line is added to (default controllers/new_main/runs/results.csv)
"""

import csv
import math
import os
import sys
import time

LEGACY = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'legacy')   # maze_nav's rules, kept in git here
sys.path.insert(1, LEGACY)     # right after new_main's own folder (which stays first)

from config import TARGET_RADIUS, COLLISION_CLEARANCE_M      # noqa: E402  (maze_nav's rules)
from spawn import randomize_spawn                           # noqa: E402
from wall_geometry import collect_wall_boxes, nearest_wall_distance_m   # noqa: E402
from world_meta import read_world_meta                      # noqa: E402

RESULTS = os.environ.get('NAV_RESULTS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'runs', 'results.csv'))


class RunJudge:
    def __init__(self, robot, walls='network'):
        """walls: where the robot's wall picture comes from ('network', or 'true' in a diagnostic run);
        written into the results so diagnostic runs are never mixed up with real ones."""
        self.robot = robot
        self.walls_source = walls
        self.node = robot.getSelf()
        self.world = os.path.splitext(os.path.basename(robot.getWorldPath()))[0]
        self.max_time = float(os.environ.get('NAV_MAX_TIME', '240'))
        meta = read_world_meta(self.node)
        if 'grid_size' not in meta or 'cell_size' not in meta:
            raise RuntimeError('run judge: the robot\'s customData has no grid_size / cell_size, '
                               'so collisions cannot be judged in this world')
        self.grid = (meta['grid_size'], meta['cell_size'])
        self.wall_boxes = collect_wall_boxes(robot)

        # where the run starts
        ball = robot.getFromDef('TARGET_BALL')
        self.start_name = os.environ.get('NAV_START', 'world file')
        if 'NAV_START' in os.environ:
            name = self.start_name.lower()
            known = (name in ('canonical', 'swapped') and 'canon_start' in meta) or name in meta or name.lstrip('-').isdigit()
            if not known:
                print(f'run judge: WARNING, start "{self.start_name}" does not exist in this world, '
                      f'so a random start (seeded with that name) is used')
            placed = randomize_spawn(self.node, ball, seed=self.start_name)
            self.ball_xy = tuple(placed[1])
        else:
            self.ball_xy = tuple(ball.getPosition()[:2])

        self.outcome = None
        self.path_length = 0.0
        self.start_xy = self.last_xy = None
        self.closest_wall = math.inf
        self.ball_dist = self.clearance = None

    def check(self):
        """Call once per step. Returns None while the run goes on, else 'collided' / 'success' / 'timeout'."""
        xy = self.node.getPosition()[:2]
        if self.start_xy is None:
            self.start_xy = xy
        if self.last_xy is not None:
            self.path_length += math.dist(xy, self.last_xy)
        self.last_xy = xy
        self.ball_dist = math.dist(xy, self.ball_xy)
        self.clearance = clearance = nearest_wall_distance_m(xy, self.wall_boxes, *self.grid)
        self.closest_wall = min(self.closest_wall, clearance)
        if clearance < COLLISION_CLEARANCE_M:
            self.outcome = 'collided'
        elif self.ball_dist < TARGET_RADIUS:
            self.outcome = 'success'
        elif self.robot.getTime() >= self.max_time:
            self.outcome = 'timeout'
        return self.outcome

    def finish(self, note=''):
        """Print the result and add it to the results csv. The outcome is 'stopped' if the robot ended the
        run itself (it believed it was at the ball, or gave up) while the judge saw no success."""
        row = dict(world=self.world, start=self.start_name, walls=self.walls_source,
                   corruption=os.environ.get('NAV_CORRUPTION', 'clean'),
                   severity=os.environ.get('NAV_SEVERITY', '1') if os.environ.get('NAV_CORRUPTION', 'clean') != 'clean' else 0,
                   outcome=self.outcome or 'stopped',
                   sim_time_s=round(self.robot.getTime(), 2), path_length_m=round(self.path_length, 3),
                   final_ball_dist_m=round(self.ball_dist, 3) if self.ball_dist is not None else '', closest_wall_m=round(self.closest_wall, 3),
                   start_ball_dist_m=round(math.dist(self.start_xy, self.ball_xy), 3),
                   start_x=round(self.start_xy[0], 4), start_y=round(self.start_xy[1], 4),
                   ball_x=round(self.ball_xy[0], 4), ball_y=round(self.ball_xy[1], 4),
                   final_x=round(self.last_xy[0], 4), final_y=round(self.last_xy[1], 4), note=note,
                   finished_at=time.strftime('%Y-%m-%d %H:%M:%S'))
        print('RUN RESULT:', ', '.join(f'{k}={v}' for k, v in row.items()), flush=True)
        os.makedirs(os.path.dirname(RESULTS), exist_ok=True)
        new_file = not os.path.exists(RESULTS)
        with open(RESULTS, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            if new_file:
                writer.writeheader()
            writer.writerow(row)
