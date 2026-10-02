"""Summarise new_main run logs in a few lines of text (for pasting into a chat or a notes file).

Usage (from the project folder):
    python controllers/new_main/analyze_run.py                 # newest log folder
    python controllers/new_main/analyze_run.py 3               # the 3 newest log folders
    python controllers/new_main/analyze_run.py <folder> ...    # specific log folders

Reads steps.csv (and summary.json) in each folder. Only reads; changes nothing."""

import csv
import glob
import json
import math
import os
import sys
from collections import Counter

LOG_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')


def num(row, key):
    v = row.get(key, '')
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def at_time(rows, key, t):
    """last non-empty value of key at or before sim time t"""
    best = None
    for r in rows:
        if num(r, 'sim_time_s') is not None and num(r, 'sim_time_s') > t:
            break
        v = num(r, key)
        if v is not None:
            best = v
    return best


def episodes(flags, times, min_s):
    """(start, end) sim times of stretches where flags is True for at least min_s seconds"""
    out, start = [], None
    for f, t in zip(flags + [False], times + [times[-1] if times else 0]):
        if f and start is None:
            start = t
        elif not f and start is not None:
            if t - start >= min_s:
                out.append((start, t))
            start = None
    return out


def fmt(v, spec='.1f', none='-'):
    return none if v is None else format(v, spec)


def no_progress_stretches(rows, t, radius=0.25, min_s=30.0):
    """(start, end) sim times where the robot stayed inside a circle of `radius` m for at least min_s
    seconds although it was not parked ('at ball', 'explored', 'settle')"""
    xy = [(num(r, 'x'), num(r, 'y')) for r in rows]
    parked = [r.get('nav_state') in ('at ball', 'explored', 'settle') for r in rows]
    out, i, n = [], 0, len(rows)
    while i < n:
        j = i
        while j + 1 < n and math.dist(xy[i], xy[j + 1]) <= radius:
            j += 1
        if t[j] - t[i] >= min_s and not all(parked[i:j + 1]):
            if out and t[i] <= out[-1][1]:
                out[-1] = (out[-1][0], t[j])
            else:
                out.append((t[i], t[j]))
            i = j + 1
        else:
            i += max(1, (j - i) // 4)
    return out


def analyse(folder):
    rows = list(csv.DictReader(open(os.path.join(folder, 'steps.csv'))))
    if not rows:
        return f'{os.path.basename(folder)}: empty log\n'
    info = {}
    if os.path.exists(os.path.join(folder, 'run_info.json')):
        info = json.load(open(os.path.join(folder, 'run_info.json')))
    t = [num(r, 'sim_time_s') or 0.0 for r in rows]
    end = t[-1]
    out = [f"== {os.path.basename(folder)}   sim time {end:.0f} s, {len(rows)} steps   "
           f"steering {info.get('steering', '?')}, depth sensor {info.get('has_depth', '?')}"]

    # driving
    path = num(rows[-1], 'path_length_m') or 0.0
    states = Counter(r.get('nav_state') or '(none)' for r in rows)
    out.append(f"driving : {path:.2f} m in total, mean {100 * path / max(end, 1e-9):.1f} cm/s;   time per state: " +
               ', '.join(f"{k} {100 * v / len(rows):.0f}%" for k, v in states.most_common()))

    # exploration
    marks = [m for m in (30, 60, 120, 180, 300, 600) if m <= end]
    known = ', '.join(f"{m} s: {fmt(at_time(rows, 'map_known_m2', m), '.2f')}" for m in marks)
    explored = next((num(r, 'sim_time_s') for r in rows if r.get('nav_state') == 'explored'), None)
    out.append(f"map     : known area (m2) at {known}, end: {fmt(num(rows[-1], 'map_known_m2'), '.2f')};   "
               f"'explored' reached at {fmt(explored, '.0f', 'never')} s")
    ok = [num(r, 'map_wall_ok_pct') for r in rows if num(r, 'map_wall_ok_pct') is not None]
    if ok:
        out.append(f"          map walls within 3 cm of a real wall: first {ok[0]:.0f}%, last {ok[-1]:.0f}%, lowest {min(ok):.0f}%")

    # odometry
    e_cm = [num(r, 'odo_err_cm') for r in rows if num(r, 'odo_err_cm') is not None]
    e_deg = [abs(num(r, 'odo_err_deg')) for r in rows if num(r, 'odo_err_deg') is not None]
    if e_cm:
        out.append(f"odometry: error at the end {e_cm[-1]:.1f} cm / {num(rows[-1], 'odo_err_deg'):+.1f} deg;  "
                   f"worst {max(e_cm):.1f} cm / {max(e_deg):.1f} deg;  "
                   f"heading error at 10 s {fmt(at_time(rows, 'odo_err_deg', 10), '+.1f')} deg")

    # safety
    touch = episodes([r.get('collided') == '1' for r in rows], t, 0.0)
    min_wall = min((num(r, 'true_wall_m') for r in rows if num(r, 'true_wall_m') is not None), default=None)
    close = [r.get('too_close') == '1' for r in rows]
    false_close = [c and (num(r, 'true_wall_m') or 0) > 0.12 for c, r in zip(close, rows)]
    out.append(f"safety  : wall contacts (<4 cm) {len(touch)}" +
               (f" at {', '.join(f'{a:.0f} s' for a, _ in touch[:6])}" if touch else '') +
               f";  closest {fmt(None if min_wall is None else 100 * min_wall)} cm;  'too close' on {100 * sum(close) / len(rows):.1f}% "
               f"of steps, of which false (true wall > 12 cm) {100 * sum(false_close) / max(sum(close), 1):.0f}%")

    # stuck: commanded to move but the body barely moves or turns, for 3 s or more
    moving_cmd = [abs(num(r, 'left_cmd') or 0) + abs(num(r, 'right_cmd') or 0) > 0.5 for r in rows]
    still = [(num(r, 'lin_speed_mps') or 0) < 0.005 and abs(num(r, 'ang_speed_radps') or 0) < 0.1 for r in rows]
    stuck = episodes([m and s for m, s in zip(moving_cmd, still)], t, 3.0)
    long_wall = episodes([r.get('nav_state') in ('wall', 'back up') for r in rows], t, 3.0)
    no_progress = no_progress_stretches(rows, t)
    out.append(f"stuck   : wheels on but robot not moving for 3+ s: {len(stuck)}" +
               (f" ({', '.join(f'{a:.0f}-{b:.0f} s' for a, b in stuck[:5])})" if stuck else '') +
               f";  'wall'/'back up' stretches of 3+ s: {len(long_wall)}" +
               (f" ({', '.join(f'{a:.0f}-{b:.0f} s' for a, b in long_wall[:5])})" if long_wall else ''))
    out.append(f"          NO PROGRESS (moving but staying inside a 25 cm circle for 30+ s): {len(no_progress)}" +
               (f" ({', '.join(f'{a:.0f}-{b:.0f} s' for a, b in no_progress[:5])})" if no_progress else ''))

    # the target ball
    seen = next((num(r, 'sim_time_s') for r in rows if r.get('ball_seen') == '1'), None)
    summary = {}
    if os.path.exists(os.path.join(folder, 'summary.json')):
        summary = json.load(open(os.path.join(folder, 'summary.json')))
    scored = any(num(r, 'trial_dist_m') is not None for r in rows)
    key = 'trial_dist_m' if scored else 'ball_true_m'     # maze_nav rule: distance to the ball's START position
    reached = next((num(r, 'sim_time_s') for r in rows if (num(r, key) or 9) < 0.10), None)
    if reached is None and summary.get('outcome') == 'success':     # ended on the success step itself
        reached = summary.get('outcome_time_s') or end
    closest = min((num(r, 'ball_true_m') for r in rows if num(r, 'ball_true_m') is not None), default=None)
    at_ball = next((num(r, 'sim_time_s') for r in rows if r.get('nav_state') == 'at ball'), None)
    if closest is not None:
        out.append(f"ball    : first seen at {fmt(seen, '.0f', 'never')} s;  robot stopped 'at ball' at {fmt(at_ball, '.0f', 'never')} s;  "
                   f"SUCCESS (true distance < 10 cm) at {fmt(reached, '.0f', 'never')} s;  closest {100 * closest:.1f} cm;  "
                   f"final {100 * num(rows[-1], 'ball_true_m'):.1f} cm;  "
                   f"TRIAL OUTCOME: {summary.get('outcome') or '-'}" +
                   (f" at {summary['outcome_time_s']:.0f} s" if summary.get('outcome_time_s') else ''))
        radius = [num(r, 'ball_radius_m') for r in rows if num(r, 'ball_radius_m') is not None]
        methods = Counter(r.get('ball_method') for r in rows if r.get('ball_method'))
        out.append(f"          ball radius measured by the camera: " +
                   (f"{100 * radius[-1]:.2f} cm" if radius else 'not yet') +
                   ";  distance method: " + ', '.join(f"{k} {v}" for k, v in methods.most_common()))
        # how good is the robot's own ball distance while the ball is in view (bucketed by true distance)
        pairs = [(num(r, 'ball_true_m'), num(r, 'ball_est_m')) for r in rows
                 if r.get('ball_seen') == '1' and num(r, 'ball_est_m') is not None and num(r, 'ball_true_m') is not None]
        parts = []
        for lo, hi in ((0, 0.15), (0.15, 0.3), (0.3, 0.6), (0.6, 9)):
            errs = sorted(abs(e - t) for t, e in pairs if lo <= t < hi)
            if errs:
                parts.append(f"{100 * lo:.0f}-{100 * hi:.0f} cm: {100 * errs[len(errs) // 2]:.1f} cm (n={len(errs)})"
                             if hi < 9 else f"> {100 * lo:.0f} cm: {100 * errs[len(errs) // 2]:.1f} cm (n={len(errs)})")
        if parts:
            out.append("          ball distance from the camera vs true, median error: " + ';  '.join(parts))

    # perception
    agree = [num(r, 'net_agree_pct') for r in rows if num(r, 'net_agree_pct') is not None]
    svd = [num(r, 'scan_vs_depth_cm') for r in rows if num(r, 'scan_vs_depth_cm') is not None]
    svt = [num(r, 'scan_vs_truth_cm') for r in rows if num(r, 'scan_vs_truth_cm') is not None]
    ms = [num(r, 'net_ms') for r in rows if num(r, 'net_ms') is not None]
    med = lambda a: sorted(a)[len(a) // 2] if a else None
    out.append(f"vision  : network agrees with depth {fmt(sum(agree) / len(agree) if agree else None)}%;  "
               f"scan vs depth median {fmt(med(svd))} cm;  scan vs real walls median {fmt(med(svt))} cm;  "
               f"network {fmt(sum(ms) / len(ms) if ms else None, '.0f')} ms per picture")
    return '\n'.join(out) + '\n'


def main():
    args = sys.argv[1:]
    if args and args[0].isdigit():
        n, args = int(args[0]), []
    else:
        n = 1
    folders = args or sorted(glob.glob(os.path.join(LOG_ROOT, '*', 'steps.csv')), key=os.path.getmtime)[-n:]
    folders = [os.path.dirname(f) if f.endswith('steps.csv') else f for f in folders]
    if not folders:
        print('no log folders found in', LOG_ROOT)
    for folder in folders:
        print(analyse(folder))


if __name__ == '__main__':
    main()
