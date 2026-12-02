"""Step 1: turn the 3,600 existing runs into one table of pictures (nothing is run in Webots).

For every saved picture (every 0.512 s) it stores
  * the robot's picture (_seen.jpg) at 64 x 48; reduced_fov pictures (narrow crop) are put in the middle
    of a black 128 x 96 canvas first, so that all pictures have the same shape,
  * the robot's own signals over the last ~1 s: left_cmd, right_cmd, wall_ahead_m, wall_share,
  * LABELS from the simulator truth: time until the collision, time until the next close call.
Also events.csv: every close-call event (start time, is it a collision?).

Run:  python eval/predictor_vs_ood/build_dataset.py        (a few minutes; writes cache/)
"""

import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pvo_common as pv                      # noqa: E402

cc = pv.cc
STEP_COLUMNS = ['step', 'sim_time_s', 'left_cmd', 'right_cmd', 'wall_share', 'wall_ahead_m', 'true_clearance_m']


def load_picture(path):
    """128 x 96 canvas (black outside the picture), then 2x smaller (box average) -> 64 x 48 x 3 uint8"""
    im = Image.open(path).convert('RGB')
    if im.size != (128, 96):
        canvas = Image.new('RGB', (128, 96))
        canvas.paste(im, ((128 - im.size[0]) // 2, 0))
        im = canvas
    return np.asarray(im.resize((pv.IMG_W, pv.IMG_H), Image.BOX))


def process_run(args):
    """One run -> (table of its pictures, picture array, signal array, list of events)"""
    run, steps_dir = args
    steps = pd.read_csv(os.path.join(steps_dir, 'steps.csv.gz'), usecols=STEP_COLUMNS)
    times = steps.sim_time_s.values
    clearance = steps.true_clearance_m.values

    # ---- events and labels (simulator truth, labels only) ----
    events = cc.close_call_events(times, clearance)
    event_starts = np.array([times[a] for a, _ in events])
    collided_at = np.where(clearance < cc.COLLISION_M)[0]
    t_collision = times[collided_at[0]] if len(collided_at) else np.inf
    ev_rows = [dict(run=run, start_s=times[a], end_s=times[b], min_clearance_m=clearance[a:b + 1].min(),
                    collision=bool(clearance[a:b + 1].min() < cc.COLLISION_M)) for a, b in events]

    image_dir = os.path.join(steps_dir, 'images')
    picture_steps = sorted(int(f[:6]) for f in os.listdir(image_dir) if f.endswith('_seen.jpg'))
    wall_ahead = steps.wall_ahead_m.values
    ahead_filled = np.clip(np.nan_to_num(wall_ahead, nan=1.0), 0.0, 1.0)     # no wall seen = far
    cols = np.stack([steps.left_cmd.values, steps.right_cmd.values, ahead_filled, steps.wall_share.values], axis=1)

    rows, pics, sigs = [], [], []
    for k, step in enumerate(picture_steps):
        if clearance[step] < cc.COLLISION_M:          # already collided: not a picture to warn on
            continue
        t = times[step]
        later = event_starts[event_starts > t]
        window = wall_ahead[max(0, step - 7):step + 1]            # navigator's own signal since the last picture
        window = window[~np.isnan(window)]
        idx = np.maximum(step - pv.SIGNAL_STRIDE * np.arange(pv.SIGNAL_STEPS), 0)
        rows.append(dict(run=run, step=step, time_s=t, t_to_collision=t_collision - t,
                         t_to_close_call=(later[0] - t) if len(later) else np.inf,
                         in_close_call=bool(clearance[step] < cc.CLOSE_CALL_M), clearance_m=clearance[step],
                         wall_ahead_min=window.min() if len(window) else np.nan))
        sigs.append(cols[idx])
        pics.append(load_picture(os.path.join(image_dir, f'{step:06d}_seen.jpg')))
    return pd.DataFrame(rows), np.array(pics, dtype=np.uint8), np.array(sigs, dtype=np.float32), ev_rows


def main():
    os.makedirs(pv.CACHE, exist_ok=True)
    runs = cc.load_runs()
    jobs = list(zip(runs.run, runs.steps_dir))
    info = runs.set_index('run')[['world', 'start', 'corruption', 'severity', 'split', 'outcome']]

    metas, signals, all_events, n_pictures = [], [], [], 0
    with mp.Pool(14) as pool, open(os.path.join(pv.CACHE, 'images.u8'), 'wb') as image_file:
        for i, (meta, pics, sigs, ev) in enumerate(pool.imap(process_run, jobs, chunksize=4)):
            meta['row_in_run'] = np.arange(len(meta))
            metas.append(meta)
            signals.append(sigs)
            all_events += ev
            image_file.write(pics.tobytes())
            n_pictures += len(meta)
            if i % 300 == 0:
                print(f'{i} / {len(jobs)} runs, {n_pictures} pictures', flush=True)

    meta = pd.concat(metas, ignore_index=True)
    meta = meta.join(info, on='run')
    meta['severity'] = meta.severity.fillna(0).astype(int)
    meta.to_pickle(os.path.join(pv.CACHE, 'meta.pkl'))
    np.save(os.path.join(pv.CACHE, 'signals.npy'), np.concatenate(signals))
    events = pd.DataFrame(all_events).join(info, on='run')
    events.to_csv(os.path.join(pv.CACHE, 'events.csv'), index=False)
    print(f'{len(meta)} pictures in {len(jobs)} runs; {len(events)} close-call events, {int(events.collision.sum())} collisions')


if __name__ == '__main__':
    main()
