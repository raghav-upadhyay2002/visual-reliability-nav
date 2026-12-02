"""Tiny checks of alarms.py on hand-made data. Run:  python eval/predictor_vs_ood/test_alarms.py"""

import numpy as np

import alarms as al

E = al.PICTURE_EVERY_S


def make(scores_per_run, collision_picture):
    """runs of pictures; collision_picture[r] = index of the picture at which run r collides (None = no collision)"""
    run_id, time_s, row, score, tc = [], [], [], [], []
    for r, s in enumerate(scores_per_run):
        for i, v in enumerate(s):
            run_id.append(r); time_s.append(i * E); row.append(i); score.append(v)
            tc.append(collision_picture[r] * E if collision_picture[r] is not None else np.inf)
    return np.array(run_id), np.array(time_s), np.array(row), np.array(score, float), np.array(tc)


H = 2.0
# run 0: 40 quiet pictures, collision at picture 40, the alarm is ON for pictures 34..39 (6 pictures = 3.07 s)
s0 = [0.0] * 34 + [1.0] * 6
# run 1: no collision, alarm ON for 20 pictures (10.2 s): 1 + floor(9.7/2) = 5 warnings, all false
s1 = [0.0] * 10 + [1.0] * 20 + [0.0] * 10
run_id, time_s, row, score, tc = make([s0, s1], [40, None])
filled = al.alarm_state(score, run_id, 0.5)
fa, warnings = al.false_alarm_count(score, run_id, time_s, tc, 0.5, H)
print('false alarms', fa, 'warnings', warnings)
assert warnings == 2 + 5 and fa == 1 + 5, (fa, warnings)   # run 0: warnings at 17.4 s and 19.4 s, the 2nd is within 2 s of the collision
lead = al.leads_before_events(filled, run_id, time_s, np.array([0]), np.array([40 * E]), H)
print('lead', lead)
assert abs(lead[0] - 6 * E) < 1e-9                                       # alarm on since 34*E: window starts at 40*E-2 = 19.5: onset inside -> 40*E - 34*E
# smoothing
sm = al.smooth(np.arange(10.0), np.arange(10))
assert abs(sm[9] - np.mean([6, 7, 8, 9])) < 1e-9 and abs(sm[1] - 0.5) < 1e-9
# a one-picture dip does not end an alarm
f = al.alarm_state(np.array([1, 0, 1, 0, 0, 1.0]), np.zeros(6, int), 0.5)
assert f.tolist() == [True, True, True, False, False, True]
print('all checks passed')
