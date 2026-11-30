"""Checks of the monitor's alarm (controllers/new_main/monitor.py) against the offline definition (alarms.py).
  python eval/predictor_vs_ood/round5/test_monitor.py
The online alarm cannot know the next picture, so a one-picture dip keeps the alarm ON but a second low picture switches it off
(offline: the dip is filled only if the next picture is ON again). Warnings should therefore agree except for rare edge cases."""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r5_common as r5                       # noqa: E402

sys.path.insert(0, os.path.join(r5.pv.PROJECT, 'controllers', 'new_main'))
import monitor                               # noqa: E402

sys.path.insert(0, r5.r2.PARENT)
import alarms as al                          # noqa: E402


def main():
    rng = np.random.default_rng(1)
    n_runs, n = 400, 120
    online_total, offline_total, diff_runs = 0, 0, 0
    for _ in range(n_runs):
        score = np.clip(np.convolve(rng.random(n + 6), np.ones(7) / 7, mode='valid'), 0, 1) * 1.0
        score = (score - score.min()) / (score.max() - score.min())
        thr = rng.uniform(0.4, 0.8)
        times = al.PICTURE_EVERY_S * np.arange(n)
        run_id = np.zeros(n, int)
        _, offline = al.false_alarm_count(score, run_id, times, np.full(n, np.inf), thr, 2)
        alarm, online = monitor.Alarm(thr), 0
        for s, t in zip(score, times):
            online += alarm.update(s, t)[1]
        online_total += online
        offline_total += offline
        diff_runs += online != offline
    print(f'warnings: online {online_total}, offline {offline_total}; runs where they differ: {diff_runs} of {n_runs}')
    assert abs(online_total - offline_total) <= 0.05 * offline_total
    # one stretch ON for 5 s: warnings at the start, +2 s, +4 s
    alarm = monitor.Alarm(0.5)
    got = [t for t in np.arange(0, 6, 0.512) if alarm.update(0.9, t)[1]]
    print('warning times of one long alarm:', np.round(got, 2))
    assert len(got) == 3 and got[0] == 0
    # a single dip does not end the alarm, two do
    alarm = monitor.Alarm(0.5)
    flags = [alarm.update(s, 0.512 * i)[0] for i, s in enumerate([0.9, 0.1, 0.9, 0.1, 0.1, 0.9])]
    assert flags == [True, True, True, True, False, True], flags
    print('tests passed')


if __name__ == '__main__':
    main()
