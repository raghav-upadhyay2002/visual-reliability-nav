"""Step 2: train every method on the maze folds and save the scores of the validation and test fold.

  python eval/predictor_vs_ood/run_experiments.py main     # 5 maze folds: all methods, labels collision / close call, H = 1, 2, 3 s
  python eval/predictor_vs_ood/run_experiments.py loco     # unseen corruptions: 4 corruptions x 5 folds (needs 'main' first)
  python eval/predictor_vs_ood/run_experiments.py seeds    # the two predictors again with 2 other random seeds (needs 'main' first)

Scores go to cache/scores/<setting>__<method>__fold<k>.npz (existing files are skipped, so it can be restarted).
Training log (validation AUC etc.): cache/training_log.csv
Fold k = test on maze group k, validate on group k+1, train on the other 3 groups.
"""

import os
import sys
import time

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pvo_common as pv                      # noqa: E402
import train_lib as tl                       # noqa: E402

SCORES = os.path.join(pv.CACHE, 'scores')
LOG = os.path.join(pv.CACHE, 'training_log.csv')
HORIZONS = [1, 2, 3]
MAIN_H = 2
AE_EPOCHS, VIB_EPOCHS = 60, 80


def score_path(setting, method, fold):
    return os.path.join(SCORES, f'{setting}__{method}__fold{fold}.npz')


def save_scores(setting, method, fold, val_score, test_score):
    np.savez_compressed(score_path(setting, method, fold), val=val_score.astype(np.float32), test=test_score.astype(np.float32))


def log_row(**row):
    pd.DataFrame([row]).to_csv(LOG, mode='a', header=not os.path.exists(LOG), index=False)


def robot_rule_scores(data, idx):
    """'blocked' rule: the navigator's own wall-ahead signal (smallest value since the last picture): near wall = high score."""
    ahead = data.meta.wall_ahead_min.values[idx]
    return np.clip((0.5 - np.nan_to_num(ahead, nan=0.5)) / 0.5, 0, 1)


def run_fold_main(data, fold):
    fc = tl.FoldCache(data, fold)
    val, test = fc.parts['val'], fc.parts['test']
    rng = np.random.default_rng(100 + fold)
    # --- methods without training ---
    save_scores('main', 'random', fold, rng.random(len(fc.val_idx)), rng.random(len(fc.test_idx)))
    save_scores('main', 'blocked', fold, robot_rule_scores(data, fc.val_idx), robot_rule_scores(data, fc.test_idx))
    # --- OOD: trained only on clean runs of the 3 training groups ---
    meta = data.meta
    clean_idx = fc.train_all_idx[meta.corruption.values[fc.train_all_idx] == 'clean']
    clean_images = torch.from_numpy(np.ascontiguousarray(data.images[clean_idx])).to(tl.DEVICE)
    for kind, epochs in [('vib', VIB_EPOCHS), ('ae', AE_EPOCHS)]:
        path = score_path('main', f'ood_{kind}', fold)
        if os.path.exists(path):
            continue
        t0 = time.time()
        model = tl.train_ood(kind, clean_images, epochs)
        save_scores('main', f'ood_{kind}', fold, tl.score_images(model, val), tl.score_images(model, test))
        print(f'fold {fold} ood_{kind}: {len(clean_idx)} clean pictures, {time.time() - t0:.0f} s', flush=True)
    # --- ours: picture only / picture + robot signals, label collision / close call, horizon 1, 2, 3 ---
    for use_signals, model_name in [(False, 'pic'), (True, 'sig')]:
        for kind, kind_name in [('collision', 'coll'), ('close_call', 'cc')]:
            for horizon in HORIZONS:
                method = f'{model_name}_{kind_name}_H{horizon}'
                if os.path.exists(score_path('main', method, fold)):
                    continue
                t0 = time.time()
                val_score, test_score, val_auc, epoch = tl.train_predictor(fc, kind, horizon, use_signals)
                save_scores('main', method, fold, val_score, test_score)
                y_coll = val['t_coll'] <= horizon                       # validation AUC for COLLISIONS, whatever the label
                log_row(setting='main', method=method, fold=fold, horizon=horizon, own_label_val_auc=val_auc, best_epoch=epoch,
                        val_auc_collision=tl.auc(val_score, y_coll), val_pictures=len(val_score), val_positive_pictures=int(y_coll.sum()))
                print(f'fold {fold} {method}: val AUC (own label) {val_auc:.3f}, collision {tl.auc(val_score, y_coll):.3f}, '
                      f'epoch {epoch}, {time.time() - t0:.0f} s', flush=True)
    fc.free()


def chosen_kinds():
    """For each of the two predictors: the label (collision or close call) with the better validation AUC for COLLISIONS
    (mean over the 5 folds, H = 2 s)."""
    log = pd.read_csv(LOG)
    log = log[(log.setting == 'main') & (log.horizon == MAIN_H)]
    log['model'] = log.method.str.split('_').str[0]
    log['kind'] = log.method.str.split('_').str[1]
    mean = log.groupby(['model', 'kind']).val_auc_collision.mean().unstack()
    print('validation AUC for collisions (H = 2 s), mean over folds:\n', mean.round(3))
    return {m: ('collision' if mean.loc[m, 'coll'] >= mean.loc[m, 'cc'] else 'close_call') for m in mean.index}


def run_loco(data, fold, chosen):
    fc = tl.FoldCache(data, fold)
    for corruption in pv.DANGER_CORRUPTIONS:
        for use_signals, model_name in [(False, 'pic'), (True, 'sig')]:
            setting = f'loco_{corruption}'
            method = f'{model_name}_{"coll" if chosen[model_name] == "collision" else "cc"}_H{MAIN_H}'
            if os.path.exists(score_path(setting, method, fold)):
                continue
            t0 = time.time()
            val_score, test_score, val_auc, epoch = tl.train_predictor(fc, chosen[model_name], MAIN_H, use_signals,
                                                                       exclude_corruption=corruption)
            save_scores(setting, method, fold, val_score, test_score)
            log_row(setting=setting, method=method, fold=fold, horizon=MAIN_H, own_label_val_auc=val_auc, best_epoch=epoch)
            print(f'fold {fold} {setting} {method}: val AUC {val_auc:.3f}, epoch {epoch}, {time.time() - t0:.0f} s', flush=True)
    fc.free()


def run_seeds(data, fold, chosen):
    """Same two predictors (H = 2 s, the chosen label) trained again with other random seeds: how much do the results move?"""
    fc = tl.FoldCache(data, fold)
    for seed in (1, 2):
        for use_signals, model_name in [(False, 'pic'), (True, 'sig')]:
            method = f'{model_name}_{"coll" if chosen[model_name] == "collision" else "cc"}_H{MAIN_H}'
            if os.path.exists(score_path(f'seed{seed}', method, fold)):
                continue
            val_score, test_score, val_auc, epoch = tl.train_predictor(fc, chosen[model_name], MAIN_H, use_signals, seed=seed)
            save_scores(f'seed{seed}', method, fold, val_score, test_score)
            print(f'fold {fold} seed {seed} {method}: val AUC {val_auc:.3f}', flush=True)
    fc.free()


def main():
    os.makedirs(SCORES, exist_ok=True)
    data = pv.Data()
    which = sys.argv[1] if len(sys.argv) > 1 else 'main'
    if which == 'main':
        for fold in range(5):
            run_fold_main(data, fold)
    elif which == 'seeds':
        chosen = chosen_kinds()
        for fold in range(5):
            run_seeds(data, fold, chosen)
    elif which == 'loco':
        chosen = chosen_kinds()
        print('labels chosen by validation:', chosen)
        for fold in range(5):
            run_loco(data, fold, chosen)


if __name__ == '__main__':
    main()
