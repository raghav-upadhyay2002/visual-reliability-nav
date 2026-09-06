"""Automated evaluation pipeline: sweeps the maze_nav controller across
(world x corruption x severity x seed) combinations, headless, unattended.

See eval/README.md (if present) or the plan this was built from for the full
design rationale. Quick start:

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
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[0] in WEBOTS_PROCESS_NAMES:
            hits.append((parts[0], parts[1]))
    return hits


def resolve_worlds(args) -> list[Path]:
    if args.worlds:
        resolved = []
        for pattern in args.worlds:
            p = Path(pattern)
            if p.is_dir():
                resolved.extend(sorted(p.glob("*.wbt")))
            elif any(ch in pattern for ch in "*?[]"):
                resolved.extend(sorted(Path(m) for m in glob.glob(pattern)))
            else:
                resolved.append(p)
        return [w.resolve() for w in resolved]

    world_set = args.world_set
    worlds = []
    if world_set in ("train", "all"):
        worlds.extend(sorted((REPO_ROOT / "training_worlds").glob("*.wbt")))
    if world_set in ("test", "all"):
        worlds.extend(sorted((REPO_ROOT / "testing_worlds").glob("*.wbt")))
    return [w.resolve() for w in worlds]


def resolve_seeds(args) -> list[str]:
    if args.seeds:
        return list(args.seeds)
    return [str(args.seed_start + i) for i in range(args.num_seeds)]


def build_env(trial, trial_csv_path: Path) -> dict:
    env = os.environ.copy()
    env["MAZE_NAV_LOG_DIR"] = str(trial_csv_path.parent)
    env["MAZE_NAV_LOG_NAME"] = trial_csv_path.name
    env["MAZE_NAV_SPAWN_SEED"] = trial.seed
    env["MAZE_NAV_AUTO_QUIT"] = "1"
    env["MAZE_NAV_CORRUPTION"] = trial.corruption
    # corruption.read_corruption_config() int()-casts this unconditionally,
    # even for 'clean' -- must always be a valid integer string.
    env["MAZE_NAV_CORRUPTION_SEVERITY"] = str(trial.severity if trial.severity is not None else 1)
    return env


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)

    world_group = parser.add_mutually_exclusive_group()
    world_group.add_argument("--world-set", choices=["train", "test", "all"], default="train")
    world_group.add_argument("--worlds", nargs="+", help="explicit .wbt files, directories, or globs")

    parser.add_argument("--corruptions", nargs="+", default=None,
                         help=f"default: all of {corruption.CORRUPTION_TYPES}")
    parser.add_argument("--severities", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    parser.add_argument("--num-seeds", type=int, default=3)
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--seeds", nargs="+", default=None,
                         help="explicit seed list; overrides --num-seeds/--seed-start")

    parser.add_argument("--timeout", type=float, required=True,
                         help="per-trial wall-clock timeout in seconds (required -- see plan for why there's no default)")

    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "eval" / "results")
    parser.add_argument("--run-name", default=None)
    parser.add_argument("--force", action="store_true", help="rerun even if already in the summary")
    parser.add_argument("--dry-run", action="store_true", help="print planned/skip/recover/run counts, launch nothing")
    parser.add_argument("--max-trials", type=int, default=None,
                         help="cap trials LAUNCHED this invocation (sweep resumes next time)")
    parser.add_argument("--shuffle", nargs="?", type=int, const=0, default=None,
                         help="randomize execution order; optional seed (default 0 if flag given with no value)")
    parser.add_argument("--webots-bin", default=WEBOTS_BIN_DEFAULT)
    parser.add_argument("--allow-running-webots", action="store_true",
                         help="bypass the preflight abort on already-running Webots processes")

    return parser.parse_args()


def main():
    args = parse_args()

    corruptions = args.corruptions or list(corruption.CORRUPTION_TYPES)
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

    if args.shuffle is not None:
        random.Random(args.shuffle).shuffle(trials)

    run_name = args.run_name or ("eval_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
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

    for i, trial in enumerate(trials, 1):
        trial_csv_path = trials_dir / f"{trial.trial_id}.csv"
        action = classify_trial(trial.trial_id, trial_csv_path, done_ids, args.force)

        if action == "run" and args.max_trials is not None and launched >= args.max_trials:
            continue  # leave unrecorded -- picked up again on the next invocation

        counts[action] += 1

        if args.dry_run:
            continue

        stdout_log_path = logs_dir / f"{trial.trial_id}.stdout.log"
        label = f"[{i}/{total}] {trial.world_stem} | {trial.corruption} sev{trial.severity or 'na'} | seed{trial.seed}"

        if action == "skip":
            continue

        if action == "recover":
            record = build_recovered_record(trial, run_name, trial_csv_path, stdout_log_path)
            append_summary(summary_path, record)
            print(f"{label} -> recovered: {record['outcome']}")
            continue

        # action == "run" -- ticks (~1/s, see webots_launch.launch_trial) redraw
        # this single line in place instead of printing Webots' own console
        # output (already captured separately in stdout_log_path).
        def on_tick(elapsed_s, timeout_s, label=label):
            print(f"\r{label} | {elapsed_s:6.1f}s / {timeout_s:.0f}s elapsed "
                  f"({timeout_s - elapsed_s:6.1f}s left)     ", end="", flush=True)

        env = build_env(trial, trial_csv_path)
        result = launch_trial(
            world_path=trial.world_path,
            env=env,
            timeout_s=args.timeout,
            stdout_log_path=stdout_log_path,
            webots_bin=args.webots_bin,
            repo_root=REPO_ROOT,
            on_tick=on_tick,
        )
        record = build_summary_record(trial, run_name, trial_csv_path, stdout_log_path, result)
        append_summary(summary_path, record)
        launched += 1
        print(f"\r{label} -> {record['outcome']}  (wall_clock={result['wall_clock_s']:.1f}s)"
              + " " * 20)

    print(f"\n{'Dry run -- ' if args.dry_run else ''}"
          f"skip={counts['skip']}  recover={counts['recover']}  run={counts['run']}"
          + (f"  (launched={launched})" if not args.dry_run else ""))
    if not args.dry_run:
        print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()
