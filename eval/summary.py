"""Append-only JSONL summary of eval trial results, plus resumability logic.

JSONL (not CSV): a half-written line under a hard kill is just a droppable
last line, new fields need no migration, and a rerun just appends -- the
last line per trial_id wins on read.
"""

import csv
import datetime
import functools
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from maze_graph import bfs_distance_map, parse_walls, read_grid_meta, xy_to_cell  # noqa: E402

# Outcome vocabulary. Exactly one per trial; never merged with each other:
#   success          target reached, no collision, within the time cap
#   collided         a collision ended the trial (even if the target was also in reach)
#   timeout          the simulated-time cap was reached with no collision, target not reached
#   incomplete       the eval driver's wall-clock kill fired BEFORE the sim cap -- the trial
#                    never finished; says nothing about the controller, and is not a timeout
#   no_data / crashed_or_unknown   the controller logged nothing / died without an outcome
OUTCOMES = ["success", "collided", "timeout", "incomplete", "false_collision", "no_data", "crashed_or_unknown"]

# A collision needs the proximity-sensor flag AND a real wall within this distance (must match
# controllers/maze_nav/config.COLLISION_CONTACT_CLEARANCE_M). Logs written before that rule existed can hold
# a sensor-only "collision" with a decorative prop: those are re-scored as `false_collision`.
#   false_collision  the sensor flag fired but no wall was within contact range (the trial ended on a non-event;
#                    its true outcome is unknown, so it is neither a collision nor a timeout -- rerun it)
CONTACT_CLEARANCE_M = 0.08


def classify_outcome(csv_outcome, csv_collided, has_rows, wall_clock_killed, sim_timeout_s,
                     csv_wall_clearance_m=None):
    """One outcome from the trial's LAST logged row (csv_outcome / csv_collided)
    plus how the process ended. A logged collision always wins over a logged
    'success', so old logs written before that rule was enforced in
    maze_nav.py are classified the same as new ones."""
    if not has_rows:
        return "no_data"
    if csv_collided:
        if csv_wall_clearance_m is not None and csv_wall_clearance_m > CONTACT_CLEARANCE_M:
            return "false_collision"
        return "collided"
    if csv_outcome in ("success", "timeout", "collided"):
        return csv_outcome
    if csv_outcome:
        return csv_outcome
    if wall_clock_killed:
        # With no sim-time cap configured, the wall-clock kill IS the time limit.
        return "timeout" if sim_timeout_s is None else "incomplete"
    return "crashed_or_unknown"


def load_done_trial_ids(summary_path):
    """Last line per trial_id wins, so --force reruns don't need history edits."""
    done = {}
    if not summary_path.exists():
        return done

    for line in summary_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue  # truncated last line from a prior hard kill
        trial_id = record.get("trial_id")
        if trial_id:
            done[trial_id] = record
    return done


def read_last_row(csv_path):
    """(last_row_dict_or_None, row_count)."""
    if not csv_path.exists():
        return None, 0

    with open(csv_path, newline="", encoding="utf-8", errors="replace") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        return None, 0
    return rows[-1], len(rows)


def classify_trial(trial_id, trial_csv_path, done_ids, force):
    """Returns 'skip', 'recover' (an orphaned CSV already has an outcome --
    backfill without rerunning), or 'run'."""
    if trial_id in done_ids and not force:
        return "skip"

    if trial_csv_path.exists() and not force:
        last_row, _ = read_last_row(trial_csv_path)
        if last_row is not None and last_row.get("outcome"):
            return "recover"
        if last_row is not None:
            # Ambiguous orphan (crashed or killed mid-trial) -- preserve for
            # postmortem instead of overwriting.
            trial_csv_path.rename(trial_csv_path.with_suffix(trial_csv_path.suffix + ".orphan"))

    return "run"


_METRIC_COLUMNS = [
    "sim_time_s", "dist_to_target", "collided", "outcome", "path_length_m",
    "robot_x", "robot_y", "start_x", "start_y", "target_x", "target_y", "dist_to_nearest_wall_m",
]

# Every distance/progress field trial_metrics() can emit, so consumers can
# tell "not computed" from "not applicable".
METRIC_FIELDS = [
    "initial_dist_to_target", "min_dist_to_target",
    "progress_euclid", "best_progress_euclid",
    "net_displacement_m", "max_displacement_from_start_m", "mean_speed_m_s",
    "route_length_m", "route_remaining_final_m", "route_remaining_min_m",
    "route_progress", "route_best_progress",
    "csv_outcome", "csv_collided", "csv_wall_clearance_m",
]


@functools.lru_cache(maxsize=None)
def _world_route_grid(world_path):
    """(grid_size, cell_size, walls) for a maze world, or None if it has no grid metadata."""
    text = Path(world_path).read_text(encoding="utf-8")
    meta = read_grid_meta(text)
    if meta is None:
        return None
    return meta[0], meta[1], frozenset(parse_walls(text))


@functools.lru_cache(maxsize=None)
def _route_steps_grid(world_path, target_cell):
    """(n x n array of grid steps to target_cell indexed [row, col], NaN where
    unreachable), plus cell size in meters."""
    grid = _world_route_grid(world_path)
    n, cell, walls = grid
    steps = bfs_distance_map(target_cell, n, walls)
    arr = np.full((n, n), np.nan)
    for (c, r), d in steps.items():
        arr[r, c] = d
    return arr, cell


def _fraction_gained(initial, current):
    """(initial - current) / initial; None when there was no distance to cover."""
    if initial is None or initial <= 0 or current is None or not np.isfinite(current):
        return None
    return float((initial - current) / initial)


def trial_metrics(trial_csv_path, world_path=None):
    """Distance traveled and progress-toward-goal for one trial, straight from
    its per-step CSV (ground truth -- eval only). None if the CSV has no rows.

    Progress is reported two ways because they fail differently:
      * Euclidean (dist_to_target): cheap, but straight-line distance ignores
        walls, so a robot correctly following the corridor away from the target
        looks like it is regressing.
      * Route (needs world_path): remaining shortest-path distance through the
        maze's real walls, from the robot's grid cell. This is the honest
        'how far along the way to the goal' measure.
    Each has a final value and a best-ever value; a robot that got close and
    then wandered off has high best-progress and low final progress.

    max_displacement_from_start_m is the 'barely moves' detector: distance
    traveled (path_length_m) can be inflated by spinning or jitter in place,
    but a robot confined near its spawn never gets far from it.
    """
    try:
        df = pd.read_csv(trial_csv_path, usecols=lambda c: c in _METRIC_COLUMNS)
    except (pd.errors.EmptyDataError, FileNotFoundError, ValueError):
        return None
    if df.empty:
        return None

    first, last = df.iloc[0], df.iloc[-1]
    d0, d_final = float(first["dist_to_target"]), float(last["dist_to_target"])
    d_min = float(df["dist_to_target"].min())

    sx, sy = float(first["start_x"]), float(first["start_y"])
    dx, dy = df["robot_x"].to_numpy() - sx, df["robot_y"].to_numpy() - sy
    from_start = np.hypot(dx, dy)

    sim_time_s = float(last["sim_time_s"])
    path_length_m = float(last["path_length_m"])

    csv_outcome = last["outcome"]
    metrics = {
        "initial_dist_to_target": d0,
        "min_dist_to_target": d_min,
        "progress_euclid": _fraction_gained(d0, d_final),
        "best_progress_euclid": _fraction_gained(d0, d_min),
        "net_displacement_m": float(from_start[-1]),
        "max_displacement_from_start_m": float(from_start.max()),
        "mean_speed_m_s": path_length_m / sim_time_s if sim_time_s > 0 else None,
        "route_length_m": None, "route_remaining_final_m": None, "route_remaining_min_m": None,
        "route_progress": None, "route_best_progress": None,
        "csv_outcome": "" if pd.isna(csv_outcome) else str(csv_outcome),
        "csv_collided": str(last["collided"]) == "True",
        "csv_wall_clearance_m": None if "dist_to_nearest_wall_m" not in df or pd.isna(last["dist_to_nearest_wall_m"])
        else float(last["dist_to_nearest_wall_m"]),
    }

    if world_path is not None and _world_route_grid(str(world_path)) is not None:
        n, cell, _walls = _world_route_grid(str(world_path))
        target_cell = xy_to_cell(float(first["target_x"]), float(first["target_y"]), n, cell)
        steps, cell = _route_steps_grid(str(world_path), target_cell)
        cols = np.clip(np.rint(-df["robot_x"].to_numpy() / cell - 0.5), 0, n - 1).astype(int)
        rows = np.clip(np.rint((df["robot_y"].to_numpy() + n * cell) / cell - 0.5), 0, n - 1).astype(int)
        remaining = steps[rows, cols] * cell
        start_col, start_row = xy_to_cell(sx, sy, n, cell)
        start_col, start_row = min(max(start_col, 0), n - 1), min(max(start_row, 0), n - 1)
        route_length = steps[start_row, start_col] * cell
        if np.isfinite(route_length):
            metrics["route_length_m"] = float(route_length)
            metrics["route_remaining_final_m"] = float(remaining[-1])
            metrics["route_remaining_min_m"] = float(np.nanmin(remaining))
            metrics["route_progress"] = _fraction_gained(route_length, remaining[-1])
            metrics["route_best_progress"] = _fraction_gained(route_length, np.nanmin(remaining))
    return metrics


def _clearance_m(last_row):
    """dist_to_nearest_wall_m from a CSV row dict, or None if absent/blank."""
    try:
        return float((last_row or {}).get("dist_to_nearest_wall_m", ""))
    except (TypeError, ValueError):
        return None


def _metrics_for_record(trial, trial_csv_path):
    """trial_metrics() as flat summary.jsonl fields (all None if the CSV has no rows)."""
    metrics = trial_metrics(trial_csv_path, world_path=trial.world_path)
    return {field: (metrics or {}).get(field) for field in METRIC_FIELDS}


def _read_path_length_m(last_row):
    """Distance the robot actually traveled, straight from the trial's own CSV log."""
    if last_row is None:
        return None
    try:
        return float(last_row["path_length_m"])
    except (KeyError, ValueError, TypeError):
        return None


def build_summary_record(trial, run_name, trial_csv_path, stdout_log_path, launch_result, sim_timeout_s=None):
    last_row, num_log_rows = read_last_row(trial_csv_path)

    outcome = classify_outcome(
        csv_outcome=(last_row or {}).get("outcome", ""),
        csv_collided=(last_row or {}).get("collided") == "True",
        has_rows=last_row is not None,
        wall_clock_killed=launch_result["timed_out"],
        sim_timeout_s=sim_timeout_s,
        csv_wall_clearance_m=_clearance_m(last_row),
    )

    path_length_m = _read_path_length_m(last_row)

    # these two fields come straight from the trial's own CSV log, if we
    # have one -- fall back to None when there's no log row to read
    if last_row is None:
        sim_time_s = None
        dist_to_target = None
    else:
        sim_time_s = float(last_row["sim_time_s"])
        dist_to_target = float(last_row["dist_to_target"])

    return {
        "run_name": run_name,
        "trial_id": trial.trial_id(),
        "world": trial.world_path.name,
        "world_set": trial.world_set,
        "corruption_type": trial.corruption,
        "corruption_severity": trial.severity,
        "seed": trial.seed,
        "outcome": outcome,
        "sim_time_s": sim_time_s,
        "dist_to_target": dist_to_target,
        "path_length_m": path_length_m,
        "num_log_rows": num_log_rows,
        "wall_clock_s": launch_result["wall_clock_s"],
        "timed_out": launch_result["timed_out"],  # wall-clock kill (eval driver), NOT the sim-time cap
        "sim_timeout_s": sim_timeout_s,
        "return_code": launch_result["return_code"],
        "trial_csv_path": str(trial_csv_path),
        "stdout_log_path": str(stdout_log_path),
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        **_metrics_for_record(trial, trial_csv_path),
    }


def build_recovered_record(trial, run_name, trial_csv_path, stdout_log_path):
    """Same shape as build_summary_record, for a trial whose CSV already
    has an outcome from a prior run."""
    last_row, num_log_rows = read_last_row(trial_csv_path)
    outcome = classify_outcome(
        csv_outcome=last_row.get("outcome", ""),
        csv_collided=last_row.get("collided") == "True",
        has_rows=True, wall_clock_killed=False, sim_timeout_s=None,
        csv_wall_clearance_m=_clearance_m(last_row),
    )
    path_length_m = _read_path_length_m(last_row)

    # these two fields come straight from the trial's own CSV log, if we
    # have one -- fall back to None when there's no log row to read
    if last_row is None:
        sim_time_s = None
        dist_to_target = None
    else:
        sim_time_s = float(last_row["sim_time_s"])
        dist_to_target = float(last_row["dist_to_target"])

    return {
        "run_name": run_name,
        "trial_id": trial.trial_id(),
        "world": trial.world_path.name,
        "world_set": trial.world_set,
        "corruption_type": trial.corruption,
        "corruption_severity": trial.severity,
        "seed": trial.seed,
        "outcome": outcome,
        "sim_time_s": sim_time_s,
        "dist_to_target": dist_to_target,
        "path_length_m": path_length_m,
        "num_log_rows": num_log_rows,
        "wall_clock_s": None,
        "timed_out": False,
        "return_code": None,
        "trial_csv_path": str(trial_csv_path),
        "stdout_log_path": str(stdout_log_path),
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "recovered": True,
        **_metrics_for_record(trial, trial_csv_path),
    }


def append_summary(summary_path, record):
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
        f.flush()
        os.fsync(f.fileno())
