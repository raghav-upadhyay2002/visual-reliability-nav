"""Size of the main sweep, from the pilot and the old sweeps (nothing is run).

Rule used (change the numbers at the top to try other targets):
  * test mazes:      at least TEST_TARGET close calls per danger corruption IN TOTAL (old sweeps + new sweep)
  * train+val mazes: at least TRAIN_TARGET close calls per danger corruption in total (the training data of a fold)
  * runs needed = (target - events we already have) / rate, times MARGIN (the rate is only an estimate)
  * rate = close-call events per run at severity 4-5, pooled over the old sweeps and the pilot (pilot = severity 5 only,
           reduced_fov and motion_blur only; occlusion and defocus_blur were not piloted: old rate only)
  * runs available = corner starts x 2 severities (4 and 5)

Run:  python eval/corner_starts/sweep_size.py
"""

import math
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(os.path.dirname(HERE), 'close_call_analysis')

TEST_TARGET = 30
TRAIN_TARGET = 60       # my assumption for "training has enough events" (2 x the test target); change it here
MARGIN = 1.25
SEVERITIES = 2          # severity 4 and 5
DANGER = ['reduced_fov', 'occlusion', 'motion_blur', 'defocus_blur']
# simulated seconds per run: measured in the pilot for reduced_fov and motion_blur (60 s limit);
# not measured for occlusion (60 s limit) and defocus_blur (120 s limit: 71% of its old close calls came after 60 s)
SIM_SECONDS = {'reduced_fov': 32.4, 'motion_blur': 49.2, 'occlusion': 60.0, 'defocus_blur': 120.0}
SIM_HOURS_PER_HOUR = 2.4        # measured in the pilot (5 Webots at a time); the old sweeps ran at 1.9 and 3.8


def main():
    old = pd.read_csv(os.path.join(OLD, 'close_call_counts.csv'))
    old['group'] = old.split.map(lambda s: 'test' if s == 'test' else 'train+val')
    pilot = pd.read_csv(os.path.join(HERE, 'pilot_summary.csv'))
    pilot = pilot[pilot.mazes.isin(['test', 'train'])]

    starts = pd.read_csv(os.path.join(HERE, 'corner_starts.csv'))
    starts['group'] = starts.maze.map(lambda m: 'test' if m.startswith('test_') else 'train+val')
    available = starts.groupby('group').size() * SEVERITIES
    print(f'corner starts: test {int(available["test"] / SEVERITIES)}, train+val {int(available["train+val"] / SEVERITIES)} '
          f'-> runs per corruption at severity 4 and 5: test {int(available["test"])}, train+val {int(available["train+val"])}\n')

    rows = []
    for group, target in (('test', TEST_TARGET), ('train+val', TRAIN_TARGET)):
        for c in DANGER:
            o = old[(old.corruption == c) & (old.group == group)]
            have = int(o.close_call_events.sum())                              # all severities
            hi = o[o.severity.isin([4, 5])]
            events, runs = int(hi.close_call_events.sum()), int(hi.runs.sum())
            p = pilot[(pilot.corruption == c) & (pilot.mazes == ('test' if group == 'test' else 'train'))]
            if len(p):
                events, runs = events + int(p.events.sum()), runs + int(p.runs.sum())
            rate = events / runs
            if rate == 0:                                                      # no event seen: use the all-mazes rate
                allm = old[(old.corruption == c) & old.severity.isin([4, 5])]
                rate = allm.close_call_events.sum() / allm.runs.sum()
                note = 'rate 0 in this group, all-mazes rate used'
            else:
                note = ''
            need = max(0, target - have)
            n = math.ceil(MARGIN * need / rate) if need else 0
            rows.append(dict(group=group, corruption=c, events_have=have, events_needed=need, rate_per_run=round(rate, 3),
                             runs_needed=n, runs_available=int(available[group]),
                             reachable='yes' if n <= available[group] else f'no (x{n / available[group]:.1f} more starts)',
                             sim_hours=round(n * SIM_SECONDS[c] / 3600, 1), note=note))
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(HERE, 'sweep_size.csv'), index=False)
    pd.set_option('display.width', 250)
    print(table.to_string(index=False))
    for group, part in table.groupby('group'):
        print(f'{group}: {part.runs_needed.sum()} runs, {part.sim_hours.sum():.1f} simulated hours')
    total_runs, total_h = table.runs_needed.sum(), table.sim_hours.sum()
    print(f'\ntotal: {total_runs} runs, {total_h:.1f} simulated hours = {total_h / SIM_HOURS_PER_HOUR:.0f} wall-clock hours at {SIM_HOURS_PER_HOUR} '
          f'(range {total_h / 3.8:.0f} to {total_h / 1.9:.0f} hours at the old sweeps\' speeds)')
    print(f'disk at 85 MB per simulated hour (pilot): {total_h * 85 / 1000:.1f} GB')


if __name__ == '__main__':
    main()
