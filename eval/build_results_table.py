"""Aggregate eval/results/*/summary.jsonl into a success/collision/timeout
results table (per corruption type x severity, and per maze).

Usage: python eval/build_results_table.py [run_dir ...]
Defaults to every run under eval/results/ if no run_dir given.
"""

import argparse
import glob
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_records(run_dirs):
    records = []
    for run_dir in run_dirs:
        summary_path = Path(run_dir) / "summary.jsonl"
        if not summary_path.exists():
            print(f"skip (no summary.jsonl): {run_dir}", file=sys.stderr)
            continue
        with open(summary_path) as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def sev_key(r):
    if r["corruption_type"] == "clean":
        return "clean"
    return f"sev{r['corruption_severity']}"


def pct(n, d):
    if d == 0:
        return "n/a"
    return f"{100 * n / d:.1f}%"


def key_by_corruption_type(r):
    return r["corruption_type"]


def key_by_corruption_and_severity(r):
    return (r["corruption_type"], sev_key(r))


def key_by_world(r):
    return r["world"]


def build_group_table(records, group_fn, group_label):
    groups = defaultdict(list)
    for r in records:
        groups[group_fn(r)].append(r)

    rows = []
    for key in sorted(groups):
        rs = groups[key]
        n = len(rs)

        succ = 0
        coll = 0
        timo = 0
        for r in rs:
            if r["outcome"] == "success":
                succ += 1
            elif r["outcome"] == "collided":
                coll += 1
            elif r["outcome"] == "timeout":
                timo += 1
        other = n - succ - coll - timo

        spls = []
        for r in rs:
            if r.get("spl") is not None and r["outcome"] == "success":
                spls.append(r["spl"])
        if spls:
            mean_spl = statistics.mean(spls)
        else:
            mean_spl = None

        sim_times = []
        for r in rs:
            if r.get("sim_time_s") is not None:
                sim_times.append(r["sim_time_s"])
        mean_sim_time = statistics.mean(sim_times)

        if mean_spl is None:
            mean_spl_text = "-"
        else:
            mean_spl_text = f"{mean_spl:.3f}"

        rows.append({
            "key": key, "n": n, "success": succ, "collided": coll, "timeout": timo, "other": other,
            "success_rate": pct(succ, n), "collision_rate": pct(coll, n), "timeout_rate": pct(timo, n),
            "mean_spl_on_success": mean_spl_text,
            "mean_sim_time_s": f"{mean_sim_time:.1f}",
        })
    return rows


def render_markdown(rows, headers, title):
    out = [f"### {title}", "", "| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        values = []
        for h in headers:
            values.append(str(row[h]))
        out.append("| " + " | ".join(values) + " |")
    return "\n".join(out)


def split_key_column(rows, first_column_name, second_column_name):
    """Turns each row's ("a", "b") tuple key into two separate columns."""
    new_rows = []
    for row in rows:
        first_value, second_value = row["key"]
        new_row = {first_column_name: first_value, second_column_name: second_value}
        for k, v in row.items():
            if k != "key":
                new_row[k] = v
        new_rows.append(new_row)
    return new_rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dirs", nargs="*", default=None)
    args = parser.parse_args()

    if args.run_dirs:
        run_dirs = args.run_dirs
    else:
        run_dirs = sorted(glob.glob(str(REPO_ROOT / "eval" / "results" / "*")))
    records = load_records(run_dirs)
    if not records:
        print("No records found.", file=sys.stderr)
        sys.exit(1)

    train_records = []
    test_records = []
    for r in records:
        if r["world_set"] == "train":
            train_records.append(r)
        elif r["world_set"] == "test":
            test_records.append(r)

    print(f"Loaded {len(records)} trial records from {len(run_dirs)} run dir(s) "
          f"({len(train_records)} train, {len(test_records)} test)\n")

    train_worlds = set()
    train_seeds = set()
    for r in train_records:
        train_worlds.add(r["world"])
        train_seeds.add(r["seed"])

    lines = []
    lines.append("# Baseline Controller Results: Success/Failure by Corruption Condition\n")
    lines.append(f"Aggregated from {len(train_records)} trials across "
                  f"{len(train_worlds)} training worlds "
                  f"({sorted(train_seeds)} seeds), "
                  f"baseline right-hand wall-following + gated target-seeking controller.\n")

    by_corruption = build_group_table(train_records, key_by_corruption_type, "corruption_type")
    headers1 = ["key", "n", "success", "collided", "timeout", "success_rate",
                "collision_rate", "timeout_rate", "mean_spl_on_success", "mean_sim_time_s"]
    lines.append(render_markdown(by_corruption, headers1,
                                  "By corruption type (all severities pooled)"))
    lines.append("")

    by_corr_sev = build_group_table(train_records, key_by_corruption_and_severity, "corruption_type+severity")
    rows2 = split_key_column(by_corr_sev, "corruption_type", "severity")
    headers2 = ["corruption_type", "severity", "n", "success", "collided", "timeout",
                "success_rate", "collision_rate", "timeout_rate", "mean_spl_on_success", "mean_sim_time_s"]
    lines.append(render_markdown(rows2, headers2, "By corruption type x severity"))
    lines.append("")

    by_maze = build_group_table(train_records, key_by_world, "world")
    headers3 = ["key", "n", "success", "collided", "timeout", "success_rate",
                "collision_rate", "timeout_rate", "mean_spl_on_success", "mean_sim_time_s"]
    lines.append(render_markdown(by_maze, headers3, "By maze (all corruptions/severities pooled)"))
    lines.append("")

    if test_records:
        by_corr_sev_test = build_group_table(test_records, key_by_corruption_and_severity, "corruption_type+severity")
        rows4 = split_key_column(by_corr_sev_test, "corruption_type", "severity")
        lines.append(render_markdown(rows4, headers2, "Testing worlds: by corruption type x severity"))
        lines.append("")

    report = "\n".join(lines)
    print(report)

    out_path = REPO_ROOT / "RESULTS.md"
    out_path.write_text(report + "\n", encoding="utf-8")
    print(f"\nWritten to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
