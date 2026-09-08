"""Turns wall detection results into wheel velocities."""

from config import WHEEL_SPEED, WALL_FOLLOW_CURVE_FACTOR


def decide_velocities(wall_status, wall_status_right, target_visible=False, target_direction=None):
    """Right-hand wall-following: hug a wall on the right, breaking only to
    avoid a wall ahead or closing in from either side. Target-seeking only
    engages when nothing is detected at all, so it can't interrupt wall
    avoidance mid-escape."""
    if wall_status['wall_ahead']:
        if wall_status_right['wall_right']:
            return 0.0, WHEEL_SPEED  # boxed in on both sides -> turn left
        return WHEEL_SPEED, 0.0  # turn right, toward the wall to hug

    if wall_status['wall_left']:
        return WHEEL_SPEED, 0.0  # wall closing in from the left

    if wall_status['wall_front_right']:
        return 0.0, WHEEL_SPEED  # wall closing in from the right-front

    if not wall_status_right['wall_right']:
        if target_visible:
            if target_direction == 'left':
                return 0.0, WHEEL_SPEED
            if target_direction == 'right':
                return WHEEL_SPEED, 0.0
            return WHEEL_SPEED, WHEEL_SPEED
        return WHEEL_SPEED, WHEEL_SPEED * WALL_FOLLOW_CURVE_FACTOR  # search: curve right

    return WHEEL_SPEED, WHEEL_SPEED  # wall on the right, clear -> hug it straight
