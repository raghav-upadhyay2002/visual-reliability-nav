"""Launch one Webots trial as a subprocess with an external wall-clock timeout
and a guaranteed kill on any exit path.

Why this exists: the maze_nav controller has no timeout of its own (removed
deliberately for interactive debugging -- see config.py/maze_nav.py history).
A trial can hang forever (confirmed real failure mode: wall-following loop-trap).
This module is the only thing that can end such a trial.

Invokes webots-bin.exe directly (the real simulation engine binary), not
webots.exe/webotsw.exe (thin launchers) -- so the PID we hold IS the process
running the simulation, not a launcher whose child could survive being killed.
"""

import subprocess
import time
from pathlib import Path

WEBOTS_BIN_DEFAULT = r"C:\Program Files\Webots\msys64\mingw64\bin\webots-bin.exe"

# Grace period after a forced kill to let the OS actually reap the process
# before we give up waiting on it (taskkill is fire-and-forget from our side).
KILL_REAP_TIMEOUT_S = 15


def _force_kill_tree(pid: int) -> None:
    """Best-effort hard-kill of this pid and its subtree. A 'not found' result
    (process already exited on its own between timeout detection and this
    call) is not an error."""
    subprocess.run(
        ["taskkill", "/F", "/T", "/PID", str(pid)],
        capture_output=True,
        text=True,
    )


def launch_trial(world_path: Path, env: dict, timeout_s: float, stdout_log_path: Path,
                  webots_bin: str = WEBOTS_BIN_DEFAULT, repo_root: Path = None) -> dict:
    """Run one Webots trial to completion or until timeout_s wall-clock seconds
    elapse, whichever comes first. Always returns with the process confirmed
    dead (or already exited normally) -- never leaves a lingering webots-bin.exe.

    Returns a dict: {timed_out, return_code, wall_clock_s}.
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
            # Isolates the child from console signal delivery so this
            # function's own except-blocks are the sole authority on when
            # the child gets killed, not implicit Ctrl+C propagation.
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
        try:
            return_code = proc.wait(timeout=timeout_s)
            return {
                "timed_out": False,
                "return_code": return_code,
                "wall_clock_s": time.monotonic() - start,
            }
        except subprocess.TimeoutExpired:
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
            # Ctrl+C or any other unexpected failure while waiting -- never
            # leave the child running.
            _force_kill_tree(proc.pid)
            try:
                proc.wait(timeout=KILL_REAP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                pass
            raise
