"""Round 2, step 2: train everything with 5 seeds and save the scores of the validation and test fold.

  python eval/predictor_vs_ood/round2/run_round2.py main    # 5 folds x 5 seeds: OOD-KL, OOD-AE, ours (2), random; also blocked and corruption-only
  python eval/predictor_vs_ood/round2/run_round2.py loco    # unseen corruptions: 4 corruptions x 5 folds x 5 seeds x 2 predictors

Scores: cache/scores/<setting>__<method>_s<seed>__fold<k>.npz  (existing files are skipped). Training log: cache/training_log.csv
Fold k = test on maze group k, validate on group k+1, train on the other 3 (as in round 1).
Labels as in round 1 (chosen there by validation): picture-only -> close call within 2 s, picture+signals -> collision within 2 s.
"""

import os
import sys
import time

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_common as r2                       # noqa: E402

pv = r2.pv
sys.path.insert(0, r2.PARENT)
import models as nets                        # noqa: E402
import run_experiments as rx                 # noqa: E402  (round 1: chosen_kinds)
import train_lib as tl                       # noqa: E402

OOD_EPOCHS = 12


def score_path(setting, method, fold):
    return os.path.join(r2.SCORES2, f'{setting}__{method}__fold{fold}.npz')


def save_scores(setting, method, fold, val, test):
    np.savez_compressed(score_path(setting, method, fold), val=val.astype(np.float32), test=test.astype(np.float32))


def log_row(**row):
    pd.DataFrame([row]).to_csv(r2.LOG2, mode='a', header=not os.path.exists(r2.LOG2), index=False)


@torch.no_grad()
def ood_metrics(model, kind, images_u8):
    """mean OOD score on clean pictures; for the VIB also the mean reconstruction loss (nats per picture)"""
    model.eval()
    scores, recon = [], []
    for i in range(0, len(images_u8), 4096):
        x = nets.to_float(images_u8[i:i + 4096])
        scores.append(model.score(x).cpu())
        if kind == 'vib':
            mu = model.encoder(x).chunk(2, dim=1)[0]
            recon.append(F.binary_cross_entropy_with_logits(model.decoder(mu), x, reduction='none').sum(dim=(1, 2, 3)).cpu())
    return torch.cat(scores).mean().item(), (torch.cat(recon).mean().item() if recon else float('nan'))


def corruption_only_scores(meta, train_idx, idx):
    """oracle baseline: every picture of a run gets the collision rate of that run's (corruption, severity) in the TRAINING mazes"""
    tr = meta.iloc[train_idx]
    collided = tr.groupby('run').agg(c=('t_to_collision', lambda s: bool(np.isfinite(s).any())),
                                     corruption=('corruption', 'first'), severity=('severity', 'first'))
    rate = collided.groupby(['corruption', 'severity']).c.mean()
    part = meta.iloc[idx]
    return np.array([rate.get((c, s), 0.0) for c, s in zip(part.corruption.values, part.severity.values)])


def run_fold_main(data, fold, chosen):
    fc = tl.FoldCache(data, fold)
    meta = data.meta
    val, test = fc.parts['val'], fc.parts['test']
    # blocked rule and corruption-only: no training
    if not os.path.exists(score_path('main', 'blocked_s0', fold)):
        save_scores('main', 'blocked_s0', fold, rx.robot_rule_scores(data, fc.val_idx), rx.robot_rule_scores(data, fc.test_idx))
        save_scores('main', 'corr_only_s0', fold, corruption_only_scores(meta, fc.train_all_idx, fc.val_idx),
                    corruption_only_scores(meta, fc.train_all_idx, fc.test_idx))
    # clean pictures of the 3 training mazes groups (about 50,000) and of the validation group (for the training check)
    clean_images, table = data.clean_set()
    rng = np.random.default_rng(fold)
    train_rows = np.where(~table.fold.isin([fold, fc.val_fold]))[0]
    train_rows = np.sort(rng.choice(train_rows, size=min(r2.CLEAN_TRAIN_MAX, len(train_rows)), replace=False))
    val_rows = np.where(table.fold == fc.val_fold)[0]
    val_rows = np.sort(rng.choice(val_rows, size=min(10000, len(val_rows)), replace=False))
    clean_train = torch.from_numpy(np.ascontiguousarray(clean_images[train_rows])).to(tl.DEVICE)
    clean_val = torch.from_numpy(np.ascontiguousarray(clean_images[val_rows])).to(tl.DEVICE)
    for seed in r2.SEEDS:
        rng = np.random.default_rng(1000 * seed + fold)
        if not os.path.exists(score_path('main', f'random_s{seed}', fold)):
            save_scores('main', f'random_s{seed}', fold, rng.random(len(fc.val_idx)), rng.random(len(fc.test_idx)))
        for kind in ['vib', 'ae']:
            if os.path.exists(score_path('main', f'ood_{kind}_s{seed}', fold)):
                continue
            t0 = time.time()
            before = ood_metrics((nets.VIB() if kind == 'vib' else nets.AutoEncoder()).to(tl.DEVICE), kind, clean_val)
            model = tl.train_ood(kind, clean_train, OOD_EPOCHS, seed=seed)
            after_val, recon_val = ood_metrics(model, kind, clean_val)
            after_train, recon_train = ood_metrics(model, kind, clean_train[:10000])
            save_scores('main', f'ood_{kind}_s{seed}', fold, tl.score_images(model, val), tl.score_images(model, test))
            log_row(setting='main', method=f'ood_{kind}', seed=seed, fold=fold, train_pictures=len(train_rows), val_pictures=len(val_rows),
                    score_val_clean_untrained=before[0], score_val_clean=after_val, score_train_clean=after_train,
                    recon_val_clean=recon_val, recon_train_clean=recon_train, seconds=time.time() - t0)
            print(f'fold {fold} seed {seed} ood_{kind}: clean val score {before[0]:.4g} (untrained) -> {after_val:.4g} (train {after_train:.4g}), {time.time() - t0:.0f} s', flush=True)
        for use_signals, name in [(False, 'pic'), (True, 'sig')]:
            if os.path.exists(score_path('main', f'{name}_s{seed}', fold)):
                continue
            t0 = time.time()
            v, t, a, e = tl.train_predictor(fc, chosen[name], r2.HORIZON, use_signals, seed=seed)
            save_scores('main', f'{name}_s{seed}', fold, v, t)
            log_row(setting='main', method=name, seed=seed, fold=fold, own_label_val_auc=a, best_epoch=e, seconds=time.time() - t0)
            print(f'fold {fold} seed {seed} {name}: val AUC {a:.3f}, {time.time() - t0:.0f} s', flush=True)
    fc.free()


def run_fold_loco(data, fold, chosen):
    fc = tl.FoldCache(data, fold)
    for corruption in pv.DANGER_CORRUPTIONS:
        for seed in r2.SEEDS:
            for use_signals, name in [(False, 'pic'), (True, 'sig')]:
                setting = f'loco_{corruption}'
                if os.path.exists(score_path(setting, f'{name}_s{seed}', fold)):
                    continue
                t0 = time.time()
                v, t, a, e = tl.train_predictor(fc, chosen[name], r2.HORIZON, use_signals, exclude_corruption=corruption, seed=seed)
                save_scores(setting, f'{name}_s{seed}', fold, v, t)
                log_row(setting=setting, method=name, seed=seed, fold=fold, own_label_val_auc=a, best_epoch=e, seconds=time.time() - t0)
                print(f'fold {fold} {setting} seed {seed} {name}: val AUC {a:.3f}, {time.time() - t0:.0f} s', flush=True)
    fc.free()


def main():
    os.makedirs(r2.SCORES2, exist_ok=True)
    data = r2.Data2()
    chosen = rx.chosen_kinds()                      # from the round-1 training log: {'pic': 'close_call', 'sig': 'collision'}
    print('labels (chosen in round 1):', chosen, flush=True)
    which = sys.argv[1] if len(sys.argv) > 1 else 'main'
    for fold in range(5):
        (run_fold_main if which == 'main' else run_fold_loco)(data, fold, chosen)


if __name__ == '__main__':
    main()
