"""Round-2 data (nothing is run in Webots).

 1. cache/images.u8: a copy of the round-1 pictures where the reduced_fov rows are re-made: the narrow strip the robot
    sees is STRETCHED to 64 x 48 (no black borders).
 2. cache/clean.u8 + clean_meta.pkl: clean pictures for the OOD models: for every run, every 6th picture, the saved
    NNNNNN_clean.jpg (the frame before corruption); in the clean runs the picture itself (it has no _clean.jpg).

Run:  python eval/predictor_vs_ood/round2/build_round2_data.py      (about 15 minutes)
"""

import multiprocessing as mp
import os
import shutil
import sys

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_common as r2                       # noqa: E402

pv = r2.pv


def stretch(path):
    """picture of any width -> 64 x 48 by stretching (reduced_fov strips are 8-96 px wide, 96 px high)"""
    return np.asarray(Image.open(path).convert('RGB').resize((pv.IMG_W, pv.IMG_H), Image.BILINEAR))


def reduced_fov_run(args):
    run, steps_dir, steps = args
    return run, np.array([stretch(os.path.join(steps_dir, 'images', f'{s:06d}_seen.jpg')) for s in steps], dtype=np.uint8)


def clean_run(args):
    run, steps_dir, steps = args
    out = []
    for s in steps:
        path = os.path.join(steps_dir, 'images', f'{s:06d}_clean.jpg')
        if not os.path.exists(path):                       # clean runs: seen == clean
            path = os.path.join(steps_dir, 'images', f'{s:06d}_seen.jpg')
        out.append(np.asarray(Image.open(path).convert('RGB').resize((pv.IMG_W, pv.IMG_H), Image.BOX)))
    return run, np.array(out, dtype=np.uint8)


def main():
    os.makedirs(r2.CACHE2, exist_ok=True)
    data = pv.Data()
    meta = data.meta
    runs = pv.cc.load_runs().set_index('run')
    n = len(meta)

    # ---- 1. pictures with stretched reduced_fov ----
    target = os.path.join(r2.CACHE2, 'images.u8')
    if not os.path.exists(target):
        print('copying the round-1 pictures ...', flush=True)
        shutil.copyfile(os.path.join(pv.CACHE, 'images.u8'), target)
    images = np.memmap(target, dtype=np.uint8, mode='r+', shape=(n, pv.IMG_H, pv.IMG_W, 3))
    rf = meta[meta.corruption == 'reduced_fov']
    jobs = []
    for run, part in rf.groupby('run', sort=False):
        jobs.append((run, runs.loc[run, 'steps_dir'], part.step.values))
    first_row = rf.reset_index().groupby('run', sort=False)['index'].first()
    with mp.Pool(14) as pool:
        for i, (run, pics) in enumerate(pool.imap(reduced_fov_run, jobs, chunksize=4)):
            start = int(first_row[run])
            assert (meta.run.values[start:start + len(pics)] == run).all()
            images[start:start + len(pics)] = pics
            if i % 100 == 0:
                print(f'reduced_fov {i} / {len(jobs)}', flush=True)
    images.flush()

    # ---- 2. clean pictures ----
    sel = meta[meta.row_in_run % r2.CLEAN_STRIDE == 0]
    jobs = [(run, runs.loc[run, 'steps_dir'], part.step.values) for run, part in sel.groupby('run', sort=False)]
    count = 0
    with mp.Pool(14) as pool, open(os.path.join(r2.CACHE2, 'clean.u8'), 'wb') as f:
        for i, (run, pics) in enumerate(pool.imap(clean_run, jobs, chunksize=8)):
            f.write(pics.tobytes())
            count += len(pics)
            if i % 400 == 0:
                print(f'clean {i} / {len(jobs)}  {count} pictures', flush=True)
    rows = [pd.DataFrame(dict(run=run, world=part.world.values, corruption=part.corruption.values))
            for run, part in sel.groupby('run', sort=False)]          # same order as the jobs
    table = pd.concat(rows, ignore_index=True)
    assert len(table) == count
    table.to_pickle(os.path.join(r2.CACHE2, 'clean_meta.pkl'))
    print(f'{count} clean pictures, {table.world.nunique()} mazes')


if __name__ == '__main__':
    main()
