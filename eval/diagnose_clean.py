"""Failure anatomy of the clean (uncorrupted) trials of one run.

For each clean trial: what ended it, how far/where the robot got, whether it
ever saw the target, and -- for collisions -- whether the perception raised any
evasive warning before impact (perception failure) or did raise one and still
collided (action/geometry failure). Timeouts are split into spin-locks, stalls,
runs a perfect wall follower could not have finished within the cap anyway
(eval/budget_ceiling.py), and runs that had time but still didn't arrive.

The category rules are heuristics over the logs, stated in the printed key so
they can be argued with; they use ground-truth columns (clearance, pose) for
DIAGNOSIS ONLY -- none of it feeds the controller.

    python eval/diagnose_clean.py --run baseline1_full_corruption_sweep
"""

import argparse
import math
import re
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import report  # noqa: E402
from budget_ceiling import ideal_wall_follower  # noqa: E402
from maze_graph import xy_to_cell  # noqa: E402
from summary import _world_route_grid  # noqa: E402

EVASIVE_FLAGS = ["wall_ahead", "wall_left", "wall_front_right"]
WARNING_WINDOW_S = 3.0      # look this far back from a collision for an evasive warning
STALL_M = 1.0               # never farther than this from spawn => stalled
SPIN_LOCK_WALL_AHEAD = 0.5  # stalled AND wall_ahead true for more than this share of frames
TARGET_NEAR_M = 0.3         # "near miss" band around the 0.1 m success radius
CAP_S = 240.0
BODY_RADIUS_M = 0.037       # E-puck radius: wall clearance at physical contact is about this
CLUTTER_HIT_M = 0.15        # impact this close to a clutter prop's center, with no wall within WALL_HIT_M
WALL_HIT_M = 0.08
CAT_PROP = "false collision: clutter prop (non-physical, verified)"
EARLY_COLLISION_S = 10.0    # collided this soon after spawn => the spawn pose itself was the hazard
FORWARD_M_S = 0.1025        # 5 rad/s * 0.0205 m wheel radius

COLS = ["sim_time_s", *EVASIVE_FLAGS, "wall_right", "target_visible", "target_pixel_count",
        "left_velocity", "right_velocity", "dist_to_target", "dist_to_nearest_wall_m",
        "robot_x", "robot_y"]


def clutter_positions(world_path):
    """(x, y) of every decorative clutter prop in a world file."""
    text = Path(world_path).read_text(encoding="utf-8")
    return [(float(m.group(1)), float(m.group(2))) for m in
            re.finditer(r'Solid \{\s*translation ([-\d.e]+) ([-\d.e]+) [-\d.e]+.*?name "clutter_[a-z]+_\d+"', text, re.S)]


def is_prop_collision(world_name, trial_csv_path):
    """True iff this trial's last row is a 'collision' with a decorative clutter prop: the impact is within
    CLUTTER_HIT_M of a prop's center and no wall is within WALL_HIT_M. eval/diagnostics/prop_collision_check
    shows such props do not physically block the robot but do trip the ps > 250 collision flag."""
    props = clutter_positions(REPO_ROOT / "training_worlds" / world_name)
    if not props:
        return False
    last = pd.read_csv(trial_csv_path, usecols=["robot_x", "robot_y", "dist_to_nearest_wall_m"]).iloc[-1]
    nearest = min(math.dist((last["robot_x"], last["robot_y"]), c) for c in props)
    return bool(nearest < CLUTTER_HIT_M and last["dist_to_nearest_wall_m"] > WALL_HIT_M)


def analyze_trial(row):
    world_path = REPO_ROOT / "training_worlds" / row["world"]
    df = pd.read_csv(row["trial_csv_path"], usecols=lambda c: c in COLS)
    n, cell, _ = _world_route_grid(str(world_path))

    cells = {xy_to_cell(x, y, n, cell) for x, y in zip(df["robot_x"], df["robot_y"])}
    visible = df["target_visible"].astype(str).eq("True")
    wall_ahead_share = float(df["wall_ahead"].astype(str).eq("True").mean())
    ideal = ideal_wall_follower(world_path, row["seed"])

    out = {
        "maze": row["maze"], "seed": row["seed"], "outcome": row["outcome"],
        "end_s": float(df["sim_time_s"].iloc[-1]),
        "path_m": float(row["path_length_m"]),
        "max_disp_m": float(row["max_displacement_from_start_m"]),
        "cells_visited": len(cells), "cells_total": n * n,
        "route_progress": row["route_progress"], "best_route_progress": row["route_best_progress"],
        "closest_to_target_m": float(df["dist_to_target"].min()),
        "target_visible_frames": int(visible.sum()),
        "wall_ahead_share": wall_ahead_share,
        "ideal_time_s": ideal["ideal_time_s"],
        "n_frames": len(df), "target_seen_frames": int(visible.sum()),
        "warned": None, "clearance_at_first_warning_cm": None, "clearance_at_end_cm": None,
        "clutter_dist_at_end_cm": None, "early_collision": False,
        "category": "", "detail": "",
    }

    stalled = out["max_disp_m"] < STALL_M
    if row["outcome"] == "collided":
        window = df[df["sim_time_s"] >= df["sim_time_s"].iloc[-1] - WARNING_WINDOW_S]
        flagged = window[EVASIVE_FLAGS].astype(str).eq("True").any(axis=1)
        out["warned"] = bool(flagged.any())
        clearance = window["dist_to_nearest_wall_m"]
        out["clearance_at_end_cm"] = 100 * float(clearance.iloc[-1])
        out["early_collision"] = out["end_s"] <= EARLY_COLLISION_S
        end_xy = (float(df["robot_x"].iloc[-1]), float(df["robot_y"].iloc[-1]))
        clutter = clutter_positions(world_path)
        nearest_clutter = min((math.dist(end_xy, c) for c in clutter), default=math.inf)
        out["clutter_dist_at_end_cm"] = None if math.isinf(nearest_clutter) else 100 * nearest_clutter
        if flagged.any():
            out["clearance_at_first_warning_cm"] = 100 * float(clearance[flagged].iloc[0])
        if nearest_clutter < CLUTTER_HIT_M and float(clearance.iloc[-1]) > WALL_HIT_M:
            out["category"] = CAT_PROP
        elif flagged.any():
            out["category"] = "collision: warned, still collided (action / geometry)"
        else:
            out["category"] = "collision: no warning before impact (perception blind)"
    elif row["outcome"] == "timeout":
        if stalled and wall_ahead_share > SPIN_LOCK_WALL_AHEAD:
            out["category"] = "timeout: spin-lock (floor read as wall)"
        elif stalled:
            out["category"] = "timeout: stalled (other)"
        elif out["ideal_time_s"] > CAP_S:
            out["category"] = "timeout: perfect wall-follower also needs more than the cap"
        else:
            out["category"] = "timeout: had time, did not arrive (search / target approach)"
    elif row["outcome"] == "success":
        out["category"] = "target reached"
    else:
        out["category"] = f"unfinished ({row['outcome']})"
    return out


def render(df):
    lines = [
        "| maze | seed | outcome | ended (s) | path (m) | max dist from spawn (m) | cells visited | "
        "route progress final / best | closest to target (m) | frames target seen | ideal wall-follower (s) | category |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for _, r in df.iterrows():
        rp = "-" if pd.isna(r["route_progress"]) else f"{r['route_progress']:.2f} / {r['best_route_progress']:.2f}"
        lines.append(
            f"| {r['maze']} | {r['seed']} | {r['outcome']} | {r['end_s']:.1f} | {r['path_m']:.1f} | {r['max_disp_m']:.2f} "
            f"| {r['cells_visited']}/{r['cells_total']} | {rp} | {r['closest_to_target_m']:.2f} "
            f"| {r['target_visible_frames']} | {r['ideal_time_s']:.0f} | {r['category']} |")

    lines += ["", "### Collision anatomy", "",
              "| maze | seed | collided at (s) | any evasive warning in last "
              f"{WARNING_WINDOW_S:g} s | clearance at first warning (cm) | margin left at first warning (cm) "
              "| clearance at impact (cm) | nearest clutter prop at impact (cm) |",
              "|---|---|---|---|---|---|---|---|"]
    collided = df[df["outcome"] == "collided"]
    for _, r in collided.iterrows():
        first = "-" if pd.isna(r["clearance_at_first_warning_cm"]) else f"{r['clearance_at_first_warning_cm']:.1f}"
        margin = "-" if pd.isna(r["clearance_at_first_warning_cm"]) else \
            f"{r['clearance_at_first_warning_cm'] - 100 * BODY_RADIUS_M:.1f}"
        clutter = "-" if pd.isna(r["clutter_dist_at_end_cm"]) else f"{r['clutter_dist_at_end_cm']:.1f}"
        lines.append(f"| {r['maze']} | {r['seed']} | {r['end_s']:.1f} | {'yes' if r['warned'] else 'NO'} "
                     f"| {first} | {margin} | {r['clearance_at_end_cm']:.1f} | {clutter} |")
    warned = collided[collided["warned"] == True]  # noqa: E712
    if len(warned):
        margins = warned["clearance_at_first_warning_cm"] - 100 * BODY_RADIUS_M
        lines += ["",
                  f"Among the {len(warned)} collisions that were warned: median clearance at the first warning "
                  f"{warned['clearance_at_first_warning_cm'].median():.1f} cm, i.e. a median margin of "
                  f"{margins.median():.1f} cm above the {100 * BODY_RADIUS_M:.1f} cm body radius "
                  f"({margins.min():.1f}-{margins.max():.1f} cm). At full forward speed ({FORWARD_M_S:.4f} m/s) that is about "
                  f"{margins.median() / 100 / FORWARD_M_S:.1f} s to contact (range "
                  f"{margins.min() / 100 / FORWARD_M_S:.1f}-{margins.max() / 100 / FORWARD_M_S:.1f} s), against about 0.8 s for the "
                  "controller's one-wheel 90-degree pivot."]
    lines += ["", f"Collisions within {EARLY_COLLISION_S:g} s of spawn: {int(collided['early_collision'].sum())}/{len(collided)}."]

    lines += ["", "### Category counts", "", "| category | trials |", "|---|---|"]
    for cat, count in df["category"].value_counts().items():
        lines.append(f"| {cat} | {count} |")
    lines += [
        "",
        f"Target ever seen (>= 50 red pixels in the front camera): "
        f"{int((df['target_visible_frames'] > 0).sum())}/{len(df)} trials; "
        f"seen in {int(df['target_seen_frames'].sum())} of {int(df['n_frames'].sum())} logged frames.",
        f"Came within {TARGET_NEAR_M:g} m of the target (success needs 0.1 m): "
        f"{int((df['closest_to_target_m'] < TARGET_NEAR_M).sum())}/{len(df)} trials.",
        f"Perfect wall follower fits within the {CAP_S:g} s cap: "
        f"{int((df['ideal_time_s'] <= CAP_S).sum())}/{len(df)} configs.",
        "",
        "Category rules (heuristics over the logs, diagnosis only):",
        f"- collision, no warning: none of {', '.join(EVASIVE_FLAGS)} was true in the {WARNING_WINDOW_S:g} s before impact.",
        "- collision, warned: one of them was true in that window and the robot still collided.",
        f"- false collision, clutter prop: impact within {int(100 * CLUTTER_HIT_M)} cm of a decorative clutter prop's center "
        f"and no wall within {int(100 * WALL_HIT_M)} cm (checked first). Verified non-physical: the robot passes through "
        "the prop but the proximity sensors spike and trip the collision flag (eval/diagnostics/prop_collision_check).",
        f"- spin-lock: never got farther than {STALL_M:g} m from spawn and wall_ahead was true in more than "
        f"{int(100 * SPIN_LOCK_WALL_AHEAD)}% of frames.",
        f"- 'perfect wall-follower also needs more than the cap': an ideal right-hand follower needs more than {CAP_S:g} s "
        "for this (maze, seed) (eval/budget_ceiling.py).",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", default="baseline1_full_corruption_sweep")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    trials = report.load_run(args.run, wall_clock_is_timeout=False, jobs=1)
    records = {r["trial_id"]: r for r in
               (report.load_done_trial_ids(REPO_ROOT / "eval" / "results" / args.run / "summary.jsonl")).values()}
    clean = trials[trials["corruption"] == "clean"].copy()
    rows = []
    for _, t in clean.iterrows():
        rec = records[t["trial_id"]]
        merged = {**rec, **t.to_dict(), "seed": rec["seed"], "world": rec["world"],
                  "trial_csv_path": rec["trial_csv_path"]}
        rows.append(analyze_trial(merged))
    df = pd.DataFrame(rows).sort_values(["maze", "seed"]).reset_index(drop=True)
    text = render(df)
    print(text)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    return df


if __name__ == "__main__":
    main()
