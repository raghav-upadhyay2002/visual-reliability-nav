"""Outcome + distance/progress report for one or more eval runs.

Outcomes are reported SEPARATELY, each with its underlying count -- never
merged into a single "safe" number:

  target reached   arrived at the target with no collision, within the time cap
                   (this is "success")
  collided         a collision ended the trial
  timeout          the sim-time cap was reached: no collision, target not reached
  unfinished       the eval driver's wall-clock kill fired before the sim cap, the
                   controller logged nothing / died, or (false_collision) the sensor
                   collision flag fired with no real wall in contact range. Not a timeout.

"No-collision rate" (success + timeout, over ALL trials) is its own column. It
rewards a robot that never moves, so it is always printed next to distance
traveled and progress toward the goal, plus a count of trials where the robot
stayed within STALL_M of its spawn ("stalled").

Every run is reported on its own; runs are never pooled (pooling different
controllers/baselines into one table double-counts trials). Each trial is
re-classified from its own CSV, so runs recorded before the current outcome
rules get the same treatment as new ones.

    python eval/report.py --run baseline1_full_corruption_sweep
    python eval/report.py --run baseline1_full_corruption_sweep baseline2_full_corruption_sweep \
        --by overall corruption_severity maze --out eval/results/report.md
"""

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from summary import classify_outcome, load_done_trial_ids, trial_metrics  # noqa: E402

DEFAULT_STALL_M = 1.0  # never got farther than this from the spawn point => "barely moved" (2 cells)
GROUPINGS = ["overall", "corruption", "corruption_severity", "maze"]
UNFINISHED = ["incomplete", "false_collision", "no_data", "crashed_or_unknown"]
ASSUMED_LEGACY_SIM_CAP_S = 240.0  # records written before sim_timeout_s was stored used the 240 s sim cap


def _world_path(record):
    folder = {"train": "training_worlds", "test": "testing_worlds"}.get(record["world_set"])
    return REPO_ROOT / folder / record["world"] if folder else None


def _score_trial(args):
    record, wall_clock_is_timeout = args
    world_path = _world_path(record)
    metrics = trial_metrics(record["trial_csv_path"], world_path=world_path) or {}

    if wall_clock_is_timeout:
        sim_cap = None
    else:
        sim_cap = record.get("sim_timeout_s", ASSUMED_LEGACY_SIM_CAP_S)

    outcome = classify_outcome(
        csv_outcome=metrics.get("csv_outcome", ""),
        csv_collided=metrics.get("csv_collided", False),
        csv_wall_clearance_m=metrics.get("csv_wall_clearance_m"),
        has_rows=bool(metrics),
        wall_clock_killed=record.get("timed_out", False),
        sim_timeout_s=sim_cap,
    )
    severity = record["corruption_severity"]
    severity_label = "clean" if record["corruption_type"] == "clean" or severity is None else f"sev{int(severity)}"
    return {
        "trial_id": record["trial_id"],
        "corruption": record["corruption_type"],
        "corruption_severity": f"{record['corruption_type']} {severity_label}",
        "maze": record["world"].replace("train_maze_", "M").replace("test_maze_", "T").replace(".wbt", ""),
        "outcome": outcome,
        "sim_time_s": record.get("sim_time_s"),
        "path_length_m": record.get("path_length_m"),
        **{k: v for k, v in metrics.items() if k not in ("csv_outcome", "csv_collided", "csv_wall_clearance_m")},
    }


def load_run(run_name, wall_clock_is_timeout, jobs):
    summary_path = REPO_ROOT / "eval" / "results" / run_name / "summary.jsonl"
    if not summary_path.exists():
        raise FileNotFoundError(f"no summary.jsonl at {summary_path}")
    records = list(load_done_trial_ids(summary_path).values())
    work = [(r, wall_clock_is_timeout) for r in records]
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            rows = list(pool.map(_score_trial, work, chunksize=8))
    else:
        rows = [_score_trial(w) for w in work]
    return pd.DataFrame(rows)


def _frac(k, n):
    return f"{k}/{n} ({100 * k / n:.1f}%)" if n else "-"


def _med(series, digits=2):
    s = series.dropna()
    return f"{s.median():.{digits}f}" if len(s) else "-"


def _sort_key(label):
    # 'clean' first, then alphabetical; severities in numeric order within a type
    return (label != "clean", label.rsplit(" sev", 1)[0], int(label.rsplit(" sev", 1)[1]) if " sev" in label else 0)


def _groups(df, by):
    if by == "overall":
        return [("all trials", df)]
    labels = sorted(df[by].unique(), key=_sort_key if by == "corruption_severity" else str)
    return [(label, df[df[by] == label]) for label in labels]


def outcome_table(df, by, stall_m):
    lines = [
        "| group | n | target reached | collided | timeout | unfinished | no-collision (reached + timeout) |",
        "|---|---|---|---|---|---|---|",
    ]
    for label, g in _groups(df, by):
        n = len(g)
        counts = g["outcome"].value_counts()
        reached, collided, timeout = (int(counts.get(o, 0)) for o in ("success", "collided", "timeout"))
        unfinished = int(sum(counts.get(o, 0) for o in UNFINISHED))
        lines.append(f"| {label} | {n} | {_frac(reached, n)} | {_frac(collided, n)} | {_frac(timeout, n)} "
                     f"| {_frac(unfinished, n)} | {_frac(reached + timeout, n)} |")
    return "\n".join(lines)


def distance_table(df, by, stall_m):
    lines = [
        f"| group | n | median path (m) | median max dist from spawn (m) | stalled (< {stall_m:g} m from spawn) "
        "| stalled AND no collision | median route progress | median best route progress "
        "| median time to target (s) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for label, g in _groups(df, by):
        n = len(g)
        stalled = g["max_displacement_from_start_m"] < stall_m
        no_collision = g["outcome"].isin(["success", "timeout"])
        reached = g[g["outcome"] == "success"]
        lines.append(
            f"| {label} | {n} | {_med(g['path_length_m'])} | {_med(g['max_displacement_from_start_m'])} "
            f"| {_frac(int(stalled.sum()), n)} | {_frac(int((stalled & no_collision).sum()), n)} "
            f"| {_med(g['route_progress'], 2)} | {_med(g['route_best_progress'], 2)} "
            f"| {_med(reached['sim_time_s'], 1)} |"
        )
    return "\n".join(lines)


def render(run_name, df, groupings, stall_m):
    out = [f"# {run_name}", f"{len(df)} trials", ""]
    for by in groupings:
        title = {"overall": "Overall", "corruption": "By corruption type (all severities pooled)",
                 "corruption_severity": "By corruption type x severity", "maze": "By maze"}[by]
        out += [f"## {title}", "", "### Outcomes", "", outcome_table(df, by, stall_m), "",
                "### Distance and progress", "", distance_table(df, by, stall_m), ""]
    out += [
        "Notes:",
        "- target reached = success: reached the target with no collision, within the time cap.",
        "- no-collision = target reached + timeout, over all n. Unfinished trials (wall-clock kill before "
        "the sim cap, no data, crash, or a sensor-only false collision) are in n but count toward neither outcome.",
        "- route progress = share of the shortest maze route to the target already covered when the trial "
        "ended (best = at the closest point ever reached). Negative = ended farther along the route than it "
        "started. Straight-line progress is in the per-trial CSV (progress_euclid).",
        "- stalled = never got farther than the threshold from the spawn point; distance traveled alone "
        "can hide this (spinning or jitter in place still adds path length).",
        "",
    ]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", nargs="+", required=True, help="run name(s) under eval/results/, each reported separately")
    parser.add_argument("--by", nargs="+", choices=GROUPINGS, default=["overall", "corruption", "maze"])
    parser.add_argument("--stall-m", type=float, default=DEFAULT_STALL_M)
    parser.add_argument("--wall-clock-is-timeout", action="store_true",
                        help="for runs made WITHOUT --sim-timeout: the wall-clock kill was the time limit, "
                             "so count it as a timeout instead of 'unfinished'")
    parser.add_argument("--jobs", type=int, default=8, help="processes for reading trial CSVs")
    parser.add_argument("--out", type=Path, default=None, help="also write the report to this .md file")
    parser.add_argument("--trials-csv", type=Path, default=None,
                        help="also write the per-trial table (outcome + all metrics); with several runs, "
                             "the run name is appended to the file stem")
    args = parser.parse_args()

    sections = []
    for run_name in args.run:
        df = load_run(run_name, args.wall_clock_is_timeout, args.jobs)
        sections.append(render(run_name, df, args.by, args.stall_m))
        if args.trials_csv:
            path = args.trials_csv if len(args.run) == 1 else \
                args.trials_csv.with_name(f"{args.trials_csv.stem}_{run_name}{args.trials_csv.suffix}")
            df.to_csv(path, index=False)
    text = "\n\n".join(sections)
    print(text)
    if args.out:
        args.out.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
