"""Round 5 check: the monitor's online scores (monitor.csv) against an offline recomputation from the logged picture and
step signals of the same run, with the same model (the way the fresh test scores pictures).
   python check_monitor_online.py <steps_dir of one run> <method: sig_cc_H3 | ood_vib> <fold>"""
import os, sys
import numpy as np, pandas as pd, torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import models as nets
import build_dataset as bd
steps_dir, name, fold = sys.argv[1], sys.argv[2], int(sys.argv[3])
mon = pd.read_csv(os.path.join(steps_dir, 'monitor.csv'))
steps = pd.read_csv(os.path.join(steps_dir, 'steps.csv.gz'))
model = nets.VIB() if name == 'ood_vib' else nets.PictureNet(name.startswith('sig'))
model.load_state_dict(torch.load(os.path.join(HERE, 'models', f'main__{name}_s0__fold{fold}.pt'), map_location='cpu')); model.eval()
ahead = np.clip(np.nan_to_num(steps.wall_ahead_m.values, nan=1.0), 0, 1)
cols = np.stack([steps.left_cmd.values, steps.right_cmd.values, ahead, steps.wall_share.values], axis=1).astype(np.float32)
off = []
for step in mon.step.values:
    pic = torch.from_numpy(bd.load_picture(os.path.join(steps_dir, 'images', f'{step:06d}_seen.jpg'))[None])
    x = nets.to_float(pic)
    with torch.no_grad():
        if name == 'ood_vib':
            off.append(float(model.score(x)[0]))
        else:
            idx = np.maximum(step - 2 * np.arange(8), 0)
            off.append(float(torch.sigmoid(model(x, nets.prepare_signals(torch.tensor(cols[idx][None]))))[0]))
off = np.array(off); on = mon.score.values
print(f'{len(on)} pictures; online vs offline: max abs difference {np.abs(on-off).max():.4f}, mean abs {np.abs(on-off).mean():.4f}, '
      f'correlation {np.corrcoef(on,off)[0,1]:.4f}; score range {on.min():.3f}..{on.max():.3f}')
for i in [0, len(on)//3, 2*len(on)//3, len(on)-1]:
    print(mon.step.values[i], round(on[i], 4), round(off[i], 4))
