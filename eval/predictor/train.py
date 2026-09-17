"""Trains and evaluates the early-collision-warning predictor.

Pipeline: build (or load a cached) per-row sample table -> split by maze
layout (train/val/held_out, see splits.py) -> fit two ML candidates on
train -> for every candidate (2 ML + 2 rule baselines), pick a decision
threshold per target catch-rate on val, report AUROC/AUPRC and lead-time/
false-alarm stats on the held-out mazes -> save everything to
eval/predictor/artifacts/<run-tag>/ so these numbers survive and are
reproducible without retraining (metrics.json, per-row predictions, plots).

Question 4's collision-within-3s task is scoped to trials that end in a
real collision; success/timeout trials contribute negative-only rows to the
false-alarm accounting, per labels.collision_within_horizon_labels.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from baselines import RULE_BASELINES  # noqa: E402
from dataset import DEFAULT_HORIZON_S, DEFAULT_RUN_NAME, FEATURE_COLUMNS, build_dataset  # noqa: E402

TARGET_CATCH_RATES = (0.5, 0.8)
LABEL_COL = "y_collision_within_h"


def load_or_build_dataset(horizon_s, run_name, cache_path):
    if cache_path is not None and cache_path.exists():
        print(f"Loading cached dataset from {cache_path} ...")
        return pd.read_csv(cache_path, compression="infer")
    print("No cache found, building dataset from raw trial CSVs (this reads every row of "
          "every trial -- can take a few minutes)...")
    t0 = time.time()
    df = build_dataset(horizon_s=horizon_s, run_name=run_name)
    print(f"Built {len(df)} rows from {df['trial_id'].nunique()} trials in {time.time() - t0:.1f}s.")
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(cache_path, index=False, compression="infer")
        print(f"Cached to {cache_path}")
    return df


def print_class_balance(df):
    print("Rows and positive rate (y_collision_within_h) per split:")
    summary = df.groupby("split").agg(
        n_rows=("split", "size"),
        n_trials=("trial_id", "nunique"),
        positive_rate=(LABEL_COL, "mean"),
    )
    print(summary)


def fit_logistic_regression(train_df):
    pipe = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(class_weight="balanced", max_iter=2000, random_state=0)),
    ])
    pipe.fit(train_df[FEATURE_COLUMNS], train_df[LABEL_COL])
    return pipe


def fit_hist_gradient_boosting(train_df):
    clf = HistGradientBoostingClassifier(class_weight="balanced", random_state=0)
    clf.fit(train_df[FEATURE_COLUMNS], train_df[LABEL_COL])
    return clf


def threshold_for_target_recall(y_true, scores, target_recall):
    """Highest-precision (strictest) threshold on (y_true, scores) whose
    recall (= true positive rate) is still >= target_recall. Fit on
    validation only; applied unchanged to the held-out set."""
    fpr, tpr, thresholds = roc_curve(y_true, scores)
    reachable = np.flatnonzero(tpr >= target_recall)
    idx = reachable[0] if len(reachable) else len(thresholds) - 1
    return float(thresholds[idx]), float(tpr[idx])


def lead_time_and_false_alarms(df, predicted, label_col=LABEL_COL):
    """(a) Per collided trial: seconds of advance warning before the actual
    collision, from the first row where the model both (i) predicted risk
    and (ii) was inside the true 3s warning window. Trials with no such row
    are 'not caught' and excluded from the lead-time list (but counted in
    n_collided_trials_total).
    (b) False alarms counted as distinct alert EVENTS, not frames: a 0->1
    transition in `predicted` (or predicted==1 on a trial's first row)
    starting on a row where the true label is 0. Matches RESULTS.md's
    documented methodology ("an alarm turning on counts once, not once per
    frame it stays on"), fixing the recovered pre-refactor code's raw
    per-frame false-positive count.
    """
    df = df.copy()
    df["predicted"] = predicted

    lead_times = []
    n_collided_trials_total = 0
    n_trials_caught = 0
    collided = df[df["outcome"] == "collided"]
    for trial_id, trial_df in collided.groupby("trial_id"):
        n_collided_trials_total += 1
        trial_df = trial_df.sort_values("sim_time_s")
        t_collision = trial_df["sim_time_s"].max()
        true_positives = trial_df[(trial_df["predicted"] == 1) & (trial_df[label_col] == 1)]
        if len(true_positives) == 0:
            continue
        n_trials_caught += 1
        lead_times.append(t_collision - true_positives["sim_time_s"].min())

    n_false_alert_events = 0
    total_hours = 0.0
    for trial_id, trial_df in df.groupby("trial_id"):
        trial_df = trial_df.sort_values("sim_time_s")
        pred = trial_df["predicted"].to_numpy()
        label = trial_df[label_col].to_numpy()
        prev = np.concatenate(([0], pred[:-1]))
        onsets = (pred == 1) & (prev == 0)
        n_false_alert_events += int((onsets & (label == 0)).sum())
        total_hours += trial_df["sim_time_s"].max() / 3600.0

    negatives = df[df[label_col] == 0]
    false_positive_rate_frames = float((negatives["predicted"] == 1).mean()) if len(negatives) else float("nan")
    false_alarms_per_trial_hour = n_false_alert_events / total_hours if total_hours > 0 else float("nan")

    return {
        "median_lead_time_s": float(np.median(lead_times)) if lead_times else None,
        "n_trials_caught": n_trials_caught,
        "n_collided_trials_total": n_collided_trials_total,
        "n_false_alert_events": n_false_alert_events,
        "false_alarms_per_trial_hour": float(false_alarms_per_trial_hour),
        "false_positive_rate_frames": false_positive_rate_frames,
    }


def evaluate_candidate(name, val_df, val_score, held_out_df, held_out_score, target_catch_rates=TARGET_CATCH_RATES):
    val_y = val_df[LABEL_COL].to_numpy()
    held_out_y = held_out_df[LABEL_COL].to_numpy()

    val_auroc = roc_auc_score(val_y, val_score)
    val_auprc = average_precision_score(val_y, val_score)
    held_out_auroc = roc_auc_score(held_out_y, held_out_score)
    held_out_auprc = average_precision_score(held_out_y, held_out_score)

    print(f"  {name:18s} val_AUROC={val_auroc:.3f}  val_AUPRC={val_auprc:.3f}  "
          f"test_AUROC={held_out_auroc:.3f}  test_AUPRC={held_out_auprc:.3f}")

    per_threshold = []
    for target in target_catch_rates:
        threshold, val_recall_at_threshold = threshold_for_target_recall(val_y, val_score, target)
        predicted = (held_out_score >= threshold).astype(int)
        held_out_positive_mask = held_out_y == 1
        actual_recall = float(predicted[held_out_positive_mask].mean()) if held_out_positive_mask.any() else float("nan")
        lead_stats = lead_time_and_false_alarms(held_out_df, predicted)
        row = {
            "target_catch_rate": target,
            "threshold": threshold,
            "val_recall_at_threshold": val_recall_at_threshold,
            "held_out_actual_frames_caught": actual_recall,
            **lead_stats,
        }
        per_threshold.append(row)
        caught = lead_stats["n_trials_caught"]
        total = lead_stats["n_collided_trials_total"]
        print(f"    target={target:.0%}  threshold={threshold:.4f}  "
              f"actual_frames_caught={actual_recall:.1%}  "
              f"crashes_given_some_warning={caught}/{total} ({caught / total:.1%})  "
              f"median_lead_time_s={lead_stats['median_lead_time_s']}  "
              f"false_alarms/trial-hr={lead_stats['false_alarms_per_trial_hour']:.1f}")

    return {
        "candidate": name,
        "val_auroc": val_auroc,
        "val_auprc": val_auprc,
        "held_out_auroc": held_out_auroc,
        "held_out_auprc": held_out_auprc,
        "thresholds": per_threshold,
    }


def plot_roc_pr(candidates_scores, held_out_df, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    y = held_out_df[LABEL_COL].to_numpy()
    fig, (ax_roc, ax_pr) = plt.subplots(1, 2, figsize=(11, 5))
    for name, score in candidates_scores.items():
        fpr, tpr, _ = roc_curve(y, score)
        ax_roc.plot(fpr, tpr, label=name)
        precision, recall, _ = precision_recall_curve(y, score)
        ax_pr.plot(recall, precision, label=name)
    ax_roc.plot([0, 1], [0, 1], "k--", linewidth=0.8)
    ax_roc.set_xlabel("False positive rate")
    ax_roc.set_ylabel("True positive rate")
    ax_roc.set_title("ROC (held-out mazes)")
    ax_roc.legend(fontsize=8)
    ax_pr.set_xlabel("Recall")
    ax_pr.set_ylabel("Precision")
    ax_pr.set_title("Precision-recall (held-out mazes)")
    ax_pr.legend(fontsize=8)
    fig.tight_layout()
    out_path = out_dir / "roc_pr_held_out.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"Wrote {out_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--horizon-s", type=float, default=DEFAULT_HORIZON_S)
    parser.add_argument("--run-name", default=DEFAULT_RUN_NAME)
    parser.add_argument("--run-tag", default="v1",
                         help="subdirectory under eval/predictor/artifacts/ this run's outputs go in")
    parser.add_argument("--cache", type=Path, default=None,
                         help="dataset cache path (.csv or .csv.gz); default: "
                              "eval/predictor/artifacts/<run-tag>/dataset.csv.gz")
    args = parser.parse_args()

    out_dir = REPO_ROOT / "eval" / "predictor" / "artifacts" / args.run_tag
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = args.cache or (out_dir / "dataset.csv.gz")

    df = load_or_build_dataset(args.horizon_s, args.run_name, cache_path)
    print_class_balance(df)

    train_df = df[df["split"] == "train"]
    val_df = df[df["split"] == "val"]
    held_out_df = df[df["split"] == "held_out"]
    print(f"\ntrain: {len(train_df)} rows / {train_df['trial_id'].nunique()} trials "
          f"({sorted(train_df['world'].unique())})")
    print(f"val:   {len(val_df)} rows / {val_df['trial_id'].nunique()} trials "
          f"({sorted(val_df['world'].unique())})")
    print(f"held_out (NOTE: same training_worlds procedural pool as train/val, not the "
          f"project's separate testing_worlds set -- see splits.py docstring): "
          f"{len(held_out_df)} rows / {held_out_df['trial_id'].nunique()} trials "
          f"({sorted(held_out_df['world'].unique())})")

    print("\nFitting models on train split...")
    lr = fit_logistic_regression(train_df)
    gb = fit_hist_gradient_boosting(train_df)

    val_scores = {
        "gradient_boosting": gb.predict_proba(val_df[FEATURE_COLUMNS])[:, 1],
        "logistic_regression": lr.predict_proba(val_df[FEATURE_COLUMNS])[:, 1],
        "brightness_rule": RULE_BASELINES["brightness_rule"](val_df).to_numpy(),
        "blur_rule": RULE_BASELINES["blur_rule"](val_df).to_numpy(),
    }
    held_out_scores = {
        "gradient_boosting": gb.predict_proba(held_out_df[FEATURE_COLUMNS])[:, 1],
        "logistic_regression": lr.predict_proba(held_out_df[FEATURE_COLUMNS])[:, 1],
        "brightness_rule": RULE_BASELINES["brightness_rule"](held_out_df).to_numpy(),
        "blur_rule": RULE_BASELINES["blur_rule"](held_out_df).to_numpy(),
    }

    print("\nEvaluating all 4 candidates (threshold selected on val, reported on held-out mazes):")
    results = []
    for name in val_scores:
        results.append(evaluate_candidate(name, val_df, val_scores[name], held_out_df, held_out_scores[name]))

    metrics_path = out_dir / "metrics.json"
    metrics_path.write_text(json.dumps({
        "horizon_s": args.horizon_s,
        "run_name": args.run_name,
        "feature_columns": FEATURE_COLUMNS,
        "held_out_maze_caveat": (
            "held_out mazes are drawn from the same training_worlds procedural pool as "
            "train/val (a held-out LAYOUT, not a held-out DISTRIBUTION) -- see splits.py"
        ),
        "n_train_rows": len(train_df), "n_val_rows": len(val_df), "n_held_out_rows": len(held_out_df),
        "n_train_trials": int(train_df["trial_id"].nunique()),
        "n_val_trials": int(val_df["trial_id"].nunique()),
        "n_held_out_trials": int(held_out_df["trial_id"].nunique()),
        "results": results,
    }, indent=2), encoding="utf-8")
    print(f"\nWrote {metrics_path}")

    for split_name, split_df, scores in [("val", val_df, val_scores), ("held_out", held_out_df, held_out_scores)]:
        pred_df = split_df[["trial_id", "world", "corruption_type", "corruption_severity", "seed",
                             "sim_time_s", "outcome", LABEL_COL]].copy()
        for name, score in scores.items():
            pred_df[f"score_{name}"] = score
        pred_path = out_dir / f"predictions_{split_name}.csv.gz"
        pred_df.to_csv(pred_path, index=False, compression="gzip")
        print(f"Wrote {pred_path}")

    plot_roc_pr(held_out_scores, held_out_df, out_dir)

    print("\n=== Summary (val AUROC / test AUROC / test AUPRC) ===")
    for r in results:
        print(f"  {r['candidate']:20s} {r['val_auroc']:.3f} / {r['held_out_auroc']:.3f} / {r['held_out_auprc']:.3f}")


if __name__ == "__main__":
    main()
