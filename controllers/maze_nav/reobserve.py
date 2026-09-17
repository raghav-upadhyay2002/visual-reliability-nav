"""Persistence-gated stop-and-reobserve safety wrapper.

Trigger: the SAME live density signals already computed every step
(wall_status_right['mean_right'], wall_status['center_density']) staying
above a stricter "still very close" threshold for many consecutive steps,
rather than reacting to a single frame. This is a simple, deployable
version of the fix identified in the early-failure-prediction work (the
frame-by-frame predictor raised far too many false alarms; requiring the
signal to persist is the natural next step) -- it reuses the controller's
own existing signals rather than embedding the trained ML model.

State machine, one call per simulation step:
  NORMAL     -- counts consecutive "risky" steps; once the streak crosses
                REOBSERVE_PERSISTENCE_FRAMES, stop dead (0/0) and switch to
                PAUSING.
  PAUSING    -- wheels held at 0/0 for REOBSERVE_STOP_FRAMES steps while
                averaging the same two signals across the pause. This is
                the actual "reobserve": trusting a multi-frame average
                instead of the single frame that triggered the stop, which
                also lets a one-off noisy frame (e.g. `noise`'s fresh
                per-frame draw) average out rather than cause an
                unnecessary turn.
  CORRECTING -- if the post-pause average is still above threshold, force a
                short turn-away burst (away from whichever side is
                dangerous) instead of trusting the normal controller to
                react in time -- reacting in time is exactly what the
                documented failures (maze3, maze9) fail to do. Otherwise
                resume normal control immediately.
"""

from config import (
    WHEEL_SPEED,
    REOBSERVE_DANGER_THRESHOLD, REOBSERVE_PERSISTENCE_FRAMES,
    REOBSERVE_STOP_FRAMES, REOBSERVE_TURN_FRAMES,
)

NORMAL, PAUSING, CORRECTING = 'normal', 'pausing', 'correcting'


class ReobserveGuard:
    def __init__(self):
        self.state = NORMAL
        self.danger_streak = 0
        self.pause_remaining = 0
        self.turn_remaining = 0
        self.turn_away_from_right = None
        self._pause_mean_right_sum = 0.0
        self._pause_center_density_sum = 0.0
        self._pause_n = 0
        self.trigger_count = 0

    def step(self, mean_right, center_density, normal_left_v, normal_right_v):
        """Returns (left_v, right_v, active) -- active=True whenever this
        guard is overriding the normal navigation decision."""
        risky_now = (mean_right >= REOBSERVE_DANGER_THRESHOLD or
                     center_density >= REOBSERVE_DANGER_THRESHOLD)

        if self.state == NORMAL:
            self.danger_streak = self.danger_streak + 1 if risky_now else 0
            if self.danger_streak < REOBSERVE_PERSISTENCE_FRAMES:
                return normal_left_v, normal_right_v, False
            self.state = PAUSING
            self.pause_remaining = REOBSERVE_STOP_FRAMES
            self._pause_mean_right_sum = 0.0
            self._pause_center_density_sum = 0.0
            self._pause_n = 0
            self.trigger_count += 1
            return 0.0, 0.0, True

        if self.state == PAUSING:
            self._pause_mean_right_sum += mean_right
            self._pause_center_density_sum += center_density
            self._pause_n += 1
            self.pause_remaining -= 1
            if self.pause_remaining > 0:
                return 0.0, 0.0, True
            avg_mean_right = self._pause_mean_right_sum / self._pause_n
            avg_center_density = self._pause_center_density_sum / self._pause_n
            self.danger_streak = 0
            if avg_mean_right < REOBSERVE_DANGER_THRESHOLD and avg_center_density < REOBSERVE_DANGER_THRESHOLD:
                self.state = NORMAL
                return normal_left_v, normal_right_v, False
            self.state = CORRECTING
            self.turn_remaining = REOBSERVE_TURN_FRAMES
            self.turn_away_from_right = avg_mean_right >= avg_center_density
            left_v, right_v = self._turn_velocities()
            return left_v, right_v, True

        # CORRECTING
        self.turn_remaining -= 1
        left_v, right_v = self._turn_velocities()
        if self.turn_remaining <= 0:
            self.state = NORMAL
        return left_v, right_v, True

    def _turn_velocities(self):
        if self.turn_away_from_right:
            return 0.0, WHEEL_SPEED  # danger was on the right -> turn left
        return WHEEL_SPEED, 0.0  # danger was ahead/front -> turn right
