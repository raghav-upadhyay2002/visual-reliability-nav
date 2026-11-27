"""TASK 4 helper: the numbers behind sweep_plan.md (nothing is run in Webots).

1. Close-call events per run for every corruption x severity (current start positions).
2. Hotspots: close calls repeat at the same few places. We group the events of each maze into places
   (events less than 0.25 m from a place's centre belong to it); a hotspot has events from >= 2 different runs.
3. Passage rate: of the runs that drove within 0.25 m of a hotspot, how many had a close call there?
   (Optimistic: the hotspots were picked BECAUSE they had close calls. A pilot must confirm it.)
4. Cost of one run: simulated seconds, wall-clock, picture size.

Run:  python sweep_numbers.py
Uses ground truth positions (true_x, true_y): fine here, this is planning from finished runs.
"""

import math
import os

import numpy as np
import pandas as pd

import common

RADIUS_M = 0.25
SEVERITIES = [4, 5]          # the severities with the most close calls
TARGET = 30


def find_hotspots(events):
    """Greedy grouping of the events of each maze into places. Returns a list of dicts."""
    spots = []
    for world, part in events.groupby('world'):
        places = []                                   # each place: list of event rows
        for ev in part.itertuples():
            for place in places:
                cx = np.mean([e.x_at_min for e in place])
                cy = np.mean([e.y_at_min for e in place])
                if math.hypot(ev.x_at_min - cx, ev.y_at_min - cy) < RADIUS_M:
                    place.append(ev)
                    break
            else:
                places.append([ev])
        for place in places:
            if len({e.run for e in place}) >= 2:
                spots.append(dict(world=world, split=place[0].split, x=np.mean([e.x_at_min for e in place]),
                                  y=np.mean([e.y_at_min for e in place]), events=len(place),
                                  runs=len({e.run for e in place}),
                                  corruptions=len({e.corruption for e in place})))
    return pd.DataFrame(spots)


def passes_hotspot(run, spot):
    steps = common.read_steps(run.steps_dir, ['true_x', 'true_y'])
    return bool((np.hypot(steps.true_x - spot.x, steps.true_y - spot.y) < RADIUS_M).any())


def main():
    runs = common.load_runs()
    events = pd.read_csv(os.path.join(common.HERE, 'close_calls.csv'))
    n_events = events.groupby(['corruption', 'severity']).size()

    # 1. event rate per run, current starts
    rate = runs.groupby(['corruption', 'severity']).size().rename('runs').to_frame()
    rate['events'] = n_events
    rate['events'] = rate.events.fillna(0).astype(int)
    rate['events_per_run'] = rate.events / rate.runs
    print('1. close-call events per run (all mazes, current starts)')
    print(rate.round(3).to_string())

    # 2. hotspots
    spots = find_hotspots(events)
    in_spot = 0
    for s in spots.itertuples():
        near = events[(events.world == s.world) & (np.hypot(events.x_at_min - s.x, events.y_at_min - s.y) < RADIUS_M)]
        in_spot += len(near)
    print(f'\n2. {len(events)} events; {len(spots)} hotspots (>= 2 runs) containing {in_spot} events '
          f'({100 * in_spot / len(events):.0f}%) -- events inside a hotspot circle (a circle can be counted twice if overlapping)')
    print(spots.groupby('split').agg(hotspots=('x', 'size'), events=('events', 'sum')).to_string())
    print('hotspots per maze (top 8):')
    print(spots.groupby('world').size().sort_values(ascending=False).head(8).to_string())
    print('hotspots seen under >= 3 different corruptions:', int((spots.corruptions >= 3).sum()))
    spots.to_csv(os.path.join(common.HERE, 'hotspots.csv'), index=False, float_format='%.3f')

    # 3. passage rate at hotspots, severities 4-5
    totals = {}
    for spot in spots.itertuples():
        for run in runs[(runs.world == spot.world) & runs.severity.isin(SEVERITIES)].itertuples():
            if not passes_hotspot(run, spot):
                continue
            n_close = int(((events.run == run.run) & (np.hypot(events.x_at_min - spot.x, events.y_at_min - spot.y) < RADIUS_M)).sum())
            t = totals.setdefault(run.corruption, [0, 0])
            t[0] += 1
            t[1] += n_close
    print(f'\n3. passage rate at hotspots, severities {SEVERITIES}: runs that drove within {RADIUS_M} m of a hotspot')
    table = []
    for corruption in common.CORRUPTIONS:
        passes, ev = totals.get(corruption, [0, 0])
        sel = rate.loc[corruption].loc[SEVERITIES]
        current = sel.events.sum() / sel.runs.sum()
        passage = ev / passes if passes else np.nan
        table.append(dict(corruption=corruption, current_events_per_run=current,
                          runs_needed_current_starts=TARGET / current if current else np.inf,
                          hotspot_passes=passes, hotspot_events=ev, events_per_hotspot_pass=passage,
                          runs_needed_corner_starts=TARGET / passage if passage else np.inf))
    table = pd.DataFrame(table)
    print(table.round(3).to_string(index=False))
    table.to_csv(os.path.join(common.HERE, 'sweep_numbers.csv'), index=False, float_format='%.4f')

    # 4. cost of a run
    print(f'\n4. mean simulated time per run in the existing sweeps: {runs.sim_time_s.mean():.1f} s '
          f'(median {runs.sim_time_s.median():.1f} s); runs that reached the ball: median '
          f'{runs[runs.outcome == "success"].sim_time_s.median():.1f} s')
    runs['finished'] = pd.to_datetime(runs.finished_at)
    for sweep, part in runs.groupby('sweep'):
        hours = (part.finished.max() - part.finished.min()).total_seconds() / 3600
        print(f'   {sweep}: {len(part)} runs, {part.sim_time_s.sum() / 3600:.1f} simulated hours in {hours:.1f} wall-clock hours '
              f'= {part.sim_time_s.sum() / 3600 / hours:.2f} simulated hours per hour')
    sizes = []
    for run in runs.sample(40, random_state=0).itertuples():
        folder = os.path.join(run.steps_dir, 'images')
        size = sum(os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder))
        steps = len(common.read_steps(run.steps_dir, ['step']))
        sizes.append((size, len(os.listdir(folder)) // 4, steps, run.sim_time_s))
    sizes = np.array(sizes, dtype=float)
    print(f'   pictures: {sizes[:, 0].sum() / sizes[:, 1].sum() / 1024:.1f} kB per picture set (seen+clean+walls+true), '
          f'{sizes[:, 1].sum() / sizes[:, 3].sum():.2f} sets per simulated second in the sample')


if __name__ == '__main__':
    main()
