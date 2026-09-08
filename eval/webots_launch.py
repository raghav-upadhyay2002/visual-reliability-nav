"""Launch one Webots trial as a subprocess with an external wall-clock
timeout and a guaranteed kill on any exit path.

maze_nav has no timeout of its own, and a trial can hang forever (the
wall-following loop-trap) -- this is the only thing that can end one.
Invokes webots-bin.exe directly (not the launcher exes) so the PID held is
the actual simulation process.
"""

import subprocess
import time
from pathlib import Path

WEBOTS_BIN_DEFAULT = r"C:\Program Files\Webots\msys64\mingw64\bin\webots-bin.exe"

KILL_REAP_TIMEOUT_S = 15


def _force_kill_tree(pid: int) -> None:
    """Best-effort hard-kill of this pid and its subtree."""
    subprocess.run(
        ["taskkill", "/F", "/T", "/PID", str(pid)],
        capture_output=True,
        text=True,
    )


def launch_trial(world_path: Path, env: dict, timeout_s: float, stdout_log_path: Path,
                  webots_bin: str = WEBOTS_BIN_DEFAULT, repo_root: Path = None,
                  on_tick=None, tick_interval_s: float = 1.0) -> dict:
    """Run one Webots trial to completion or until timeout_s elapses.
    Always returns with the process confirmed dead. Polls in
    tick_interval_s slices so on_tick(elapsed_s, timeout_s) can report
    progress; doesn't change when the trial is killed.

    Returns {timed_out, return_code, wall_clock_s}.
    """
    args = [
        webots_bin,
        "--mode=fast",
        "--batch",
        "--minimize",
        "--no-rendering",
        str(Path(world_path).resolve()),
    ]

    start = time.monotonic()
    stdout_log_path.parent.mkdir(parents=True, exist_ok=True)

    with open(stdout_log_path, "w", encoding="utf-8", errors="replace") as logf:
        proc = subprocess.Popen(
            args,
            env=env,
            cwd=str(repo_root) if repo_root else None,
            stdout=logf,
            stderr=subprocess.STDOUT,
            # Isolate from console signal delivery so only this function's
            # except-blocks decide when the child gets killed.
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
        try:
            while True:
                elapsed = time.monotonic() - start
                remaining = timeout_s - elapsed
                if remaining <= 0:
                    break
                try:
                    return_code = proc.wait(timeout=min(tick_interval_s, remaining))
                    return {
                        "timed_out": False,
                        "return_code": return_code,
                        "wall_clock_s": time.monotonic() - start,
                    }
                except subprocess.TimeoutExpired:
                    if on_tick:
                        on_tick(time.monotonic() - start, timeout_s)

            _force_kill_tree(proc.pid)
            try:
                proc.wait(timeout=KILL_REAP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                pass
            return {
                "timed_out": True,
                "return_code": None,
                "wall_clock_s": time.monotonic() - start,
            }
        except BaseException:
            # Ctrl+C or any other failure -- never leave the child running.
            _force_kill_tree(proc.pid)
            try:
                proc.wait(timeout=KILL_REAP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                pass
            raise
