"""Turns wall detection results into wheel velocities."""

from config import (
    WHEEL_SPEED, WALL_FOLLOW_CURVE_FACTOR, BACKUP_FRAMES, BACKUP_COOLDOWN_FRAMES,
    BACKUP_SPEED_FRACTION, TURN_IN_PLACE_FRACTION, TARGET_TURN_HOLD_FRAMES,
    POST_TURN_FRAMES, SEARCH_CURVE_FRAMES, SIDE_QUIET_FRAMES,
    FLIP_WINDOW_FRAMES, FLIP_LIMIT, COMMIT_WALL_FRAMES, ESCAPE_TURN_FRAMES, FRONT_RIGHT_STEER_FRACTION,
)

TURN_SPEED = WHEEL_SPEED * TURN_IN_PLACE_FRACTION
_TURN_LEFT = (-TURN_SPEED, TURN_SPEED)    # in place, about the robot's centre
_TURN_RIGHT = (TURN_SPEED, -TURN_SPEED)
_BACK_UP = (-WHEEL_SPEED * BACKUP_SPEED_FRACTION, -WHEEL_SPEED * BACKUP_SPEED_FRACTION)
_STRAIGHT = (WHEEL_SPEED, WHEEL_SPEED)


def new_nav_state():
    return {
        'frame': 0, 'backup_left': 0, 'cooldown': 0,
        'turn': None,                  # committed wall-ahead turn direction
        'post_left': 0,                # frames of extra left turn after the wall ahead clears
        'target_turn': None, 'target_turn_hold': 0,
        'search_frames': 0,            # consecutive frames curving right with no wall on the right
        'since_side_flag': SIDE_QUIET_FRAMES + 1,  # frames since a left / front-right wall flag
        'turn_changes': [],            # frames at which the in-place turn direction changed
        'last_turn_sign': 0,
        'commit_wall_left': 0,         # frames left of wall-following-only mode
        'escape_turn': None, 'escape_left': 0,  # committed long turn once the flip limit trips
    }


def _note_turn(state, turn):
    """Track direction flips of in-place turns; too many in a short window puts the
    robot into wall-following-only mode so it stops dithering."""
    if state is None or turn not in (_TURN_LEFT, _TURN_RIGHT):
        return turn
    sign = 1 if turn == _TURN_LEFT else -1
    if state['last_turn_sign'] and sign != state['last_turn_sign']:
        state['turn_changes'].append(state['frame'])
        state['turn_changes'] = [f for f in state['turn_changes'] if state['frame'] - f <= FLIP_WINDOW_FRAMES]
        if len(state['turn_changes']) > FLIP_LIMIT:
            state['commit_wall_left'] = COMMIT_WALL_FRAMES
            state['escape_turn'] = turn
            state['escape_left'] = ESCAPE_TURN_FRAMES
            state['turn_changes'] = []
    state['last_turn_sign'] = sign
    return turn


def decide_velocities(wall_status, wall_status_right, target_visible=False, target_direction=None, state=None):
    """Right-hand wall-following, with the target steered toward when it is visible
    and the way is clear. Turns are in place; a wall ahead is always answered with a
    left turn (so that wall ends up on the robot's right). When boxed in (wall ahead,
    left and right) it backs up briefly first.

    `state` (from new_nav_state()) carries timers between steps; pass None for a
    stateless, label-only decision."""
    wall_left = wall_status['wall_left']
    wall_right = wall_status_right['wall_right']
    front_right = wall_status['wall_front_right']

    if state is not None:
        state['frame'] += 1
        if state['cooldown'] > 0:
            state['cooldown'] -= 1
        if state['commit_wall_left'] > 0:
            state['commit_wall_left'] -= 1
        state['since_side_flag'] = 0 if (wall_left or front_right) else state['since_side_flag'] + 1
        if state['backup_left'] > 0:
            state['backup_left'] -= 1
            return _BACK_UP
        if state['escape_left'] > 0:
            state['escape_left'] -= 1
            return state['escape_turn']

    if wall_status['wall_ahead']:
        if state is not None:
            state['search_frames'] = 0
        if wall_right and wall_left and state is not None and state['cooldown'] == 0:
            state['backup_left'] = BACKUP_FRAMES - 1
            state['cooldown'] = BACKUP_COOLDOWN_FRAMES
            state['turn'] = None
            return _BACK_UP
        # Choose the direction once and commit until the wall ahead clears (re-deciding
        # from flickering flags each frame made the robot alternate in place). Left is
        # the default, so the wall ahead ends up on the right; if the left side is the
        # blocked one (and nothing is on the right), turn right instead, otherwise a
        # left turn swings the left wall into view and triggers a right turn back.
        if state is not None and state['turn'] is not None:
            return _note_turn(state, state['turn'])
        left_blocked = wall_left or wall_status['left_density'] > wall_status['right_density'] + 0.05
        turn = _TURN_RIGHT if left_blocked and not wall_right else _TURN_LEFT
        if state is not None:
            state['turn'] = turn
        return _note_turn(state, turn)

    if state is not None:
        if state['turn'] is not None:
            if state['turn'] == _TURN_LEFT:
                state['post_left'] = POST_TURN_FRAMES  # keep turning until the right wall is back, or ~90 degrees
            state['turn'] = None
        if state['post_left'] > 0:
            if wall_right:
                state['post_left'] = 0
            else:
                state['post_left'] -= 1
                return _note_turn(state, _TURN_LEFT)

    # Path ahead is clear: go for the target if it is in view -- but only when no
    # side wall has been flagged for ~1 s and the robot is not dithering, since a
    # straight line to the target often clips a wall corner.
    steer_to_target = target_visible and (
        state is None or (state['since_side_flag'] > SIDE_QUIET_FRAMES and state['commit_wall_left'] == 0)
    )
    if steer_to_target:
        # Keep a target turn for a few frames so it can't flip direction on
        # consecutive frames while the target sits near the edge of the centre band.
        if state is not None and state['target_turn_hold'] > 0 and target_direction in ('left', 'right'):
            state['target_turn_hold'] -= 1
            return _note_turn(state, state['target_turn'])
        if target_direction == 'left' and not wall_left:
            if state is not None:
                state['target_turn'], state['target_turn_hold'] = _TURN_LEFT, TARGET_TURN_HOLD_FRAMES
            return _note_turn(state, _TURN_LEFT)
        if target_direction == 'right' and not wall_right and not front_right:
            if state is not None:
                state['target_turn'], state['target_turn_hold'] = _TURN_RIGHT, TARGET_TURN_HOLD_FRAMES
            return _note_turn(state, _TURN_RIGHT)
        if target_direction == 'center' and not wall_left and not front_right:
            return _STRAIGHT

    if wall_left:
        return _note_turn(state, _TURN_RIGHT)  # wall closing in from the left

    if front_right:
        # Steer away while still moving: a stub or the edge of a side opening seen on the
        # right must not stop the robot, or it never takes the branch.
        return WHEEL_SPEED * FRONT_RIGHT_STEER_FRACTION, WHEEL_SPEED

    if not wall_right:
        # Search: curve right, but only for a few seconds. After that drive straight
        # until a wall is ahead, then turn left so that wall is on the right.
        if state is not None:
            state['search_frames'] += 1
            if state['search_frames'] > SEARCH_CURVE_FRAMES:
                return _STRAIGHT
        return WHEEL_SPEED, WHEEL_SPEED * WALL_FOLLOW_CURVE_FACTOR

    if state is not None:
        state['search_frames'] = 0
    return _STRAIGHT  # wall on the right, clear -> hug it straight
