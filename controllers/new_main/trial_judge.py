"""Scores a timed trial EXACTLY like maze_nav does, so new_main and the baselines can be compared.

It reuses maze_nav's own code (controllers/maze_nav: config.py, spawn.py, world_meta.py,
wall_geometry.py), so the two can never drift apart:

  * start: if MAZE_NAV_SPAWN_SEED is set, the robot and ball are placed by maze_nav's randomize_spawn
    with that seed ('canonical', 'swapped', 'start1'..., or a number), like an eval trial
  * every step, in this order (same as maze_nav):
      collided  robot centre closer than COLLISION_CLEARANCE_M (4 cm) to a wall surface
                (worlds without grid metadata: an infrared sensor above COLLISION_THRESHOLD)
      success   robot centre closer than TARGET_RADIUS (10 cm) to the ball's STARTING position
      timeout   sim time reached the limit
This is the simulator's truth. It only decides when a trial is over; it never steers the robot.
"""

import math
import os
import sys

_MAZE_NAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'maze_nav')
if _MAZE_NAV not in sys.path:
    sys.path.append(_MAZE_NAV)          # appended: new_main's own modules keep priority

from config import TARGET_RADIUS, COLLISION_THRESHOLD, COLLISION_CLEARANCE_M   # noqa: E402  (maze_nav's)
from spawn import randomize_spawn                                              # noqa: E402
from wall_geometry import collect_wall_boxes, nearest_wall_distance_m          # noqa: E402
from world_meta import read_world_meta                                         # noqa: E402


class TrialJudge:
    def __init__(self, robot, time_step, sim_timeout_s, spawn_seed=None):
        self.node = robot.getSelf()
        self.target = robot.getFromDef('TARGET_BALL')
        self.timeout = sim_timeout_s or None
        self.problems = []
        self.outcome = self.outcome_time = None
        self.spawned = None
        if self.target is None:
            self.problems.append('no DEF TARGET_BALL in this world: a trial can never be a success')
        if spawn_seed is not None and self.target is not None:
            self.spawned = randomize_spawn(self.node, self.target, seed=spawn_seed)
            if self.spawned is None:
                self.problems.append('MAZE_NAV_SPAWN_SEED ignored: no grid_size/cell_size in customData '
                                     '(maze_nav ignores it too)')
        if self.spawned is not None:
            self.target_xy = tuple(self.spawned[1])
        else:
            self.target_xy = tuple(self.target.getPosition()[:2]) if self.target is not None else None
        meta = read_world_meta(self.node)
        self.grid = (meta['grid_size'], meta['cell_size']) if 'grid_size' in meta and 'cell_size' in meta else None
        self.boxes = collect_wall_boxes(robot)
        self.ps = []
        if self.grid is None:            # maze_nav falls back to the infrared sensors in such worlds
            self.ps = [robot.getDevice(f'ps{i}') for i in range(8)]
            for s in self.ps:
                s.enable(time_step)
            self.problems.append('no grid metadata: collisions judged by the infrared sensors, like maze_nav')
        self.dist = self.clearance = None

    def check(self, sim_time):
        """call once per step; returns 'collided' / 'success' / 'timeout' / None (trial goes on).
        The first outcome is kept in self.outcome / self.outcome_time."""
        xy = self.node.getPosition()[:2]
        self.dist = math.dist(xy, self.target_xy) if self.target_xy is not None else None
        if self.grid is not None:
            self.clearance = nearest_wall_distance_m(xy, self.boxes, *self.grid)
            collided = self.clearance < COLLISION_CLEARANCE_M
        else:
            self.clearance = None
            collided = any(s.getValue() > COLLISION_THRESHOLD for s in self.ps)
        outcome = ('collided' if collided else
                   'success' if self.dist is not None and self.dist < TARGET_RADIUS else
                   'timeout' if self.timeout is not None and sim_time >= self.timeout else None)
        if outcome and self.outcome is None:
            self.outcome, self.outcome_time = outcome, sim_time
        return outcome
