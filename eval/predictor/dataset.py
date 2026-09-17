"""Builds the labeled per-row feature table for the early-failure predictor,
entirely from an existing Baseline-1 (absolute detector) corruption sweep --
no new simulation runs.

A "sample" is one per-step CSV row (~32ms / ~31Hz, every row maze_nav.py's
TrialLogger writes -- see controllers/maze_nav/trial_logger.py's LOG_HEADER).
This does NOT restrict to the sparser (~0.5s) rows where a camera frame was
also saved to disk: frame_sharpness/frame_brightness_mean/
frame_brightness_std/frame_saturation_mean are computed by
camera_utils.frame_quality_metrics() and logged on every single row
regardless of whether that row's image gets written to disk (see
maze_nav.py:217-218 vs. the separate image-save gate at :237), so there is
no need to load any PNG to get them. Using every row also matches
RESULTS.md's framing that the predictor is asked fresh "every 1/30th of a
second".
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "eval"))
from summary import load_done_trial_ids  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from labels import collision_within_horizon_labels, unreliable_labels  # noqa: E402
from splits import split_for_maze  # noqa: E402

DEFAULT_RUN_NAME = "baseline1_full_corruption_sweep"
DEFAULT_HORIZON_S = 3.0
FALLBACK_ROWS_PER_SECOND = 31  # used only if a trial has <2 rows to measure its own cadence from

BOOL_COLS = [
    "wall_ahead", "wall_left", "wall_front_right", "wall_right", "target_visible",
    "wall_ahead_clean", "wall_left_clean", "wall_front_right_clean", "wall_right_clean",
    "target_visible_clean",
]

# Every eval-only / ground-truth / bookkeeping / test-time-unknowable column
# that must NEVER appear in FEATURE_COLUMNS. Columns from trial_logger.py's
# own "eval-only ground truth ... never fed into navigation" group, the
# '_clean' (pre-corruption) detector outputs, the corruption identity/
# severity/params (a real deployed robot doesn't know what corruption, if
# any, is being applied to it or how severe), and pipeline bookkeeping.
EXCLUDED_FROM_FEATURES = frozenset({
    # simulator/supervisor ground truth
    "dist_to_target", "collided", "outcome", "start_x", "start_y", "target_x", "target_y",
    "path_length_m", "robot_x", "robot_y", "robot_heading",
    "ps0", "ps1", "ps2", "ps3", "ps4", "ps5", "ps6", "ps7", "dist_to_nearest_wall_m",
    # pre-corruption '_clean' detector outputs (label-construction only, see labels.py)
    "wall_ahead_clean", "wall_left_clean", "wall_front_right_clean", "wall_right_clean",
    "left_density_clean", "center_density_clean", "right_density_clean", "mean_right_clean",
    "target_visible_clean", "target_direction_clean", "target_pixel_count_clean",
    "left_velocity_clean", "right_velocity_clean",
    "frame_sharpness_clean", "frame_brightness_mean_clean", "frame_brightness_std_clean",
    "frame_saturation_mean_clean",
    # test-time-unknowable: a deployed robot doesn't know what corruption (if any) is
    # being applied to its camera or how severe -- these describe the corruption, not
    # anything the robot could measure from its own sensors
    "corruption_type", "corruption_severity",
    "corruption_v_factor", "corruption_s_factor", "corruption_noise_std", "corruption_blur_ksize",
    "corruption_occlusion_frac", "corruption_occlusion_origin_x_frac", "corruption_occlusion_origin_y_frac",
    "corruption_fov_keep",
    # bookkeeping / identifiers / paths / labels themselves
    "trial_id", "world", "world_set", "seed", "split", "sample_idx", "sim_time_s",
    "front_image_path", "right_image_path", "front_edge_image_path", "right_edge_image_path",
    "reobserve_active", "decision_latency_ms",
    "y_collision_within_h", "y_unreliable",
})

FEATURE_COLUMNS = [
    # perception outputs -- wall detector (current reading + frame-to-frame delta,
    # read directly from the CSV's own logged *_delta columns, not re-derived)
    "wall_ahead", "wall_left", "wall_front_right", "wall_right",
    "left_density", "center_density", "right_density", "mean_right",
    "left_density_delta", "center_density_delta", "right_density_delta", "mean_right_delta",
    # perception outputs -- target detector
    "target_visible", "target_dir_left", "target_dir_center", "target_dir_right", "target_pixel_count",
    # camera-derived, detector-independent image-quality signals (already logged every row)
    "frame_sharpness", "frame_brightness_mean", "frame_brightness_std", "frame_saturation_mean",
    # action history
    "streak_wall_ahead", "streak_wall_left", "streak_wall_front_right", "streak_wall_right",
    "roll_mean_1s_mean_right", "roll_std_1s_mean_right",
    "roll_mean_1s_center_density", "roll_std_1s_center_density",
    "roll_mean_1s_steer_effort",
    "wheel_imbalance",
    "mean_right_1s_ago",
]

assert not (set(FEATURE_COLUMNS) & EXCLUDED_FROM_FEATURES), \
    "FEATURE_COLUMNS must never include a privileged/ground-truth/_clean/corruption-label column"


def load_records(run_name=DEFAULT_RUN_NAME):
    """One record per trial, deduplicated (last summary.jsonl line per
    trial_id wins -- see eval/summary.py's documented contract; the file is
    append-only, so a rerun just appends a new line for the same trial_id
    rather than replacing the old one). Scoped to exactly this run
    directory.

    An earlier version of this loader glob'd every eval/results/*/summary.jsonl
    and kept a record if record.get('detector', 'absolute') == 'absolute'.
    None of the summary.jsonl files this project has ever produced (checked
    directly: baseline1_full_corruption_sweep, baseline2_full_corruption_sweep,
    reobserve_subset_v1, all_mazes_clean_240s, maze1_clean_300sim_exact) carry
    an explicit 'detector' key, so that filter would default every one of
    them to 'absolute' and pass them all through -- silently mixing in
    Baseline 2 (a different detector/controller), the stop-and-reobserve
    subset (same maze/corruption/severity/seed combinations as Baseline 1,
    just with the guard active -- i.e. near-duplicate rows with different
    labels), and stale exploratory runs. Scoping by run_name directly avoids
    all of that.
    """
    summary_path = REPO_ROOT / "eval" / "results" / run_name / "summary.jsonl"
    if not summary_path.exists():
        raise FileNotFoundError(f"no summary.jsonl under {summary_path.parent}")
    done = load_done_trial_ids(summary_path)
    return list(done.values())


def _rows_per_second(sim_time_s):
    dt = sim_time_s.diff().median()
    if dt is None or not np.isfinite(dt) or dt <= 0:
        return FALLBACK_ROWS_PER_SECOND
    return max(1, round(1.0 / dt))


def _streak(bool_series):
    """Consecutive-True run length ending at (and including) this row; 0
    when the flag is currently False. E.g. [1,1,1,0,1,1,0,0,1] -> [1,2,3,0,1,2,0,0,1]."""
    s = bool_series.astype(int)
    reset_group = (s == 0).cumsum()
    return s.groupby(reset_group).cumsum()


def _target_direction_onehot(direction):
    return (
        (direction == "left").astype(int).rename("target_dir_left"),
        (direction == "center").astype(int).rename("target_dir_center"),
        (direction == "right").astype(int).rename("target_dir_right"),
    )


def read_trial_csv(trial_csv_path):
    df = pd.read_csv(trial_csv_path)
    for col in BOOL_COLS:
        df[col] = df[col].astype(str) == "True"
    return df.sort_values("sim_time_s").reset_index(drop=True)


def build_trial_samples(record, horizon_s=DEFAULT_HORIZON_S):
    trial_csv_path = Path(record["trial_csv_path"])
    if not trial_csv_path.exists():
        return None
    df = read_trial_csv(trial_csv_path)
    if df.empty:
        return None

    window = _rows_per_second(df["sim_time_s"])

    for col in ["streak_wall_ahead", "streak_wall_left", "streak_wall_front_right", "streak_wall_right"]:
        flag = col.removeprefix("streak_")
        df[col] = _streak(df[flag])

    df["roll_mean_1s_mean_right"] = df["mean_right"].rolling(window, min_periods=1).mean()
    df["roll_std_1s_mean_right"] = df["mean_right"].rolling(window, min_periods=1).std().fillna(0.0)
    df["roll_mean_1s_center_density"] = df["center_density"].rolling(window, min_periods=1).mean()
    df["roll_std_1s_center_density"] = df["center_density"].rolling(window, min_periods=1).std().fillna(0.0)

    steer_effort = (df["left_velocity"] - df["right_velocity"]).abs()
    df["roll_mean_1s_steer_effort"] = steer_effort.rolling(window, min_periods=1).mean()
    df["wheel_imbalance"] = df["left_velocity"] - df["right_velocity"]
    df["mean_right_1s_ago"] = df["mean_right"].shift(window)

    left_oh, center_oh, right_oh = _target_direction_onehot(df["target_direction"].fillna(""))
    df["target_dir_left"], df["target_dir_center"], df["target_dir_right"] = left_oh, center_oh, right_oh

    df["y_collision_within_h"] = collision_within_horizon_labels(df, record["outcome"], horizon_s)
    df["y_unreliable"] = unreliable_labels(df)

    df["trial_id"] = record["trial_id"]
    df["world"] = record["world"]
    df["world_set"] = record["world_set"]
    df["seed"] = record["seed"]
    df["corruption_type"] = record["corruption_type"]
    df["corruption_severity"] = record["corruption_severity"]
    df["outcome"] = record["outcome"]
    df["split"] = split_for_maze(record["world"])
    df["sample_idx"] = np.arange(len(df))

    return df[df["split"].notna()].reset_index(drop=True)


def build_dataset(horizon_s=DEFAULT_HORIZON_S, run_name=DEFAULT_RUN_NAME, records=None):
    if records is None:
        records = load_records(run_name=run_name)
    frames = []
    for record in records:
        sample_df = build_trial_samples(record, horizon_s=horizon_s)
        if sample_df is not None and not sample_df.empty:
            frames.append(sample_df)
    if not frames:
        raise RuntimeError(f"no usable trials found for run_name={run_name!r}")
    return pd.concat(frames, ignore_index=True)


def main():
    import argparse
    import time

    parser = argparse.ArgumentParser(description="Build the failure-predictor sample table.")
    parser.add_argument("--horizon-s", type=float, default=DEFAULT_HORIZON_S)
    parser.add_argument("--run-name", default=DEFAULT_RUN_NAME)
    parser.add_argument("--out", type=Path, default=None,
                         help="write the full sample table to this .csv.gz (via pandas) so "
                              "train.py doesn't need to rebuild it from scratch every time")
    args = parser.parse_args()

    print(f"Building dataset with horizon_s={args.horizon_s} run_name={args.run_name!r} ...")
    t0 = time.time()
    df = build_dataset(horizon_s=args.horizon_s, run_name=args.run_name)
    print(f"{len(df)} total rows from {df['trial_id'].nunique()} trials in {time.time() - t0:.1f}s.")
    print("Rows per split:")
    print(df.groupby("split")["trial_id"].nunique().rename("n_trials"))
    print(df.groupby("split").size().rename("n_rows"))
    print("Positive rate (y_collision_within_h) per split:")
    print(df.groupby("split")["y_collision_within_h"].mean())

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.out, index=False, compression="infer")
        print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
