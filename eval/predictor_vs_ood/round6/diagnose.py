"""Round 6, part 1: why did acting on the warning not help in the round-5 closed loop? Existing logs only, no new runs.

  python eval/predictor_vs_ood/round6/diagnose.py     -> events.csv, stops.csv, diagnose.md, figures/case_*.png

Conditions looked at: 'ours' (monitor.csv has the alarm and the stops) and 'none' (no monitor ran: the alarm ours WOULD have
raised is recomputed from the run's logged pictures and signals with the same model, threshold and alarm rule; the same
recomputation is first compared with monitor.csv of every 'ours' run). Simulator truth (clearance, true pose, walls) is used
for labels and plots only.

  warned (before X)   the alarm was ON at a picture in the 2 s before X and that ON stretch had started >= 1 s before X.
                      X = the closest approach of the close call, or its start (first step below 6 cm).
  chance level        the same rule applied to every picture time that is not within 2 s before a close call or inside one.
"""

import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                          # noqa: E402
import numpy as np                                       # noqa: E402
import pandas as pd                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PVO = os.path.dirname(HERE)
PROJECT = os.path.dirname(os.path.dirname(PVO))
for p in (PVO, os.path.join(PVO, 'round2'), os.path.join(PROJECT, 'eval'), os.path.join(PROJECT, 'eval', 'close_call_analysis'),
          os.path.join(PROJECT, 'controllers', 'new_main')):
    sys.path.insert(0, p)
import build_dataset as bd                               # noqa: E402
import build_round2_data as b2                           # noqa: E402
import common as cc                                      # noqa: E402
import models as nets                                    # noqa: E402
import route_geometry as rg                              # noqa: E402
from grid_map import CELL, WALL, GridMap                 # noqa: E402
from monitor import Alarm                                # noqa: E402
from wall_scan import WallScan                           # noqa: E402

# the round-5 pilot (made in the main working folder before the repository was restructured)
RUNS = os.path.join(PROJECT, 'eval', 'results', 'nav_closed_loop_2026-11-29')
if not os.path.isdir(RUNS):
    RUNS = os.path.join(os.path.dirname(PROJECT), 'visual-reliability-nav', 'eval', 'results', 'nav_closed_loop_2026-11-29')
MODELS = os.path.join(PVO, 'round5', 'models')
CORRUPTIONS = ['reduced_fov', 'occlusion', 'motion_blur', 'noise']
LOOK_BACK, MIN_LEAD, MAX_LEAD = 2.0, 1.0, 10.0
KEEP_WIDTH_5 = 0.25                                      # reduced_fov severity 5 (camera_corruption.KEEP_WIDTH)


# ---------- reading runs ----------
def run_names(condition, corruption):
    runs = pd.read_csv(os.path.join(RUNS, f'{condition}__{corruption}', 'runs_scored.csv'))
    return runs[runs.outcome != 'crashed']


def folder_of(condition, corruption, world, start):
    return os.path.join(RUNS, f'{condition}__{corruption}', 'steps', f'{world}_{start}_network_{corruption}_5')


def offline_scores(folder, corruption, world, thresholds, cache={}):
    """ours (picture + signals, seed 0) on every 8th step of a run, from the logged pictures and step signals"""
    import torch
    fold = int(world[-2:]) - 1
    if fold not in cache:
        model = nets.PictureNet(True)
        model.load_state_dict(torch.load(os.path.join(MODELS, f'main__sig_cc_H3_s0__fold{fold}.pt'), map_location='cpu'))
        cache[fold] = model.eval()
    steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'))
    ahead = np.clip(np.nan_to_num(steps.wall_ahead_m.values.astype(float), nan=1.0), 0, 1)
    cols = np.stack([steps.left_cmd.values, steps.right_cmd.values, ahead, steps.wall_share.values], axis=1).astype(np.float32)
    at = np.arange(0, len(steps), 8)
    at = np.array([s for s in at if os.path.exists(os.path.join(folder, 'images', f'{s:06d}_seen.jpg'))])
    load = b2.stretch if corruption == 'reduced_fov' else bd.load_picture
    pics = torch.from_numpy(np.array([load(os.path.join(folder, 'images', f'{s:06d}_seen.jpg')) for s in at]))
    signals = torch.from_numpy(cols[np.maximum(at[:, None] - 2 * np.arange(8)[None, :], 0)])
    with torch.no_grad():
        score = torch.sigmoid(cache[fold](nets.to_float(pics), nets.prepare_signals(signals))).numpy()
    times = steps.sim_time_s.values[at]
    smoothed = np.array([score[max(0, i - 3):i + 1].mean() for i in range(len(score))])
    alarm = Alarm(thresholds[str(fold)])
    on = np.array([alarm.update(s, t)[0] for s, t in zip(smoothed, times)])
    return pd.DataFrame(dict(step=at, time_s=times, score=score, smoothed=smoothed, alarm=on.astype(int)))


def warned(pictures, x):
    """(alarm ON before x by the rule above?, lead in s: x minus the onset of that ON stretch; nan if no alarm)"""
    t, on = pictures.time_s.values, pictures.alarm.values.astype(bool)
    window = np.where((t >= x - LOOK_BACK - 1e-9) & (t < x - 1e-9) & on)[0]
    if len(window) == 0:
        return False, math.nan
    i = window[0]
    while i > 0 and on[i - 1]:
        i -= 1
    lead = x - max(t[i], x - MAX_LEAD)
    return lead >= MIN_LEAD - 1e-9, lead


def kind_of(x, events):
    """what a moment (a stop) is with respect to the close calls of its run"""
    if any(e['start_s'] <= x <= e['end_s'] for e in events):
        return 'during a close call'
    gap = min((e['start_s'] - x for e in events if x < e['start_s']), default=math.inf)
    return 'close call starts within 2 s' if gap <= 2 else 'close call starts 2-5 s later' if gap <= 5 else 'nothing within 5 s'


def events_of(steps):
    out = []
    t, c = steps.sim_time_s.values, steps.true_clearance_m.values
    for a, b in cc.close_call_events(t, c):
        m = a + int(np.argmin(c[a:b + 1]))
        out.append(dict(start_s=t[a], end_s=t[b], min_s=t[m], min_cm=100 * c[m], collision=bool(c[m] < cc.COLLISION_M),
                        x=steps.true_x.values[m], y=steps.true_y.values[m]))
    return out


# ---------- what happens after a stop ----------
def position(steps, t):
    i = min(np.searchsorted(steps.sim_time_s.values, t), len(steps) - 1)
    return np.array([steps.true_x.values[i], steps.true_y.values[i]])


def after_stop(steps, none_steps, stop_s):
    """direction of travel in the 1.5 s before the stop and after it ends, and how far the path driven in the 5 s after the
    stop gets from the path of the same start without warnings (spatially, whatever the time)"""
    before = position(steps, stop_s) - position(steps, stop_s - 1.5)
    resumed = position(steps, stop_s + 2.5) - position(steps, stop_s + 1.0)
    angle = math.nan
    if np.linalg.norm(before) > 0.03 and np.linalg.norm(resumed) > 0.03:     # driving both times (not turning on the spot)
        angle = math.degrees(abs(math.atan2(before[0] * resumed[1] - before[1] * resumed[0], float(before @ resumed))))
    t = steps.sim_time_s.values
    part = steps[(t > stop_s + 1.0) & (t <= stop_s + 6.0)]
    if len(part) == 0:
        return angle, math.nan
    other = np.stack([none_steps.true_x.values, none_steps.true_y.values], axis=1)
    own = np.stack([part.true_x.values, part.true_y.values], axis=1)
    deviation = max(np.min(np.linalg.norm(other - p, axis=1)) for p in own)
    return angle, 100 * deviation


# ---------- the robot's map, rebuilt from the logged wall masks ----------
def rebuild_map(folder, corruption, steps, until_s):
    """GridMap from the saved wall masks (every 4th step, quarter resolution) at the logged odometry poses; each scan is
    used for the 4 steps it covers. Returns the map and the median difference to the logged 16-sector distances of walls
    closer than 0.5 m (cm)."""
    import cv2
    width = int(256 * (KEEP_WIDTH_5 if corruption == 'reduced_fov' else 1)) // 4 * 4
    fov = 2 * math.atan(math.tan(1.4 / 2) * width / 256)
    scanner = WallScan(width, 192, fov)
    grid, scan, errors = GridMap(), None, []
    for k, row in enumerate(steps.itertuples()):
        if row.sim_time_s > until_s:
            break
        if k % 4 == 0:
            path = os.path.join(folder, 'images', f'{k:06d}_walls.png')
            mask = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
            full = cv2.resize(mask, (width, 192), interpolation=cv2.INTER_NEAREST) > 127
            # (a saved pixel is the TOP-LEFT pixel of its 4 x 4 block, so the enlarged mask sits low: move it up one row,
            #  which removes the bias against the logged distances)
            scan = scanner.scan(np.vstack([full[1:], full[-1:]]))
            angle, dist, hit = scan
            per = len(dist) // 16
            for s in range(16):
                part = slice(s * per, (s + 1) * per)
                logged = getattr(row, f'scan_{s:02d}_m')
                if hit[part].any() and np.isfinite(logged) and logged < 0.5:     # (the map only draws walls this close)
                    errors.append(100 * abs(dist[part][hit[part]].min() - logged))
        pose = (row.odo_x, row.odo_y, row.odo_heading)
        grid.add_scan(pose, *scan)
        grid.clear_under_robot(row.odo_x, row.odo_y)
    return grid, float(np.median(errors)) if errors else math.nan


def to_world(steps, x, y):
    """odometry frame -> world frame, using the true start pose (plots only)"""
    first = steps.iloc[0]
    turn = first.true_heading - first.odo_heading
    dx, dy = x - first.odo_x, y - first.odo_y
    return (first.true_x + dx * math.cos(turn) - dy * math.sin(turn),
            first.true_y + dx * math.sin(turn) + dy * math.cos(turn))


def draw_walls(ax, world):
    text = open(os.path.join(PROJECT, 'testing_worlds', f'{world}.wbt'), encoding='utf-8').read()
    for wx, wy, hx, hy, angle in rg.parse_wall_boxes(text):
        corners = np.array([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)])
        rotation = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
        ax.add_patch(plt.Polygon(corners @ rotation.T + (wx, wy), color='0.25'))
    field = rg.RouteField(os.path.join(PROJECT, 'testing_worlds', f'{world}.wbt'))
    s = field.size
    ax.plot([-s, 0, 0, -s, -s], [-s, -s, 0, 0, -s], color='0.25', lw=2)


def plot_case(name, title, case, thresholds, window=(12.0, 8.0)):
    corruption, world, start, t_focus = case
    folder = folder_of('ours', corruption, world, start)
    steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'))
    none = pd.read_csv(os.path.join(folder_of('none', corruption, world, start), 'steps.csv.gz'))
    monitor = pd.read_csv(os.path.join(folder, 'monitor.csv'))
    t = steps.sim_time_s.values
    part = (t >= t_focus - window[0]) & (t <= t_focus + window[1])
    on = np.zeros(len(steps), bool)
    for r in monitor.itertuples():
        on[int(r.step):int(r.step) + 8] = bool(r.alarm)
    grid, error = rebuild_map(folder, corruption, steps, t_focus)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5.6))
    for ax in axes:
        draw_walls(ax, world)
        ax.set_aspect('equal')
    ax = axes[0]
    ax.plot(none.true_x, none.true_y, color='0.6', ls=':', lw=1.2, label='same start, no warning (whole run)')
    for mask, colour, label in ((part & ~on, 'tab:blue', 'ours, warning off'), (part & on, 'tab:red', 'ours, warning on')):
        ax.plot(steps.true_x.where(mask), steps.true_y.where(mask), color=colour, lw=2.5, label=label)
    stops = monitor[(monitor.stop == 1) & (monitor.time_s >= t_focus - window[0]) & (monitor.time_s <= t_focus + window[1])]
    for n, r in enumerate(stops.itertuples()):
        p = position(steps, r.time_s)
        ax.plot(*p, 'x', color='tab:orange', ms=9, mew=2.5, label='stop' if n == 0 else None)
        ax.annotate(f'{r.time_s - t_focus:+.0f}s', p, fontsize=7, xytext=(4, 3 + 7 * (n % 3)), textcoords='offset points')
    close = [e for e in events_of(steps) if abs(e['min_s'] - t_focus) < 0.2]
    for e in close:
        ax.plot(e['x'], e['y'], '*', color='k', ms=14, label=f"closest approach {e['min_cm']:.1f} cm")
    centre = position(steps, t_focus)
    ax.legend(fontsize=7, loc='upper left')
    ax.set_title(f'true walls and path, {window[0]:.0f} s before to {window[1]:.0f} s after', fontsize=9)

    ax = axes[1]
    rows, cols = np.nonzero(grid.score > WALL)
    mx, my = grid.centre(rows, cols)
    wx, wy = to_world(steps, mx, my)
    ax.plot(wx, wy, 's', color='tab:purple', ms=2.2, label="robot's map: wall squares")
    ox, oy = to_world(steps, steps.odo_x.values, steps.odo_y.values)
    ax.plot(ox[part & (t <= t_focus)], oy[part & (t <= t_focus)], color='tab:green', lw=2, label="robot's own position estimate")
    ax.legend(fontsize=7, loc='upper left')
    ax.set_title(f"robot's map at that moment (rebuilt from logged masks)", fontsize=9)
    for ax in axes:
        ax.set_xlim(centre[0] - 0.45, centre[0] + 0.45)
        ax.set_ylim(centre[1] - 0.45, centre[1] + 0.45)
    fig.suptitle(f'{title}\n{world}, start {start}, {corruption} 5, time {t_focus:.1f} s', fontsize=10)
    fig.tight_layout()
    os.makedirs(os.path.join(HERE, 'figures'), exist_ok=True)
    fig.savefig(os.path.join(HERE, 'figures', f'{name}.png'), dpi=110)
    plt.close(fig)
    return error


def main():
    import json
    thresholds = json.load(open(os.path.join(PVO, 'round5', 'thresholds.json')))['sig_cc_H3']['0']
    events, stops, chance, agreement, base = [], [], [], [], []
    for corruption in CORRUPTIONS:
        for condition in ('none', 'ours'):
            for run in run_names(condition, corruption).itertuples():
                folder = folder_of(condition, corruption, run.world, run.start)
                steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'))
                offline = offline_scores(folder, corruption, run.world, thresholds)
                if condition == 'ours':
                    pictures = pd.read_csv(os.path.join(folder, 'monitor.csv'))
                    both = pictures.merge(offline, on='step', suffixes=('', '_off'))
                    agreement.append((len(both), float((both.score - both.score_off).abs().max()),
                                      int((both.alarm != both.alarm_off).sum()), corruption))
                else:
                    pictures = offline
                key = dict(condition=condition, corruption=corruption, world=run.world, start=run.start)
                here = events_of(steps)
                for e in here:
                    row = dict(key, **e)
                    row['warned_before_min'], row['lead_before_min_s'] = warned(pictures, e['min_s'])
                    row['warned_before_start'], row['lead_before_start_s'] = warned(pictures, e['start_s'])
                    events.append(row)
                times = pictures.time_s.values
                far = np.array([all(not (e['start_s'] - LOOK_BACK <= x <= e['end_s']) for e in here) for x in times])
                chance += [dict(key, hit=warned(pictures, x)[0]) for x in times[far]]
                if condition == 'ours':
                    none = pd.read_csv(os.path.join(folder_of('none', corruption, run.world, run.start), 'steps.csv.gz'))
                    near = [e for e in events_of(none)]
                    base += [dict(corruption=corruption, kind=kind_of(x, here)) for x in times]
                    for s in pictures[pictures.stop == 1].itertuples():
                        angle, deviation = after_stop(steps, none, s.time_s)
                        p = position(steps, s.time_s)
                        corner = any(math.dist((e['x'], e['y']), p) < 0.20 for e in near)
                        stops.append(dict(key, time_s=s.time_s, kind=kind_of(s.time_s, here), turn_after_deg=angle, off_unwarned_path_cm=deviation,
                                          clearance_cm=100 * float(steps.true_clearance_m.values[int(s.step)]),
                                          unwarned_run_had_close_call_here=corner))
        print(corruption, 'done', flush=True)

    events, stops, chance, base = pd.DataFrame(events), pd.DataFrame(stops), pd.DataFrame(chance), pd.DataFrame(base)
    # the same place in the paired run (same start): a close call within 10 cm
    other = {'none': 'ours', 'ours': 'none'}
    events['same_place_in_other_run'] = [bool(len(events[(events.condition == other[e.condition]) & (events.corruption == e.corruption) &
                                                       (events.world == e.world) & (events.start == e.start) &
                                                       (np.hypot(events.x - e.x, events.y - e.y) < 0.10)]))
                                         for e in events.itertuples()]
    last_stop = []
    for e in events.itertuples():
        s = stops[(stops.corruption == e.corruption) & (stops.world == e.world) & (stops.start == e.start) & (stops.time_s < e.min_s)] \
            if e.condition == 'ours' and len(stops) else stops.iloc[:0]
        last_stop.append(e.min_s - s.time_s.max() if len(s) else math.nan)
    events['last_stop_before_min_s'] = last_stop
    events.round(3).to_csv(os.path.join(HERE, 'events.csv'), index=False)
    stops.round(3).to_csv(os.path.join(HERE, 'stops.csv'), index=False)

    out = []
    a = np.array([x[:3] for x in agreement], dtype=float)
    out.append(f'Offline alarm vs monitor.csv on the {len(a)} ours runs: {int(a[:, 0].sum())} pictures, largest score difference '
               f'{a[:, 1].max():.4f}, pictures with a different alarm state {int(a[:, 2].sum())}.')
    out.append('')
    out.append('| condition | corruption | close calls | collisions | warned >= 1 s before closest approach | ... before the start (< 6 cm) | chance level | same place in paired run |')
    out.append('|---|---|---|---|---|---|---|---|')
    for condition in ('none', 'ours'):
        for corruption in CORRUPTIONS + ['all']:
            e = events[(events.condition == condition) & ((events.corruption == corruption) | (corruption == 'all'))]
            c = chance[(chance.condition == condition) & ((chance.corruption == corruption) | (corruption == 'all'))]
            if len(e) == 0:
                continue
            col = e[e.collision]
            out.append(f'| {condition} | {corruption} | {len(e)} | {len(col)} | {int(e.warned_before_min.sum())} ({int(col.warned_before_min.sum())} of the collisions) | '
                       f'{int(e.warned_before_start.sum())} ({int(col.warned_before_start.sum())}) | {100 * c.hit.mean():.0f}% | {int(e.same_place_in_other_run.sum())} |')
    out.append('')
    lead = events[events.warned_before_start].groupby('condition').lead_before_start_s.median()
    out.append('Median lead before the start, warned events: ' + ', '.join(f'{k} {v:.1f} s' for k, v in lead.items()))
    out.append('')
    kinds = ['during a close call', 'close call starts within 2 s', 'close call starts 2-5 s later', 'nothing within 5 s']
    out.append('| ours stops | ' + ' | '.join(CORRUPTIONS) + ' | all | any moment of the ours runs |')
    out.append('|---|' + '---|' * (len(CORRUPTIONS) + 2))
    for kind in kinds:
        cells = [f'{int(((stops.corruption == c) & (stops.kind == kind)).sum())}' for c in CORRUPTIONS]
        out.append(f'| {kind} | ' + ' | '.join(cells) + f' | {int((stops.kind == kind).sum())} ({100 * (stops.kind == kind).mean():.1f}%) | '
                   f'{100 * (base.kind == kind).mean():.1f}% |')
    out.append('| all stops | ' + ' | '.join(str(int((stops.corruption == c).sum())) for c in CORRUPTIONS) + f' | {len(stops)} | |')
    out.append('')
    driving = stops.turn_after_deg.dropna()
    out.append(f'Stops with the robot driving before and after: {len(driving)} of {len(stops)}. Direction changed by less than 30 deg: '
               f'{int((driving < 30).sum())} ({100 * (driving < 30).mean():.0f}%), median change {driving.median():.0f} deg.')
    dev = stops.off_unwarned_path_cm.dropna()
    out.append(f'Path in the 5 s after a stop vs the path of the same start without warnings: never more than 3 cm away in '
               f'{int((dev < 3).sum())} of {len(dev)} ({100 * (dev < 3).mean():.0f}%), median largest distance {dev.median():.1f} cm.')
    before = stops[stops.kind.isin(kinds[1:3])]
    out.append(f'Of the {len(before)} stops followed by a close call within 5 s: {int((before.off_unwarned_path_cm < 3).sum())} stayed within 3 cm of '
               f'the unwarned path; {int(before.unwarned_run_had_close_call_here.sum())} were within 20 cm of a close call of the unwarned run.')
    out.append('')
    out.append('Close calls of the ours runs (one row each):')
    out.append('')
    out.append('| corruption | maze, start | start s | min cm | warned >= 1 s before min (lead s) | last stop before min (s) | same place without warnings |')
    out.append('|---|---|---|---|---|---|---|')
    for condition in ('ours', 'none'):
        if condition == 'none':
            out += ['', 'Close calls of the no-warning runs (alarm recomputed):', '',
                    '| corruption | maze, start | start s | min cm | warned >= 1 s before min (lead s) | | same place with ours |',
                    '|---|---|---|---|---|---|---|']
        for e in events[events.condition == condition].itertuples():
            leadm = '-' if math.isnan(e.lead_before_min_s) else f'{e.lead_before_min_s:.1f}'
            stop = '' if condition == 'none' else ('-' if math.isnan(e.last_stop_before_min_s) else f'{e.last_stop_before_min_s:.1f}')
            out.append(f'| {e.corruption} | {e.world[-2:]} {e.start} | {e.start_s:.1f} | {e.min_cm:.1f}{" collision" if e.collision else ""} | '
                       f'{"yes" if e.warned_before_min else "no"} ({leadm}) | {stop} | {"yes" if e.same_place_in_other_run else "no"} |')

    # three typical cases
    ours = events[(events.condition == 'ours') & events.corruption.isin(['reduced_fov', 'motion_blur'])]
    cases = []
    a = ours[ours.warned_before_start & ours.same_place_in_other_run].sort_values('min_cm')
    b = ours[~ours.warned_before_min].sort_values('min_cm')
    if len(a):
        e = a.iloc[0]
        cases.append(('case_1_warned_but_happened', 'Warned in time, close call happened anyway (also without warnings)', (e.corruption, e.world, e.start, e.min_s)))
    if len(b):
        e = b.iloc[0]
        cases.append(('case_2_not_warned', 'Close call with no warning in time', (e.corruption, e.world, e.start, e.min_s)))
    quiet = stops[(stops.kind == 'nothing within 5 s') & (stops.corruption == 'reduced_fov')]
    clean = quiet.groupby(['corruption', 'world', 'start']).time_s.agg(['size', 'median'])
    clean = clean[[len(events[(events.condition == 'ours') & (events.corruption == k[0]) & (events.world == k[1]) & (events.start == k[2])]) == 0 for k in clean.index]]
    if len(clean):
        k = clean['size'].idxmax()
        cases.append(('case_3_stops_at_nothing', 'Stops although nothing happens', (*k, float(clean.loc[k, 'median']))))
    out.append('')
    for name, title, case in cases:
        error = plot_case(name, title, case, thresholds)
        out.append(f'{name}: {title}: {case[1]} {case[2]} {case[0]} at {case[3]:.1f} s; rebuilt map vs logged scan distances, median difference {error:.1f} cm')
    text = '\n'.join(out)
    open(os.path.join(HERE, 'diagnose.md'), 'w', encoding='utf-8').write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
