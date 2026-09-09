"""Append-only JSONL summary of eval trial results, plus resumability logic.

JSONL (not CSV): a half-written line under a hard kill is just a droppable
last line, new fields need no migration, and a rerun just appends -- the
last line per trial_id wins on read.
"""

import csv
import datetime
import json
import os

from maze_graph import shortest_path_length_m, compute_spl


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


def _path_metrics(trial, last_row, outcome):
    """(shortest_path_m, path_length_m, spl) via BFS over the maze's wall graph."""
    if last_row is None:
        return None, None, None
    try:
        start_xy = (float(last_row["start_x"]), float(last_row["start_y"]))
        target_xy = (float(last_row["target_x"]), float(last_row["target_y"]))
        path_length_m = float(last_row["path_length_m"])
    except (KeyError, ValueError, TypeError):
        return None, None, None

    shortest_m = shortest_path_length_m(trial.world_path, start_xy, target_xy)
    spl = compute_spl(outcome, path_length_m, shortest_m)
    return shortest_m, path_length_m, spl


def build_summary_record(trial, run_name, trial_csv_path, stdout_log_path, launch_result):
    last_row, num_log_rows = read_last_row(trial_csv_path)

    if launch_result["timed_out"]:
        outcome = "timeout"
    elif last_row is None:
        outcome = "no_data"
    elif last_row.get("outcome"):
        outcome = last_row["outcome"]
    else:
        outcome = "crashed_or_unknown"

    shortest_path_m, path_length_m, spl = _path_metrics(trial, last_row, outcome)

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
        "shortest_path_m": shortest_path_m,
        "spl": spl,
        "num_log_rows": num_log_rows,
        "wall_clock_s": launch_result["wall_clock_s"],
        "timed_out": launch_result["timed_out"],
        "return_code": launch_result["return_code"],
        "trial_csv_path": str(trial_csv_path),
        "stdout_log_path": str(stdout_log_path),
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
    }


def build_recovered_record(trial, run_name, trial_csv_path, stdout_log_path):
    """Same shape as build_summary_record, for a trial whose CSV already
    has an outcome from a prior run."""
    last_row, num_log_rows = read_last_row(trial_csv_path)
    outcome = last_row["outcome"]
    shortest_path_m, path_length_m, spl = _path_metrics(trial, last_row, outcome)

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
        "shortest_path_m": shortest_path_m,
        "spl": spl,
        "num_log_rows": num_log_rows,
        "wall_clock_s": None,
        "timed_out": False,
        "return_code": None,
        "trial_csv_path": str(trial_csv_path),
        "stdout_log_path": str(stdout_log_path),
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "recovered": True,
    }


def append_summary(summary_path, record):
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
        f.flush()
        os.fsync(f.fileno())
