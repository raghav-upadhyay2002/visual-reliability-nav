"""Checks of the warning rules, no data or Webots needed.   python eval/predictor/test_alarms.py

1. alarms.py on hand-made data.
2. alarms.py (vectorised) against a slow, obvious picture-by-picture loop on random data.
3. The robot's online alarm (controllers/maze_robot/monitor.py) against the offline definition. The online alarm
   cannot see the next picture, so warnings agree except for rare edge cases.
"""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'controllers', 'maze_robot'))
import alarms as al                          # noqa: E402
import monitor                               # noqa: E402

E = al.PICTURE_EVERY_S
H = 2.0


def check_hand_made():
    # run 0: 34 quiet pictures, alarm ON for pictures 34..39, collision at picture 40
    # run 1: no collision, alarm ON for 20 pictures (10.2 s): 5 warnings, all false
    scores = np.array([0.0] * 34 + [1.0] * 6 + [0.0] * 10 + [1.0] * 20 + [0.0] * 10)
    run_id = np.array([0] * 40 + [1] * 40)
    time_s = np.concatenate([np.arange(40), np.arange(40)]) * E
    t_collision = np.array([40 * E] * 40 + [np.inf] * 40)
    false_alarms, warnings = al.false_alarm_count(scores, run_id, time_s, t_collision, 0.5, H)
    assert (warnings, false_alarms) == (2 + 5, 1 + 5), (warnings, false_alarms)
    filled = al.alarm_state(scores, run_id, 0.5)
    lead = al.leads_before_events(filled, run_id, time_s, np.array([0]), np.array([40 * E]), H)
    assert abs(lead[0] - 6 * E) < 1e-9, lead
    smooth = al.smooth(np.arange(10.0), np.arange(10))
    assert abs(smooth[9] - 7.5) < 1e-9 and abs(smooth[1] - 0.5) < 1e-9
    dips = al.alarm_state(np.array([1, 0, 1, 0, 0, 1.0]), np.zeros(6, int), 0.5)      # a one-picture dip does not end it
    assert dips.tolist() == [True, True, True, False, False, True]
    print('1. hand-made cases: ok')


def slow(scores, time_s, t_collision, threshold, horizon):
    """one run, plain loops: (false alarms, lead before the collision)"""
    on = [x >= threshold for x in scores]
    filled = [on[i] or (0 < i < len(on) - 1 and on[i - 1] and on[i + 1]) for i in range(len(on))]
    false_alarms, lead, i = 0, 0.0, 0
    while i < len(filled):
        if not filled[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(filled) and filled[j + 1]:
            j += 1
        warning = time_s[i]
        while warning <= time_s[j] + 1e-9:
            if not (np.isfinite(t_collision) and 0 < t_collision - warning <= horizon + 1e-9):
                false_alarms += 1
            warning += horizon
        if np.isfinite(t_collision) and not lead:
            if any(t_collision - horizon - 1e-9 <= time_s[k] < t_collision - 1e-9 for k in range(i, j + 1)):
                lead = t_collision - max(time_s[i], t_collision - al.MAX_LEAD_S)
        i = j + 1
    return false_alarms, lead


def check_against_slow():
    rng = np.random.default_rng(0)
    for case in range(500):
        n = int(rng.integers(5, 80))
        scores = rng.random(n)
        time_s = np.arange(n) * E
        t_collision = n * E if case % 2 else np.inf
        threshold, horizon = rng.uniform(0.2, 0.9), int(rng.integers(1, 4))
        run_id = np.zeros(n, int)
        fast_fa, _ = al.false_alarm_count(scores, run_id, time_s, np.full(n, t_collision), threshold, horizon)
        slow_fa, slow_lead = slow(scores, time_s, t_collision, threshold, horizon)
        assert fast_fa == slow_fa, (case, fast_fa, slow_fa)
        if np.isfinite(t_collision):
            filled = al.alarm_state(scores, run_id, threshold)
            lead = al.leads_before_events(filled, run_id, time_s, np.array([0]), np.array([t_collision]), horizon)[0]
            assert abs(lead - slow_lead) < 1e-9, (case, lead, slow_lead)
    print('2. vectorised = slow loop on 500 random runs: ok')


def check_monitor():
    rng = np.random.default_rng(1)
    n_runs, n = 400, 120
    online_total, offline_total = 0, 0
    for _ in range(n_runs):
        score = np.convolve(rng.random(n + 6), np.ones(7) / 7, mode='valid')
        score = (score - score.min()) / (score.max() - score.min())
        threshold = rng.uniform(0.4, 0.8)
        times = E * np.arange(n)
        offline_total += al.false_alarm_count(score, np.zeros(n, int), times, np.full(n, np.inf), threshold, 2)[1]
        alarm = monitor.Alarm(threshold)
        online_total += sum(alarm.update(s, t)[1] for s, t in zip(score, times))
    assert abs(online_total - offline_total) <= 0.05 * offline_total, (online_total, offline_total)
    alarm = monitor.Alarm(0.5)
    warnings = [t for t in np.arange(0, 6, E) if alarm.update(0.9, t)[1]]           # one 6 s alarm: at 0, 2, 4 s
    assert len(warnings) == 3 and warnings[0] == 0, warnings
    alarm = monitor.Alarm(0.5)
    flags = [alarm.update(s, E * i)[0] for i, s in enumerate([0.9, 0.1, 0.9, 0.1, 0.1, 0.9])]
    assert flags == [True, True, True, True, False, True], flags
    print(f'3. monitor online {online_total} vs offline {offline_total} warnings: ok')


if __name__ == '__main__':
    check_hand_made()
    check_against_slow()
    check_monitor()
    print('all checks passed')
