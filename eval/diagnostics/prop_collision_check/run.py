"""Do the decorative clutter props physically block the robot, and do they trip the collision flag?

The generator's comments say clutter props "can never cause a collision or register on a proximity
sensor", but clean trials end in `collided` with the robot 10-11 cm from a prop and no wall nearby.
This settles it in Webots, headless, in a throwaway 2 m x 2 m arena with no maze walls. The robot
drives straight at the controller's normal full speed (5 rad/s) along y = -1.25 toward x = -1.25:

  box    a clutter box built from tools/generate_maze_world.py's own CLUTTER_BOX_TMPL
  wall   a real maze Wall segment at the same place          (control: physical obstacle)
  empty  nothing there; the robot runs on to the arena wall  (control: free path)

The test controller (controllers/clutter_test) does NOT stop on contact, so we can see whether
position stalls (physically blocked) or keeps going (passes through), and what all 8 proximity
sensors read. The repo's collision flag is `any(ps > COLLISION_THRESHOLD)` (config.py, 250).

    python eval/diagnostics/prop_collision_check/run.py
"""

import math
import os
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "controllers" / "maze_nav"))
import generate_maze_world as g  # noqa: E402
from config import COLLISION_THRESHOLD  # noqa: E402

WEBOTS_BIN = r"C:\Program Files\Webots\msys64\mingw64\bin\webots-bin.exe"
OBJECT_X = -1.25          # the box / wall sits here; the arena's own wall is at x = -2.0
ARENA_WALL_X = -2.0
PASSED_THROUGH_X = -1.6   # past this x, the robot cannot have been stopped by the object
BOX_SIDE = 0.11           # generator: cell * 0.22


def make_worlds():
    (HERE / "worlds").mkdir(exist_ok=True)
    base = g.render_wbt(4, set(), start=(0, 1), target=(3, 3), controller="clutter_test",
                        start_rotation=math.pi, cell=0.5, num_clutter=0)
    marker = "\t]\n}\nE-puck {"
    assert marker in base
    box = g.CLUTTER_BOX_TMPL.format(x=OBJECT_X, y=-1.25, z=BOX_SIDE / 2, rot=0, idx=0,
                                    r=0.6, g=0.27, b=0.3492, sx=BOX_SIDE, sy=BOX_SIDE, sz=BOX_SIDE)
    wall = g.WALL_TMPL.format(x=OBJECT_X, y=-1.25, c=2, r=1, kind="e", sx=g.WALL_THICKNESS, sy=0.5,
                              sz=g.WALL_HEIGHT,
                              wall_appearance=g.appearance_snippet("flat", g.WALL_MATERIALS, (0.15, 0.35, 0.75)))
    for name, snippet in (("box", box), ("wall", wall), ("empty", "")):
        (HERE / "worlds" / f"{name}.wbt").write_text(base.replace(marker, snippet + marker, 1), encoding="utf-8")


def run_world(name, webots_bin, run_s=30):
    (HERE / "out").mkdir(exist_ok=True)
    out_csv = HERE / "out" / f"{name}.csv"
    out_csv.unlink(missing_ok=True)
    env = {**os.environ, "OUT_CSV": str(out_csv), "RUN_S": str(run_s)}
    with open(HERE / "out" / f"{name}.stdout.log", "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen([webots_bin, "--mode=fast", "--batch", "--minimize", "--no-rendering",
                                 str(HERE / "worlds" / f"{name}.wbt")],
                                env=env, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        try:
            proc.wait(timeout=240)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
            raise RuntimeError(f"{name}: Webots timed out")
    return pd.read_csv(out_csv)


def summarize(name, df):
    ps = df[[f"ps{i}" for i in range(8)]].max(axis=1)
    hit = df[ps > COLLISION_THRESHOLD]
    return {
        "world": name,
        "final_x": float(df["x"].iloc[-1]),
        "max_ps": float(ps.max()),
        "flag_first_fires": (f"t={hit['t'].iloc[0]:.2f}s at x={hit['x'].iloc[0]:.3f}" if len(hit) else "never"),
        "stopped_by_object": bool(df["x"].iloc[-1] > PASSED_THROUGH_X),
    }


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--webots-bin", default=WEBOTS_BIN)
    args = parser.parse_args()

    make_worlds()
    rows = []
    for name in ("box", "wall", "empty"):
        t0 = time.monotonic()
        rows.append(summarize(name, run_world(name, args.webots_bin)))
        print(f"ran {name} in {time.monotonic() - t0:.0f}s", flush=True)

    print(f"\nobject at x={OBJECT_X}, arena wall at x={ARENA_WALL_X}, collision flag = any ps > {COLLISION_THRESHOLD:g}\n")
    print("| world | final x | max ps | collision flag first fires | robot stopped by the object? |")
    print("|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['world']} | {r['final_x']:.3f} | {r['max_ps']:.0f} | {r['flag_first_fires']} "
              f"| {'YES' if r['stopped_by_object'] else 'no (passed through)'} |")

    box = next(r for r in rows if r["world"] == "box")
    verdict = ("clutter box is NOT physical (robot passes through) but DOES trip the collision flag -> false collision"
               if not box["stopped_by_object"] and box["flag_first_fires"] != "never" else
               "clutter box blocks the robot" if box["stopped_by_object"] else
               "clutter box neither blocks the robot nor trips the flag")
    print(f"\nverdict: {verdict}")


if __name__ == "__main__":
    main()
