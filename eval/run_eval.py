"""Automated evaluation pipeline: sweeps the maze_nav controller across
(world x corruption x severity x seed) combinations, headless, unattended.

Quick start:

    python eval/run_eval.py --dry-run --timeout 180
    python eval/run_eval.py --world-set train --corruptions clean --num-seeds 2 \
        --timeout 180 --max-trials 6 --run-name smoke_test
"""

import argparse
import datetime
import glob
import os
import random
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CONTROLLER_DIR = REPO_ROOT / "controllers" / "maze_nav"

sys.path.insert(0, str(CONTROLLER_DIR))
import corruption  # noqa: E402  (needs sys.path set up first)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep import generate_trials  # noqa: E402
from summary import (  # noqa: E402
    load_done_trial_ids,
    classify_trial,
    build_summary_record,
    build_recovered_record,
    append_summary,
)
from webots_launch import launch_trial, WEBOTS_BIN_DEFAULT  # noqa: E402

WEBOTS_PROCESS_NAMES = {"webots-bin.exe", "webotsw.exe", "webots.exe"}


def find_running_webots_pids():
    result = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True
    )
    hits = []
    for line in result.stdout.splitlines():
        # tasklist's CSV output looks like: "webots.exe","1234","Console","1","50,000 K"
        # -- split on "," and strip the surrounding quotes off each piece
        parts = []
        for piece in line.split('","'):
            parts.append(piece.strip('"'))
        if len(parts) >= 2 and parts[0] in WEBOTS_PROCESS_NAMES:
            hits.append((parts[0], parts[1]))
    return hits


def resolve_worlds(args):
    if args.worlds:
        resolved = []
        for pattern in args.worlds:
            p = Path(pattern)
            if p.is_dir():
                resolved.extend(sorted(p.glob("*.wbt")))
            elif any(ch in pattern for ch in "*?[]"):
                for match in sorted(glob.glob(pattern)):
                    resolved.append(Path(match))
            else:
                resolved.append(p)
        result = []
        for world in resolved:
            result.append(world.resolve())
        return result

    world_set = args.world_set
    worlds = []
    if world_set in ("train", "all"):
        worlds.extend(sorted((REPO_ROOT / "training_worlds").glob("*.wbt")))
    if world_set in ("test", "all"):
        worlds.extend(sorted((REPO_ROOT / "testing_worlds").glob("*.wbt")))
    result = []
    for world in worlds:
        result.append(world.resolve())
    return result


DEFAULT_SEEDS = ("canonical", "swapped", "start1", "start2", "start3")


def resolve_seeds(args):
    if args.seeds:
        return list(args.seeds)
    if args.num_seeds is None:
        return list(DEFAULT_SEEDS)
    seeds = []
    for i in range(args.num_seeds):
        seeds.append(str(args.seed_start + i))
    return seeds


def build_env(trial, trial_csv_path, sim_timeout_s=None):
    env = os.environ.copy()
    env["MAZE_NAV_LOG_DIR"] = str(trial_csv_path.parent)
    env["MAZE_NAV_LOG_NAME"] = trial_csv_path.name
    env["MAZE_NAV_SPAWN_SEED"] = trial.seed
    env["MAZE_NAV_AUTO_QUIT"] = "1"
    if sim_timeout_s is not None:
        env["MAZE_NAV_SIM_TIMEOUT_S"] = str(sim_timeout_s)
    env["MAZE_NAV_CORRUPTION"] = trial.corruption
    # read_corruption_config() int()-casts this unconditionally, even for 'clean'
    if trial.severity is None:
        env["MAZE_NAV_CORRUPTION_SEVERITY"] = "1"
    else:
        env["MAZE_NAV_CORRUPTION_SEVERITY"] = str(trial.severity)
    return env


def print_progress(elapsed_s, timeout_s, label):
    """Redraws this one line in place instead of printing Webots' own
    console output (already captured separately)."""
    # turn the seconds we've waited and the seconds left into short numbers
    # like "12.3s / 180s elapsed (167.7s left)"
    seconds_left = timeout_s - elapsed_s
    print(f"\r{label} | {elapsed_s:6.1f}s / {timeout_s:.0f}s elapsed "
          f"({seconds_left:6.1f}s left)     ", end="", flush=True)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)

    world_group = parser.add_mutually_exclusive_group()
    world_group.add_argument("--world-set", choices=["train", "test", "all"], default="train")
    world_group.add_argument("--worlds", nargs="+", help="explicit .wbt files, directories, or globs")

    parser.add_argument("--corruptions", nargs="+", default=None,
                         help=f"default: all of {corruption.CORRUPTION_TYPES}")
    parser.add_argument("--severities", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    parser.add_argument("--num-seeds", type=int, default=None,
                         help="use N random numeric seeds instead of the fixed named starts")
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--seeds", nargs="+", default=None,
                         help="explicit seed list; overrides --num-seeds/--seed-start")

    parser.add_argument("--timeout", type=float, required=True,
                         help="per-trial wall-clock timeout in seconds (safety net; kills a hung trial)")
    parser.add_argument("--sim-timeout", type=float, default=240.0,
                         help="exact simulated-time cap in seconds (MAZE_NAV_SIM_TIMEOUT_S) -- "
                              "unlike --timeout, this doesn't depend on --mode=fast's variable "
                              "real-time ratio. Trial still ends early on success/collision.")

    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "eval" / "results")
    parser.add_argument("--run-name", default=None)
    parser.add_argument("--force", action="store_true", help="rerun even if already in the summary")
    parser.add_argument("--dry-run", action="store_true", help="print planned/skip/recover/run counts, launch nothing")
    parser.add_argument("--max-trials", type=int, default=None,
                         help="cap trials LAUNCHED this invocation (sweep resumes next time)")
    parser.add_argument("--shuffle", nargs="?", type=int, const=0, default=None,
                         help="randomize execution order; optional seed (default 0 if flag given with no value)")
    parser.add_argument("--jobs", type=int, default=1,
                         help="run this many Webots trials concurrently (default: 1, sequential). "
                              "Each job is a separate headless webots-bin.exe process; size to your "
                              "CPU core count, leaving headroom for the OS and this process.")
    parser.add_argument("--webots-bin", default=WEBOTS_BIN_DEFAULT)
    parser.add_argument("--allow-running-webots", action="store_true",
                         help="bypass the preflight abort on already-running Webots processes")

    return parser.parse_args()


def main():
    args = parse_args()

    if args.corruptions:
        corruptions = args.corruptions
    else:
        corruptions = list(corruption.CORRUPTION_TYPES)
    unknown = set(corruptions) - set(corruption.CORRUPTION_TYPES)
    if unknown:
        print(f"Unknown corruption type(s): {sorted(unknown)} (valid: {corruption.CORRUPTION_TYPES})", file=sys.stderr)
        sys.exit(2)

    worlds = resolve_worlds(args)
    if not worlds:
        print("No world files matched -- check --world-set/--worlds.", file=sys.stderr)
        sys.exit(2)

    seeds = resolve_seeds(args)

    trials = generate_trials(worlds, corruptions, args.severities, seeds, REPO_ROOT)

    def _supported(trial):
        if not str(trial.seed).startswith("start"):
            return True
        return f"{trial.seed}=" in Path(trial.world_path).read_text(encoding="utf-8")
    skipped = [t for t in trials if not _supported(t)]
    if skipped:
        print(f"Skipping {len(skipped)} trial(s) whose world has no fixed start '{skipped[0].seed}' "
              f"(e.g. {skipped[0].world_stem}).")
        trials = [t for t in trials if _supported(t)]

    if args.shuffle is not None:
        random.Random(args.shuffle).shuffle(trials)

    if args.run_name:
        run_name = args.run_name
    else:
        run_name = "eval_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = args.output_dir / run_name
    trials_dir = run_dir / "trials"
    logs_dir = run_dir / "logs"
    summary_path = run_dir / "summary.jsonl"

    done_ids = load_done_trial_ids(summary_path)

    print(f"Run: {run_name}  ({len(trials)} trials planned across {len(worlds)} world(s), "
          f"{len(corruptions)} corruption type(s), seeds={seeds})")

    if not args.dry_run:
        if not args.allow_running_webots:
            running = find_running_webots_pids()
            if running:
                print("Refusing to start -- Webots process(es) already running (would risk TCP port conflicts):")
                for name, pid in running:
                    print(f"  {name}  PID {pid}   -- to clear: taskkill /F /T /PID {pid}")
                print("Pass --allow-running-webots to bypass this check.", file=sys.stderr)
                sys.exit(1)

        trials_dir.mkdir(parents=True, exist_ok=True)
        logs_dir.mkdir(parents=True, exist_ok=True)

    counts = {"skip": 0, "recover": 0, "run": 0}
    launched = 0
    total = len(trials)
    summary_lock = threading.Lock()

    def append_summary_safe(record):
        with summary_lock:
            append_summary(summary_path, record)

    # Classify every trial up front (cheap, filesystem-only) so --jobs can
    # dispatch the "run" ones to a pool while skip/recover stay handled
    # inline in original order, same as the sequential path always did.
    to_run = []  # (i, trial, trial_id, trial_csv_path, stdout_log_path, label)
    for i, trial in enumerate(trials, 1):
        trial_id = trial.trial_id()
        trial_csv_path = trials_dir / f"{trial_id}.csv"
        action = classify_trial(trial_id, trial_csv_path, done_ids, args.force)

        if action == "run" and args.max_trials is not None and launched + len(to_run) >= args.max_trials:
            continue  # leave unrecorded so the next invocation picks it up

        counts[action] += 1

        if args.dry_run:
            continue

        stdout_log_path = logs_dir / f"{trial_id}.stdout.log"
        severity_text = "na" if trial.severity is None else trial.severity
        label = f"[{i}/{total}] {trial.world_stem} | {trial.corruption} sev{severity_text} | seed{trial.seed}"

        if action == "skip":
            continue

        if action == "recover":
            record = build_recovered_record(trial, run_name, trial_csv_path, stdout_log_path)
            append_summary_safe(record)
            print(f"{label} -> recovered: {record['outcome']}")
            continue

        to_run.append((trial, trial_csv_path, stdout_log_path, label))

    def run_one(item):
        trial, trial_csv_path, stdout_log_path, label = item
        env = build_env(trial, trial_csv_path, sim_timeout_s=args.sim_timeout)
        on_tick = None if args.jobs > 1 else print_progress
        result = launch_trial(
            world_path=trial.world_path,
            env=env,
            timeout_s=args.timeout,
            stdout_log_path=stdout_log_path,
            webots_bin=args.webots_bin,
            repo_root=REPO_ROOT,
            on_tick=on_tick,
            on_tick_label=label,
        )
        record = build_summary_record(trial, run_name, trial_csv_path, stdout_log_path, result,
                                      sim_timeout_s=args.sim_timeout)
        return label, record, result

    if not args.dry_run and to_run:
        if args.jobs <= 1:
            for item in to_run:
                label, record, result = run_one(item)
                append_summary_safe(record)
                launched += 1
                print(f"\r{label} -> {record['outcome']}  (wall_clock={result['wall_clock_s']:.1f}s)"
                      + " " * 20)
        else:
            print(f"Running with --jobs {args.jobs} (concurrent Webots processes)...")
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                futures = {pool.submit(run_one, item): item for item in to_run}
                for future in as_completed(futures):
                    label, record, result = future.result()
                    append_summary_safe(record)
                    launched += 1
                    print(f"[{launched}/{len(to_run)}] {label} -> {record['outcome']}  "
                          f"(wall_clock={result['wall_clock_s']:.1f}s)")

    if args.dry_run:
        dry_run_prefix = "Dry run -- "
    else:
        dry_run_prefix = ""
    launched_suffix = ""
    if not args.dry_run:
        launched_suffix = f"  (launched={launched})"
    print(f"\n{dry_run_prefix}skip={counts['skip']}  recover={counts['recover']}  run={counts['run']}{launched_suffix}")
    if not args.dry_run:
        print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()
