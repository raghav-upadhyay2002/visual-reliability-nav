"""Heading correction from wall directions. The maze walls run in only two
directions, at right angles. If the scan shows a straight wall that looks a few
degrees crooked compared with what the map was built on, the robot's heading
estimate has drifted by that much, so nudge it back.
Assumption (state it in the paper): walls meet at right angles."""
# NOT USED: tested 2026-10-01 -- single-scan camera wall angles are too noisy beyond ~15 cm
# (median 3.7 deg error, 34% of scans > 8 deg off), so the fix added more heading error than it removed.

import math

import numpy as np

QUARTER = math.pi / 2


def fold(a):
    """angle folded to [-45 deg, 45 deg): walls at 0, 90, 180, 270 deg all look the same"""
    return (a + math.pi / 4) % QUARTER - math.pi / 4


def wall_direction(angle, dist, hit, max_range=0.35, min_points=6, max_jump=0.03, max_bend=0.005):
    """Direction of the straight walls in one scan, relative to the robot's forward
    direction (counter-clockwise), folded to [-45, 45) deg. None if no straight wall is seen.
    A 'straight wall' is a run of at least min_points neighbouring beams that hit within
    max_range, with no jump bigger than max_jump between neighbours, lying on a line
    to within max_bend (m, rms)."""
    use = hit & (dist <= max_range)
    fwd = dist * np.cos(angle)
    left = -dist * np.sin(angle)                    # scan angles are + to the right

    runs, run = [], []
    for i in range(len(angle)):
        if use[i] and run and abs(dist[i] - dist[run[-1]]) <= max_jump:
            run.append(i)
        else:
            if len(run) >= min_points:
                runs.append(run)
            run = [i] if use[i] else []
    if len(run) >= min_points:
        runs.append(run)

    total = 0j
    while runs:
        run = runs.pop()
        pts = np.stack([fwd[run], left[run]], axis=1)
        pts = pts - pts.mean(axis=0)
        values, vectors = np.linalg.eigh(pts.T @ pts / len(run))
        if math.sqrt(max(values[0], 0.0)) > max_bend:     # bent (a corner): split where it bends most
            off_line = np.abs(pts @ vectors[:, 0])
            k = int(np.argmax(off_line[1:-1])) + 1
            for part in (run[:k], run[k + 1:]):
                if len(part) >= min_points:
                    runs.append(part)
            continue
        direction = math.atan2(vectors[1, 1], vectors[0, 1])
        total += len(run) * np.exp(4j * direction)       # x4 makes 0/90/180/270 deg agree
    if total == 0:
        return None
    return fold(np.angle(total) / 4)


class HeadingFix:
    def __init__(self, gain=0.1, max_error_deg=8.0, learn_steps=20):
        self.gain = gain                          # share of the error removed per step
        self.max_error = math.radians(max_error_deg)
        self.learn_steps = learn_steps            # measurements used to learn the reference
        self.reference = None
        self._learn = []

    def correction(self, heading, angle, dist, hit):
        """How much to add to the heading this step (rad). 0 when no wall is usable."""
        d = wall_direction(angle, dist, hit)
        if d is None:
            return 0.0
        seen = fold(heading + d)                  # wall direction in the map frame
        if self.reference is None:                # first seconds: learn which way the walls run
            self._learn.append(seen)
            if len(self._learn) >= self.learn_steps:
                self.reference = fold(np.angle(np.sum(np.exp(4j * np.array(self._learn)))) / 4)
            return 0.0
        error = fold(seen - self.reference)
        if abs(error) > self.max_error:           # too different: probably not a real wall line
            return 0.0
        return -self.gain * error
