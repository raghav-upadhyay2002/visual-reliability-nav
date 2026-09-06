"""Append-only JSONL summary of eval trial results, plus the resumability logic
that reads it back.

JSONL (not a single CSV) because: a half-written line under a hard kill is
just a droppable last line (vs. a CSV's column-misalignment risk); adding a
field later (e.g. a path-length metric computed from robot_x/robot_y) needs no
migration of already-written lines; and a rerun of the same trial_id just
appends a new line -- "last one wins" on read, no in-place row replacement.
"""

import csv
import json
import os
from pathlib import Path

from maze_graph import shortest_path_length_m, compute_spl


def load_done_trial_ids(summary_path: Path) -> dict:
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
            continue  # a truncated last line from a prior hard kill -- drop it
        trial_id = record.get("trial_id")
        if trial_id:
            done[trial_id] = record
    return done


def read_last_row(csv_path: Path):
    """Returns (last_row_dict_or_None, row_count). Reads the whole file --
    trials are bounded by the per-trial timeout and control-loop rate, so a
    full scan is cheap; no need for seek-from-end tricks."""
    if not csv_path.exists():
        return None, 0
    with open(csv_path, newline="", encoding="utf-8", errors="replace") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None, 0
    return rows[-1], len(rows)


def classify_trial(trial_id: str, trial_csv_path: Path, done_ids: dict, force: bool) -> str:
    """Returns 'skip' (already in the summary), 'recover' (an orphaned raw CSV
    already has a real outcome -- backfill a summary line without rerunning),
    or 'run'."""
    if trial_id in done_ids and not force:
        return "skip"

    if trial_csv_path.exists() and not force:
        last_row, _ = read_last_row(trial_csv_path)
        if last_row is not None and last_row.get("outcome"):
            return "recover"
        # Ambiguous orphan: crashed mid-trial, or was killed for timeout on a
        # prior invocation before its summary line was written. Preserve for
        # postmortem rather than silently overwriting, then run fresh.
        if last_row is not None:
            trial_csv_path.rename(trial_csv_path.with_suffix(trial_csv_path.suffix + ".orphan"))

    return "run"


def _path_metrics(trial, last_row, outcome):
    """(shortest_path_m, path_length_m, spl) via BFS over the maze's actual
    wall graph -- straight-line distance would be wrong for a maze. None's
    across the board if the row is missing the needed fields (older schema,
    or a 'no_data'/'crashed_or_unknown' trial with no real last row) or the
    world has no grid_size/cell_size customData (see maze_graph.py)."""
    if last_row is None:
        return None, None, None
    try:
        start_xy = (float(last_row["start_x"]), float(last_row["start_y"]))
        target_xy = (float(last_row["target_x"]), float(last_row["target_y"]))
        path_length_m = float(last_row["path_length_m"])
    except (KeyError, ValueError, TypeError):
        return None, None, None
    shortest_m = shortest_path_length_m(trial.world_path, start_xy, target_xy)
    return shortest_m, path_length_m, compute_spl(outcome, path_length_m, shortest_m)


def build_summary_record(trial, run_name: str, trial_csv_path: Path, stdout_log_path: Path,
                          launch_result: dict) -> dict:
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

    return {
        "run_name": run_name,
        "trial_id": trial.trial_id,
        "world": trial.world_path.name,
        "world_set": trial.world_set,
        "corruption_type": trial.corruption,
        "corruption_severity": trial.severity,
        "seed": trial.seed,
        "outcome": outcome,
        "sim_time_s": float(last_row["sim_time_s"]) if last_row else None,
        "dist_to_target": float(last_row["dist_to_target"]) if last_row else None,
        "path_length_m": path_length_m,
        "shortest_path_m": shortest_path_m,
        "spl": spl,
        "num_log_rows": num_log_rows,
        "wall_clock_s": launch_result["wall_clock_s"],
        "timed_out": launch_result["timed_out"],
        "return_code": launch_result["return_code"],
        "trial_csv_path": str(trial_csv_path),
        "stdout_log_path": str(stdout_log_path),
        "timestamp": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
    }


def build_recovered_record(trial, run_name: str, trial_csv_path: Path, stdout_log_path: Path) -> dict:
    """Same shape as build_summary_record, for a trial whose raw CSV already
    has a real outcome from a prior run -- no launch_result exists."""
    last_row, num_log_rows = read_last_row(trial_csv_path)
    outcome = last_row["outcome"]
    shortest_path_m, path_length_m, spl = _path_metrics(trial, last_row, outcome)
    return {
        "run_name": run_name,
        "trial_id": trial.trial_id,
        "world": trial.world_path.name,
        "world_set": trial.world_set,
        "corruption_type": trial.corruption,
        "corruption_severity": trial.severity,
        "seed": trial.seed,
        "outcome": outcome,
        "sim_time_s": float(last_row["sim_time_s"]) if last_row else None,
        "dist_to_target": float(last_row["dist_to_target"]) if last_row else None,
        "path_length_m": path_length_m,
        "shortest_path_m": shortest_path_m,
        "spl": spl,
        "num_log_rows": num_log_rows,
        "wall_clock_s": None,
        "timed_out": False,
        "return_code": None,
        "trial_csv_path": str(trial_csv_path),
        "stdout_log_path": str(stdout_log_path),
        "timestamp": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "recovered": True,
    }


def append_summary(summary_path: Path, record: dict) -> None:
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
        f.flush()
        os.fsync(f.fileno())
