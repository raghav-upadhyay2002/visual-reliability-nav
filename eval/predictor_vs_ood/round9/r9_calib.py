"""Round 9: scores of every candidate method on the 225 train/val corner-start runs WITHOUT warnings of round 8 (calib_run.py), from
the logged pictures and step signals, exactly as the monitor sees them. These runs (train/val mazes only) are where the closed-loop
thresholds are chosen.  python eval/predictor_vs_ood/round9/r9_calib.py -> cache/calib_scores.pkl

Each run: DataFrame per picture (every 8th step): step, time_s, state, clearance (truth, only to count near-wall time), t_collision
(truth), and the RAW score of each method (oriented, higher = more danger).
"""

import os
import sys

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r9_common as r9                                   # noqa: E402
import r9_features as rf                                 # noqa: E402

r8, ct = r9.r8, r9.ct
dg = r8.dg
import calib_run as cr                                   # noqa: E402  (round 8; puts its folder on the path)
FILE = os.path.join(r9.HERE, 'cache', 'calib_scores.pkl')
MODELS = os.path.join(r9.HERE, 'models')


def run_inputs(folder, corruption):
    """pictures (N x 48 x 64 x 3 uint8), signals (N x 8 x 4), steps at the pictures, as dg.offline_scores builds them"""
    steps = pd.read_csv(os.path.join(folder, 'steps.csv.gz'))
    ahead = np.clip(np.nan_to_num(steps.wall_ahead_m.values.astype(float), nan=1.0), 0, 1)
    cols = np.stack([steps.left_cmd.values, steps.right_cmd.values, ahead, steps.wall_share.values], axis=1).astype(np.float32)
    at = np.array([s for s in np.arange(0, len(steps), 8) if os.path.exists(os.path.join(folder, 'images', f'{s:06d}_seen.jpg'))])
    load = dg.b2.stretch if corruption == 'reduced_fov' else dg.bd.load_picture
    pics = np.array([load(os.path.join(folder, 'images', f'{s:06d}_seen.jpg')) for s in at])
    signals = cols[np.maximum(at[:, None] - 2 * np.arange(8)[None, :], 0)]
    return steps, at, pics, signals


def raw_scores(fold, pics, signals, row_in_run, params, models):
    out = {}
    x = dg.nets.to_float(torch.from_numpy(pics))
    s = dg.nets.prepare_signals(torch.from_numpy(signals))
    with torch.no_grad():
        out['ours_sig'] = torch.sigmoid(models['sig'][fold](x, s)).numpy()
        out['ours_pic'] = torch.sigmoid(models['pic'][fold](x, None)).numpy()
    p = params[str(fold)]
    share = signals[:, 0, 3].astype(np.float64)
    feats = dict(brightness=rf.brightness_of(pics), blur=rf.blur_of(pics), wall_share=share, wall_rise=rf.rise_of(share, row_in_run))
    for name, v in feats.items():
        out[name] = p[name] * v
    q = p['lr']
    out['lr'] = ((signals.reshape(len(signals), -1) - np.array(q['mean'])) / np.array(q['std'])) @ np.array(q['coef']) + q['intercept']
    return out


def load_models():
    models = {'sig': {}, 'pic': {}}
    for fold in range(5):
        for key, use in (('sig', True), ('pic', False)):
            m = dg.nets.PictureNet(use)
            m.load_state_dict(torch.load(os.path.join(MODELS, f'fixed__{key}_cc_H3_s0__fold{fold}.pt'), map_location='cpu'))
            models[key][fold] = m.eval()
    return models


def main():
    import json
    import r9_eval as ev
    import r9_methods as mt
    data = ev.Data()
    params = mt.get_params(data, mt.features(data))
    models = load_models()
    out = []
    for corruption in r8.cl.DANGER:
        runs = pd.read_csv(os.path.join(cr.folder_of(corruption), 'runs_scored.csv'))
        for r in runs.itertuples():
            folder = cr.run_folder(corruption, r.world, r.start)
            steps, at, pics, signals = run_inputs(folder, corruption)
            fold = r8.FOLD_OF[r.world]
            raw = raw_scores(fold, pics, signals, np.arange(len(at)), params, models)
            hit = steps.sim_time_s.values[steps.true_clearance_m.values < 0.04]
            p = pd.DataFrame(dict(step=at, time_s=steps.sim_time_s.values[at], state=steps.state.values[at], clearance=steps.true_clearance_m.values[at],
                                  t_collision=hit[0] if len(hit) else np.inf, **raw))
            out.append(dict(corruption=corruption, world=r.world, start=r.start, p=p))
        print(corruption, len(runs), flush=True)
    pd.to_pickle(out, FILE)


if __name__ == '__main__':
    main()
