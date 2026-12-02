"""Warnings, false alarms and lead times (plain numpy, vectorised over all pictures).

Definitions (the same for every method):
  * score: the method's score per picture, then a 4-picture moving average (this picture and the 3 before it).
  * alarm ON at a picture: smoothed score >= threshold. A single picture below the threshold between two ON
    pictures does not switch the alarm off ("filled"). An ON stretch is one continuous alarm.
  * warnings: while an alarm stays ON it gives one warning when it starts and then one more every H seconds
    (so an alarm that never goes off still costs false alarms, it cannot cheat).
  * a warning is a FALSE ALARM unless a collision happens within H seconds after it.
    False alarms per minute = false alarms / minutes of pictures (all driving time of the runs looked at).
  * a collision (or close call) is CAUGHT if the alarm is ON at some picture in the H seconds before it.
    Lead time = time from the start of that ON stretch to the event (looking back at most MAX_LEAD_S = 10 s).
    "Warned >= T s early" = caught with lead time >= T. An alarm that has been ON for a long time therefore gets a
    long lead time, but it also pays for it in false alarms (one warning every H seconds).

Input arrays describe pictures sorted by run, then time:
  run_id (int), time_s, row_in_run, score, t_to_collision (inf if the run has no collision)
"""

import numpy as np

PICTURE_EVERY_S = 0.512
SMOOTH_PICTURES = 4
MAX_LEAD_S = 10.0


def smooth(score, row_in_run):
    """Causal moving average of the last 4 pictures of the same run (fewer at the start of a run)."""
    cs = np.concatenate([[0.0], np.cumsum(score)])
    n = np.minimum(row_in_run + 1, SMOOTH_PICTURES)
    i = np.arange(len(score))
    return (cs[i + 1] - cs[i + 1 - n]) / n


def alarm_state(smoothed, run_id, threshold):
    """boolean per picture: alarm ON (single dips filled)."""
    on = smoothed >= threshold
    same_prev = np.concatenate([[False], run_id[1:] == run_id[:-1]])
    same_next = np.concatenate([run_id[1:] == run_id[:-1], [False]])
    prev_on = np.concatenate([[False], on[:-1]]) & same_prev
    next_on = np.concatenate([on[1:], [False]]) & same_next
    return on | (prev_on & next_on)


def stretches(filled, run_id, time_s):
    """ON stretches: arrays run, onset time, end time (time of the last ON picture)."""
    idx = np.where(filled)[0]
    if len(idx) == 0:
        return np.zeros(0, int), np.zeros(0), np.zeros(0)
    new = np.ones(len(idx), bool)
    new[1:] = (idx[1:] != idx[:-1] + 1) | (run_id[idx[1:]] != run_id[idx[:-1]])
    start_pos = np.where(new)[0]
    end_pos = np.concatenate([start_pos[1:] - 1, [len(idx) - 1]])
    return run_id[idx[start_pos]], time_s[idx[start_pos]], time_s[idx[end_pos]]


def false_alarm_count(smoothed, run_id, time_s, t_collision_of_run, threshold, horizon):
    """Number of false alarms and number of warnings. t_collision_of_run: collision time per picture (inf = none)."""
    filled = alarm_state(smoothed, run_id, threshold)
    run, onset, end = stretches(filled, run_id, time_s)
    if len(run) == 0:
        return 0, 0
    warnings = np.floor((end - onset) / horizon + 1e-9).astype(int) + 1
    # collision time of each stretch's run: take it from the first picture of the stretch
    first_idx = np.searchsorted(run_id, run)                       # run_id is sorted
    tc = t_collision_of_run[first_idx]
    justified = np.zeros(len(run), int)
    has_collision = np.isfinite(tc)
    k = np.ceil((tc[has_collision] - onset[has_collision]) / horizon - 1e-9) - 1   # last warning before the collision
    a = onset[has_collision] + k * horizon
    ok = (k >= 0) & (a <= end[has_collision] + 1e-9) & (tc[has_collision] - a <= horizon + 1e-9) & (tc[has_collision] - a > 0)
    justified[has_collision] = ok
    return int((warnings - justified).sum()), int(warnings.sum())


def minutes(n_pictures):
    return n_pictures * PICTURE_EVERY_S / 60.0


def pick_threshold(smoothed, run_id, time_s, t_collision_of_run, target_per_min, horizon):
    """Lowest threshold (most sensitive) whose false alarms per minute on THESE pictures are <= the target."""
    candidates = np.unique(np.quantile(smoothed, 1 - np.geomspace(1e-5, 0.6, 160)))
    mins = minutes(len(smoothed))
    best = candidates[-1] * 1.0000001 + 1e-9                      # nothing alarms
    for thr in candidates:                                        # ascending: first one that is quiet enough
        fa, _ = false_alarm_count(smoothed, run_id, time_s, t_collision_of_run, thr, horizon)
        if fa / mins <= target_per_min:
            best = thr
            break
    return best


def leads_before_events(filled, run_id, time_s, event_run, event_time, horizon):
    """For each event (collision or close call): lead time in seconds (0 = not caught).
    event_run: run id, event_time: time of the event (collision time / close-call start)."""
    leads = np.zeros(len(event_run))
    run_start = np.searchsorted(run_id, event_run, side='left')
    run_end = np.searchsorted(run_id, event_run, side='right')
    for j in range(len(event_run)):
        a, b = run_start[j], run_end[j]
        t = time_s[a:b]
        in_window = np.where((t >= event_time[j] - horizon - 1e-9) & (t < event_time[j] - 1e-9) & filled[a:b])[0]
        if len(in_window) == 0:
            continue
        i = a + in_window[0]
        onset = i
        while onset > a and filled[onset - 1]:
            onset -= 1
        leads[j] = event_time[j] - max(time_s[onset], event_time[j] - MAX_LEAD_S)
    return leads
