"""Step 1: turn recorded runs into tables of pictures (nothing is run in Webots).

    python eval/predictor/build_data.py old      the two old sweeps  -> cache/old/    (about 25 minutes)
    python eval/predictor/build_data.py fresh    the top-up sweep    -> cache/fresh/

For every picture (every 0.512 s) it stores
  * the robot's picture at 64 x 48; a narrow reduced_fov picture is stretched to that shape,
  * the robot's own signals over the last 0.9 s: wheel commands, wall straight ahead, wall share of the picture,
  * LABELS from the simulator truth: time until the collision, time until the next close call.
events.csv lists every close-call event. For `old` it also builds the clean pictures the OOD models learn from
(clean.u8: every 6th picture of every run, before corruption).
"""

import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c                           # noqa: E402

STEP_COLUMNS = ['step', 'sim_time_s', 'left_cmd', 'right_cmd', 'wall_share', 'wall_ahead_m', 'true_clearance_m']
CLEAN_STRIDE = 6
PROCESSES = min(14, os.cpu_count())


def load_picture(path, narrow):
    """a saved 128 x 96 picture -> 64 x 48 x 3 uint8. narrow (reduced_fov): the strip is stretched, no black borders."""
    picture = Image.open(path).convert('RGB')
    return np.asarray(picture.resize((c.IMG_W, c.IMG_H), Image.BILINEAR if narrow else Image.BOX))


def process_run(args):
    """one run -> (table of its pictures, pictures, signals, close-call events)"""
    run, steps_dir, corruption = args
    steps = c.read_steps(steps_dir, STEP_COLUMNS)
    times, clearance = steps.sim_time_s.values, steps.true_clearance_m.values

    events = c.close_call_events(times, clearance)
    event_starts = np.array([times[a] for a, _ in events])
    collided_at = np.where(clearance < c.COLLISION_M)[0]
    t_collision = times[collided_at[0]] if len(collided_at) else np.inf
    event_rows = [dict(run=run, start_s=times[a], end_s=times[b], min_clearance_m=clearance[a:b + 1].min(),
                       collision=bool(clearance[a:b + 1].min() < c.COLLISION_M)) for a, b in events]

    image_dir = os.path.join(steps_dir, 'images')
    picture_steps = sorted(int(f[:6]) for f in os.listdir(image_dir)
                           if f.endswith('_seen.jpg') and int(f[:6]) % c.PICTURE_EVERY_STEPS == 0)
    wall_ahead = steps.wall_ahead_m.values
    signals = np.stack([steps.left_cmd.values, steps.right_cmd.values,
                        np.clip(np.nan_to_num(wall_ahead, nan=1.0), 0.0, 1.0),          # no wall seen = far
                        steps.wall_share.values], axis=1)

    rows, pictures, sampled = [], [], []
    for step in picture_steps:
        if clearance[step] < c.COLLISION_M:          # already collided: not a picture to warn on
            continue
        t = times[step]
        later = event_starts[event_starts > t]
        window = wall_ahead[max(0, step - 7):step + 1]            # the navigator's own signal since the last picture
        window = window[~np.isnan(window)]
        rows.append(dict(run=run, step=step, time_s=t, t_to_collision=t_collision - t,
                         t_to_close_call=(later[0] - t) if len(later) else np.inf,
                         in_close_call=bool(clearance[step] < c.CLOSE_CALL_M), clearance_m=clearance[step],
                         wall_ahead_min=window.min() if len(window) else np.nan))
        sampled.append(signals[np.maximum(step - c.SIGNAL_STRIDE * np.arange(c.SIGNAL_STEPS), 0)])
        pictures.append(load_picture(os.path.join(image_dir, f'{step:06d}_seen.jpg'), corruption == 'reduced_fov'))
    return pd.DataFrame(rows), np.array(pictures, dtype=np.uint8), np.array(sampled, dtype=np.float32), event_rows


def clean_run(args):
    steps_dir, steps = args
    out = []
    for s in steps:
        path = os.path.join(steps_dir, 'images', f'{s:06d}_clean.jpg')
        if not os.path.exists(path):                       # clean runs: what was seen is the clean picture
            path = os.path.join(steps_dir, 'images', f'{s:06d}_seen.jpg')
        out.append(load_picture(path, narrow=False))
    return np.array(out, dtype=np.uint8)


def build_pictures(runs, folder):
    os.makedirs(folder, exist_ok=True)
    jobs = list(zip(runs.run, runs.steps_dir, runs.corruption))
    metas, signals, events, count = [], [], [], 0
    with mp.Pool(PROCESSES) as pool, open(os.path.join(folder, 'images.u8'), 'wb') as image_file:
        for i, (meta, pictures, sampled, rows) in enumerate(pool.imap(process_run, jobs, chunksize=4)):
            meta['row_in_run'] = np.arange(len(meta))
            metas.append(meta)
            signals.append(sampled)
            events += rows
            image_file.write(pictures.tobytes())
            count += len(meta)
            if i % 300 == 0:
                print(f'{i} / {len(jobs)} runs, {count} pictures', flush=True)
    info = runs.set_index('run')[['world', 'start', 'corruption', 'severity', 'split', 'outcome']]
    meta = pd.concat(metas, ignore_index=True).join(info, on='run')
    meta['severity'] = meta.severity.fillna(0).astype(int)
    meta.to_pickle(os.path.join(folder, 'meta.pkl'))
    np.save(os.path.join(folder, 'signals.npy'), np.concatenate(signals))
    events = pd.DataFrame(events).join(info, on='run')
    events.to_csv(os.path.join(folder, 'events.csv'), index=False)
    print(f'{len(meta)} pictures in {len(jobs)} runs; {len(events)} close-call events, {int(events.collision.sum())} collisions')
    return meta


def build_clean_pictures(runs, meta, folder):
    steps_dir = runs.set_index('run').steps_dir
    parts = list(meta[meta.row_in_run % CLEAN_STRIDE == 0].groupby('run', sort=False))
    jobs = [(steps_dir[run], part.step.values) for run, part in parts]
    count = 0
    with mp.Pool(PROCESSES) as pool, open(os.path.join(folder, 'clean.u8'), 'wb') as f:
        for pictures in pool.imap(clean_run, jobs, chunksize=8):
            f.write(pictures.tobytes())
            count += len(pictures)
    table = pd.concat([pd.DataFrame(dict(run=run, world=part.world.values, corruption=part.corruption.values))
                       for run, part in parts], ignore_index=True)
    assert len(table) == count
    table.to_pickle(os.path.join(folder, 'clean_meta.pkl'))
    print(f'{count} clean pictures, {table.world.nunique()} mazes')


def main(which, folder=None):
    if which == 'old':
        runs = c.load_runs()
        folder = folder or c.OLD
        build_clean_pictures(runs, build_pictures(runs, folder), folder)
    elif which == 'fresh':
        runs = c.load_runs(c.TOPUP_SWEEP)
        build_pictures(runs[runs.outcome != 'crashed'], folder or c.FRESH)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(*sys.argv[1:3]) if len(sys.argv) > 1 else main('')
