"""TASK 2: find the close calls (robot centre closer than 6 cm to a wall) in every run.

One event = one continuous stretch below 6 cm. A new event starts only after the robot stayed above 6 cm
for at least 1 s. A collision is an event whose minimum is below 4 cm.

The step logs have no "blocked" or "backing up" state names, so we read them from the step log instead:
    blocked      the camera sees a wall closer than 6 cm straight ahead (wall_ahead_m < 6 cm) while the robot
                 is in a driving state (explore / to ball)  -> navigator.py then turns on the spot
    backing up   both wheel commands are negative

Run:  python close_calls.py
Writes: close_calls.csv (one row per event), close_call_counts.csv, close_call_folds.csv
Uses ground truth (true_clearance_m): fine here, this is labelling of finished runs.
"""

import os

import numpy as np
import pandas as pd

import common

DRIVING_STATES = ['explore', 'to ball (path)', 'to ball (straight)']
LOOK_BACK_S = 2.0
TARGET_PER_FOLD = 30


def blocked_steps(steps):
    """True for every step where the navigator is blocked (see the top of this file)."""
    ahead = steps.wall_ahead_m.fillna(np.inf)
    return ((ahead < common.STOP_AHEAD_M) & steps.state.isin(DRIVING_STATES)).to_numpy()


def backing_steps(steps):
    return ((steps.left_cmd < 0) & (steps.right_cmd < 0)).to_numpy()


def events_of_run(run):
    """All close-call events of one run, as a list of dicts, plus the run's lowest clearance."""
    steps = common.read_steps(run.steps_dir, ['sim_time_s', 'state', 'left_cmd', 'right_cmd', 'wall_ahead_m',
                                              'true_clearance_m', 'true_x', 'true_y'])
    times = steps.sim_time_s.to_numpy()
    clearance = steps.true_clearance_m.to_numpy()
    blocked, backing = blocked_steps(steps), backing_steps(steps)
    rows = []
    for first, last in common.close_call_events(times, clearance):
        at_min = first + int(np.argmin(clearance[first:last + 1]))
        before = (times >= times[at_min] - LOOK_BACK_S) & (times <= times[at_min])
        rows.append(dict(run=run.run, world=run.world, start=run.start, split=run.split,
                         corruption=run.corruption, severity=run.severity,
                         event_start_s=times[first], event_end_s=times[last], time_of_min_s=times[at_min],
                         min_clearance_m=clearance[at_min], collided=bool(clearance[at_min] < common.COLLISION_M),
                         state_at_min=steps.state.iloc[at_min],
                         left_cmd_at_min=steps.left_cmd.iloc[at_min], right_cmd_at_min=steps.right_cmd.iloc[at_min],
                         x_at_min=steps.true_x.iloc[at_min], y_at_min=steps.true_y.iloc[at_min],
                         blocked_in_2s_before=bool(blocked[before].any()),
                         backing_up_in_2s_before=bool(backing[before].any())))
    return rows, float(clearance.min())


def main():
    runs = common.load_runs()
    events, lowest = [], []
    for run in runs.itertuples():
        rows, low = events_of_run(run)
        events += rows
        lowest.append(low)
    events = pd.DataFrame(events)
    runs['lowest_from_steps_m'] = lowest
    events.to_csv(os.path.join(common.HERE, 'close_calls.csv'), index=False, float_format='%.4f')

    # check: does the step log agree with the run summary (closest_wall_m)?
    diff = (runs.lowest_from_steps_m - runs.closest_wall_m).abs()
    print(f'runs: {len(runs)}; step-log minimum differs from runs_scored closest_wall_m by more than 1 mm in '
          f'{int((diff > 0.001).sum())} runs (largest difference {diff.max():.4f} m)')
    print(f'runs with outcome collided: {int((runs.outcome == "collided").sum())}; '
          f'runs with minimum < 4 cm in the step log: {int((runs.lowest_from_steps_m < common.COLLISION_M).sum())}')

    # counts per run
    runs['close_call_events'] = runs.run.map(events.groupby('run').size()).fillna(0).astype(int)
    runs['collisions_events'] = runs.run.map(events[events.collided].groupby('run').size()).fillna(0).astype(int)
    runs['has_close_call'] = runs.close_call_events > 0
    runs['collided_run'] = runs.outcome == 'collided'
    print(f'close-call events: {len(events)} (of which collisions: {int(events.collided.sum())}); '
          f'runs with a close call: {int(runs.has_close_call.sum())}')

    def count_table(by):
        t = runs.groupby(by).agg(runs=('run', 'size'), collisions=('collided_run', 'sum'),
                                 close_call_events=('close_call_events', 'sum'),
                                 runs_with_close_call=('has_close_call', 'sum')).reset_index()
        t['close_call_events_per_100_runs'] = (100 * t.close_call_events / t.runs).round(1)
        return t

    counts = count_table(['corruption', 'severity', 'split'])
    counts.to_csv(os.path.join(common.HERE, 'close_call_counts.csv'), index=False)
    for by in (['corruption'], ['severity'], ['split']):
        print('\nby', by)
        print(count_table(by).to_string(index=False))
    print('\ncorruption x split')
    print(count_table(['corruption', 'split']).to_string(index=False))

    # leave-one-corruption-out folds: the held-out corruption's close calls on the TEST mazes
    folds = []
    test_runs = runs[runs.split == 'test']
    for corruption in common.CORRUPTIONS:
        sel = test_runs[test_runs.corruption == corruption]
        n = int(sel.close_call_events.sum())
        folds.append(dict(held_out=corruption, test_runs=len(sel), test_close_call_events=n,
                          test_runs_with_close_call=int(sel.has_close_call.sum()),
                          test_collision_events=int(sel.collisions_events.sum()),
                          target=TARGET_PER_FOLD, short_by=max(0, TARGET_PER_FOLD - n)))
    folds = pd.DataFrame(folds)
    folds.to_csv(os.path.join(common.HERE, 'close_call_folds.csv'), index=False)
    print('\nleave-one-corruption-out folds (test mazes)')
    print(folds.to_string(index=False))

    print('\nstate at the minimum:')
    print(events.state_at_min.value_counts().to_string())
    print('\nblocked in the 2 s before the minimum:', int(events.blocked_in_2s_before.sum()),
          '| backing up:', int(events.backing_up_in_2s_before.sum()), '| of', len(events))
    turning = (events.left_cmd_at_min - events.right_cmd_at_min).abs() > 1
    print('turning at the minimum (wheel commands differ by more than 1 rad/s):', int(turning.sum()), 'of', len(events))
    print('collision events preceded by backing up:', int(events[events.collided].backing_up_in_2s_before.sum()), 'of',
          int(events.collided.sum()))
    print('collision events by blocked/backing:\n',
          events[events.collided][['blocked_in_2s_before', 'backing_up_in_2s_before']].value_counts().to_string())


if __name__ == '__main__':
    main()
