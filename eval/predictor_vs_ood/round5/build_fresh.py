"""Round 5, fresh test, step 1: the new (top-up) runs as a table of pictures, in the same format as the old data.

  python eval/predictor_vs_ood/round5/build_fresh.py        -> cache/fresh/ (meta.pkl, images.u8, signals.npy, events.csv)

Same as round-1 build_dataset.py + round-2 stretching of reduced_fov, but the new runs saved a picture every 0.25 s: only the
steps divisible by 8 are used, so the pictures are 0.512 s apart as in the old data. Simulator truth = labels only.
"""

import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r5_common as r5                       # noqa: E402

pv, cc = r5.pv, r5.pv.cc
sys.path.insert(0, r5.r2.PARENT)
import build_dataset as bd                   # noqa: E402  (load_picture)

sys.path.insert(0, os.path.join(r5.HERE, '..', 'round2'))
import build_round2_data as b2               # noqa: E402  (stretch)

FRESH = os.path.join(r5.CACHE5, 'fresh')


def process_run(args):
    run, steps_dir, corruption = args
    steps = pd.read_csv(os.path.join(steps_dir, 'steps.csv.gz'), usecols=bd.STEP_COLUMNS)
    times, clearance = steps.sim_time_s.values, steps.true_clearance_m.values
    events = cc.close_call_events(times, clearance)
    event_starts = np.array([times[a] for a, _ in events])
    collided_at = np.where(clearance < cc.COLLISION_M)[0]
    t_collision = times[collided_at[0]] if len(collided_at) else np.inf
    ev_rows = [dict(run=run, start_s=times[a], end_s=times[b], min_clearance_m=clearance[a:b + 1].min(),
                    collision=bool(clearance[a:b + 1].min() < cc.COLLISION_M)) for a, b in events]
    image_dir = os.path.join(steps_dir, 'images')
    picture_steps = sorted(int(f[:6]) for f in os.listdir(image_dir) if f.endswith('_seen.jpg') and int(f[:6]) % 8 == 0)
    wall_ahead = steps.wall_ahead_m.values
    cols = np.stack([steps.left_cmd.values, steps.right_cmd.values, np.clip(np.nan_to_num(wall_ahead, nan=1.0), 0.0, 1.0),
                     steps.wall_share.values], axis=1)
    rows, pics, sigs = [], [], []
    for step in picture_steps:
        if clearance[step] < cc.COLLISION_M:
            continue
        t = times[step]
        later = event_starts[event_starts > t]
        window = wall_ahead[max(0, step - 7):step + 1]
        window = window[~np.isnan(window)]
        idx = np.maximum(step - pv.SIGNAL_STRIDE * np.arange(pv.SIGNAL_STEPS), 0)
        rows.append(dict(run=run, step=step, time_s=t, t_to_collision=t_collision - t,
                         t_to_close_call=(later[0] - t) if len(later) else np.inf,
                         in_close_call=bool(clearance[step] < cc.CLOSE_CALL_M), clearance_m=clearance[step],
                         wall_ahead_min=window.min() if len(window) else np.nan))
        sigs.append(cols[idx])
        path = os.path.join(image_dir, f'{step:06d}_seen.jpg')
        pics.append(b2.stretch(path) if corruption == 'reduced_fov' else bd.load_picture(path))
    return pd.DataFrame(rows), np.array(pics, dtype=np.uint8), np.array(sigs, dtype=np.float32), ev_rows


def main():
    os.makedirs(FRESH, exist_ok=True)
    fold_of = pv.make_folds()                                       # (from the old sweeps)
    os.environ['CC_SWEEP_DIRS'] = r5.TOPUP
    runs = cc.load_runs()
    runs = runs[runs.outcome != 'crashed']
    info = runs.set_index('run')[['world', 'start', 'corruption', 'severity', 'split', 'outcome']]
    jobs = list(zip(runs.run, runs.steps_dir, runs.corruption))
    metas, signals, all_events, n = [], [], [], 0
    with mp.Pool(6) as pool, open(os.path.join(FRESH, 'images.u8'), 'wb') as image_file:
        for i, (meta, pics, sigs, ev) in enumerate(pool.imap(process_run, jobs, chunksize=4)):
            meta['row_in_run'] = np.arange(len(meta))
            metas.append(meta)
            signals.append(sigs)
            all_events += ev
            image_file.write(pics.tobytes())
            n += len(meta)
            if i % 200 == 0:
                print(f'{i} / {len(jobs)} runs, {n} pictures', flush=True)
    meta = pd.concat(metas, ignore_index=True).join(info, on='run')
    meta['severity'] = meta.severity.astype(int)
    meta['fold'] = meta.world.map(fold_of)
    meta.to_pickle(os.path.join(FRESH, 'meta.pkl'))
    np.save(os.path.join(FRESH, 'signals.npy'), np.concatenate(signals))
    events = pd.DataFrame(all_events).join(info, on='run')
    events['fold'] = events.world.map(fold_of)
    events.to_csv(os.path.join(FRESH, 'events.csv'), index=False)
    print(f'{len(meta)} pictures in {len(jobs)} runs; {len(events)} close-call events, {int(events.collision.sum())} collisions')
    print(events.groupby('corruption').agg(events=('run', 'size'), collisions=('collision', 'sum')))


if __name__ == '__main__':
    main()
