"""Dead reckoning: where the robot thinks it is, from its own wheel motion only.
Position and heading are measured from where the robot started:
x forward at the start, y to the left, heading counter-clockwise."""

import math

WHEEL_RADIUS = 0.02   # m, from protos/E-puck.proto
WHEEL_BASE = 0.0566   # m, effective wheel spacing, calibrated in 9c-2 (the model's 52 mm overcounts turning by ~9%)


class Odometry:
    def __init__(self, wheel_radius=WHEEL_RADIUS, wheel_base=WHEEL_BASE):
        self.r = wheel_radius
        self.b = wheel_base
        self.x = 0.0
        self.y = 0.0
        self.heading = 0.0
        self.turned = 0.0     # total turning so far, left and right both counted (rad)

    def move(self, left_rotation, right_rotation):
        """left_rotation, right_rotation: how far each wheel turned since the last call (rad)."""
        left = left_rotation * self.r          # distance the left wheel rolled (m)
        right = right_rotation * self.r
        forward = (left + right) / 2
        turn = (right - left) / self.b
        middle_heading = self.heading + turn / 2
        self.x += forward * math.cos(middle_heading)
        self.y += forward * math.sin(middle_heading)
        self.heading += turn
        self.turned += abs(turn)
