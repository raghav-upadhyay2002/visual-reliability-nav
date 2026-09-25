"""Turns wall detection results into wheel velocities."""

from config import (
    WHEEL_SPEED, WALL_FOLLOW_CURVE_FACTOR, BACKUP_FRAMES, BACKUP_COOLDOWN_FRAMES,
    BACKUP_SPEED_FRACTION, TURN_IN_PLACE_FRACTION, TARGET_TURN_HOLD_FRAMES,
)

TURN_SPEED = WHEEL_SPEED * TURN_IN_PLACE_FRACTION
_TURN_LEFT = (-TURN_SPEED, TURN_SPEED)    # in place, about the robot's centre
_TURN_RIGHT = (TURN_SPEED, -TURN_SPEED)
_BACK_UP = (-WHEEL_SPEED * BACKUP_SPEED_FRACTION, -WHEEL_SPEED * BACKUP_SPEED_FRACTION)


def new_nav_state():
    return {'backup_left': 0, 'cooldown': 0, 'turn': None, 'target_turn': None, 'target_turn_hold': 0}


def decide_velocities(wall_status, wall_status_right, target_visible=False, target_direction=None, state=None):
    """Right-hand wall-following, with the target steered toward whenever it is
    visible and the way ahead is clear. Turns are in place. When boxed in (wall
    ahead, left and right) it backs up briefly, then turns.

    `state` (from new_nav_state()) carries the back-up timer between steps; pass
    None for a stateless, label-only decision."""
    if state is not None:
        if state['cooldown'] > 0:
            state['cooldown'] -= 1
        if state['backup_left'] > 0:
            state['backup_left'] -= 1
            return _BACK_UP

    wall_left = wall_status['wall_left']
    wall_right = wall_status_right['wall_right']

    if wall_status['wall_ahead']:
        if wall_right and wall_left and state is not None and state['cooldown'] == 0:
            state['backup_left'] = BACKUP_FRAMES - 1
            state['cooldown'] = BACKUP_COOLDOWN_FRAMES
            state['turn'] = None
            return _BACK_UP
        # Commit to one direction until the wall ahead clears. Re-deciding every
        # frame from the (flickering) right-wall flag made the robot alternate
        # left/right in place and never turn.
        if state is not None and state['turn'] is not None:
            return state['turn']
        turn = _TURN_LEFT if wall_right else _TURN_RIGHT  # right wall -> turn left, else toward the wall to hug
        if state is not None:
            state['turn'] = turn
        return turn
    if state is not None:
        state['turn'] = None

    # Path ahead is clear: go for the target if it is in view, unless that
    # would turn into a wall closing in on that side.
    if target_visible:
        # Keep a target turn for a few frames so it can't flip direction on
        # consecutive frames while the target sits near the edge of the centre band.
        if state is not None and state['target_turn_hold'] > 0 and target_direction in ('left', 'right'):
            state['target_turn_hold'] -= 1
            return state['target_turn']
        if target_direction == 'left' and not wall_left:
            if state is not None:
                state['target_turn'], state['target_turn_hold'] = _TURN_LEFT, TARGET_TURN_HOLD_FRAMES
            return _TURN_LEFT
        if target_direction == 'right' and not wall_right and not wall_status['wall_front_right']:
            if state is not None:
                state['target_turn'], state['target_turn_hold'] = _TURN_RIGHT, TARGET_TURN_HOLD_FRAMES
            return _TURN_RIGHT
        if target_direction == 'center' and not wall_left and not wall_status['wall_front_right']:
            return WHEEL_SPEED, WHEEL_SPEED

    if wall_left:
        return _TURN_RIGHT  # wall closing in from the left

    if wall_status['wall_front_right']:
        return _TURN_LEFT  # wall closing in from the right-front

    if not wall_right:
        return WHEEL_SPEED, WHEEL_SPEED * WALL_FOLLOW_CURVE_FACTOR  # search: curve right

    return WHEEL_SPEED, WHEEL_SPEED  # wall on the right, clear -> hug it straight
