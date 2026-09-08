"""Aggregate completed eval/results/*/summary.jsonl runs into the
success/collision/timeout results table (per corruption type x severity,
and per maze) requested by the advisor's plan item 5.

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
    return "clean" if r["corruption_type"] == "clean" else f"sev{r['corruption_severity']}"


def pct(n, d):
    return f"{100 * n / d:.1f}%" if d else "n/a"


def build_group_table(records, group_fn, group_label):
    groups = defaultdict(list)
    for r in records:
        groups[group_fn(r)].append(r)

    rows = []
    for key in sorted(groups):
        rs = groups[key]
        n = len(rs)
        succ = sum(1 for r in rs if r["outcome"] == "success")
        coll = sum(1 for r in rs if r["outcome"] == "collided")
        timo = sum(1 for r in rs if r["outcome"] == "timeout")
        other = n - succ - coll - timo
        spls = [r["spl"] for r in rs if r.get("spl") is not None and r["outcome"] == "success"]
        mean_spl = statistics.mean(spls) if spls else None
        mean_sim_time = statistics.mean(r["sim_time_s"] for r in rs if r.get("sim_time_s") is not None)
        rows.append({
            "key": key, "n": n, "success": succ, "collided": coll, "timeout": timo, "other": other,
            "success_rate": pct(succ, n), "collision_rate": pct(coll, n), "timeout_rate": pct(timo, n),
            "mean_spl_on_success": f"{mean_spl:.3f}" if mean_spl is not None else "-",
            "mean_sim_time_s": f"{mean_sim_time:.1f}",
        })
    return rows


def render_markdown(rows, headers, title):
    out = [f"### {title}", "", "| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(row[h]) for h in headers) + " |")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dirs", nargs="*", default=None)
    args = parser.parse_args()

    run_dirs = args.run_dirs or sorted(glob.glob(str(REPO_ROOT / "eval" / "results" / "*")))
    records = load_records(run_dirs)
    if not records:
        print("No records found.", file=sys.stderr)
        sys.exit(1)

    train_records = [r for r in records if r["world_set"] == "train"]
    test_records = [r for r in records if r["world_set"] == "test"]

    print(f"Loaded {len(records)} trial records from {len(run_dirs)} run dir(s) "
          f"({len(train_records)} train, {len(test_records)} test)\n")

    lines = []
    lines.append("# Baseline Controller Results: Success/Failure by Corruption Condition\n")
    lines.append(f"Aggregated from {len(train_records)} trials across "
                  f"{len({r['world'] for r in train_records})} training worlds "
                  f"({sorted({r['seed'] for r in train_records})} seeds), "
                  f"baseline right-hand wall-following + gated target-seeking controller.\n")

    by_corruption = build_group_table(
        train_records, lambda r: r["corruption_type"], "corruption_type"
    )
    headers1 = ["key", "n", "success", "collided", "timeout", "success_rate",
                "collision_rate", "timeout_rate", "mean_spl_on_success", "mean_sim_time_s"]
    lines.append(render_markdown(by_corruption, headers1,
                                  "By corruption type (all severities pooled)"))
    lines.append("")

    by_corr_sev = build_group_table(
        train_records, lambda r: (r["corruption_type"], sev_key(r)), "corruption_type+severity"
    )
    # re-key for readability: corruption_type / severity as two columns
    rows2 = []
    for row in by_corr_sev:
        ctype, sev = row["key"]
        new_row = {"corruption_type": ctype, "severity": sev}
        new_row.update({k: v for k, v in row.items() if k != "key"})
        rows2.append(new_row)
    headers2 = ["corruption_type", "severity", "n", "success", "collided", "timeout",
                "success_rate", "collision_rate", "timeout_rate", "mean_spl_on_success", "mean_sim_time_s"]
    lines.append(render_markdown(rows2, headers2, "By corruption type x severity"))
    lines.append("")

    by_maze = build_group_table(train_records, lambda r: r["world"], "world")
    headers3 = ["key", "n", "success", "collided", "timeout", "success_rate",
                "collision_rate", "timeout_rate", "mean_spl_on_success", "mean_sim_time_s"]
    lines.append(render_markdown(by_maze, headers3, "By maze (all corruptions/severities pooled)"))
    lines.append("")

    if test_records:
        by_corr_sev_test = build_group_table(
            test_records, lambda r: (r["corruption_type"], sev_key(r)), "corruption_type+severity"
        )
        rows4 = []
        for row in by_corr_sev_test:
            ctype, sev = row["key"]
            new_row = {"corruption_type": ctype, "severity": sev}
            new_row.update({k: v for k, v in row.items() if k != "key"})
            rows4.append(new_row)
        lines.append(render_markdown(rows4, headers2, "Testing worlds: by corruption type x severity"))
        lines.append("")

    report = "\n".join(lines)
    print(report)

    out_path = REPO_ROOT / "RESULTS.md"
    out_path.write_text(report + "\n", encoding="utf-8")
    print(f"\nWritten to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
