"""Round 9 helpers: the relative score and how a rule's warnings are counted (re-uses round 8).

Relative score of a picture = its smoothed score (the monitor's 4-picture average) minus the median of the same run's smoothed
scores over the previous 20 s (the pictures at least 0.512 s before it and at most 20 s before it). At the start of a run the
window is whatever exists; the very first picture has no history, so its relative score is 0.
"""

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'round8'))
import r8_common as r8                                   # noqa: E402
import calib_threshold as ct                             # noqa: E402

WINDOW_S = 20.0
TARGET = 1.5
HORIZON_S = 2.0                # a warning counts for an event in the 2 s before it (round 2 horizon)
MAX_LEAD_S = 10.0
THRESHOLDS = os.path.join(HERE, 'thresholds_relative.json')


def relative(smoothed, time_s):
    out = np.zeros(len(smoothed))
    lo = 0
    for i in range(len(smoothed)):
        while time_s[lo] < time_s[i] - WINDOW_S - 1e-9:
            lo += 1
        if i > lo:
            out[i] = smoothed[i] - np.median(smoothed[lo:i])
    return out


def with_relative(pictures):
    """pictures with the extra column `rel`"""
    return pictures.assign(rel=relative(pictures.smoothed.values, pictures.time_s.values))


def as_score(pictures, rule):
    """pictures whose `smoothed` column holds the score of the rule ('fixed' = the smoothed score, 'relative'), so that
    r8.alarm_of / r8.counts work unchanged"""
    return pictures.assign(smoothed=pictures.rel.values) if rule == 'relative' else pictures


def lead_of(on, time_s, event_time):
    """seconds the alarm had been ON before an event (0 = not caught): the alarm is ON at some picture in the 2 s before the
    event; the lead is counted from the start of that ON stretch, at most 10 s back (as alarms.leads_before_events)"""
    window = np.where((time_s >= event_time - HORIZON_S - 1e-9) & (time_s < event_time - 1e-9) & on)[0]
    if len(window) == 0:
        return 0.0
    i = window[0]
    while i > 0 and on[i - 1]:
        i -= 1
    return event_time - max(time_s[i], event_time - MAX_LEAD_S)


def timing_auc(score, time_s, clearance, event_time, other_events):
    """is the score higher in the 2 s before an event than earlier in the same run (not near another event)? nan if no picture"""
    pos = (time_s >= event_time - HORIZON_S - 1e-9) & (time_s < event_time - 1e-9)
    neg = time_s < event_time - HORIZON_S - 1e-9
    neg &= clearance >= 0.06
    for other in other_events:
        neg &= ~((time_s >= other - HORIZON_S - 1e-9) & (time_s < other + 1e-9))
    if pos.sum() == 0 or neg.sum() == 0:
        return math.nan
    x, y = score[pos], score[neg]
    greater = (x[:, None] > y[None, :]).sum() + 0.5 * (x[:, None] == y[None, :]).sum()
    return greater / (len(x) * len(y))
