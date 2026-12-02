"""Odometry: where the robot thinks it is, from its own internal sensors (no camera, no walls).

    wheel encoders -> how far the robot drove
    gyro           -> how much it turned (wheels slip a little when turning, the gyro does not)

Position and heading are measured from where the robot started:
x = forward at the start, y = to the left, heading counter-clockwise (radians).
It still drifts slowly, but over one maze run the error stays a few centimetres.
"""

import math

WHEEL_RADIUS = 0.02             # m (E-puck.proto)
GYRO_SCALE = 13.315805 / 100000  # rad/s per gyro unit (the gyro's lookupTable in E-puck.proto)


class Odometry:
    def __init__(self, robot, time_step):
        self.left = robot.getDevice('left wheel sensor')
        self.right = robot.getDevice('right wheel sensor')
        self.gyro = robot.getDevice('gyro')
        for sensor in (self.left, self.right, self.gyro):
            sensor.enable(time_step)
        self.dt = time_step / 1000
        self.x = self.y = self.heading = 0.0
        self.last_wheels = None             # wheel angles at the previous update
        self.last_rate = 0.0                # turning speed at the previous update (rad/s)

    def update(self):
        """Call once per step, after robot.step()."""
        wheels = (self.left.getValue(), self.right.getValue())
        rate = self.gyro.getValues()[2] * GYRO_SCALE          # turning speed around the vertical axis
        if math.isnan(wheels[0]) or math.isnan(wheels[1]) or math.isnan(rate):
            return                                            # sensors not read yet (first step)
        if self.last_wheels is None:
            self.last_wheels, self.last_rate = wheels, rate
            return
        left = (wheels[0] - self.last_wheels[0]) * WHEEL_RADIUS   # metres rolled by each wheel since last step
        right = (wheels[1] - self.last_wheels[1]) * WHEEL_RADIUS
        forward = (left + right) / 2
        turn = (rate + self.last_rate) / 2 * self.dt              # radians turned since last step
        self.last_wheels, self.last_rate = wheels, rate
        middle = self.heading + turn / 2                          # average heading during this small move
        self.x += forward * math.cos(middle)
        self.y += forward * math.sin(middle)
        self.heading = wrap(self.heading + turn)

    def pose(self):
        return self.x, self.y, self.heading


def wrap(angle):
    """angle in -pi .. pi"""
    return math.atan2(math.sin(angle), math.cos(angle))
