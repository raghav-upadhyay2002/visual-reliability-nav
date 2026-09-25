"""Time-budget ceiling: how long would an IDEAL right-hand wall follower need
for a given (maze, seed)? Pure cell-graph simulation -- no perception errors,
no collisions, no time lost searching for the wall -- so it is a LOWER bound on
what the existing wall-following controller could ever achieve, and therefore
an upper bound on its success rate under any time cap.

Every generated maze is a perfect maze (a tree), so the right-hand rule walks
an Euler tour of it and reaches every cell; what varies is how long that takes.

The (start, target, heading) draw mirrors spawn.randomize_spawn()'s RNG order
exactly; verify_against_log() checks that against the positions a real trial
logged, so a silent change to spawn.py can't quietly invalidate this.

    python eval/budget_ceiling.py                 # all 22 development configs
    python eval/budget_ceiling.py --caps 240 400 600 900
"""

import argparse
import math
import re
import random
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from maze_graph import read_grid_meta  # noqa: E402
from route_geometry import route_field, shortest_path_length_m  # noqa: E402

# E-puck geometry and the controller's fixed wheel command (config.WHEEL_SPEED).
WHEEL_RADIUS_M = 0.0205
AXLE_M = 0.052
WHEEL_SPEED_RAD_S = 5.0
FORWARD_M_S = WHEEL_SPEED_RAD_S * WHEEL_RADIUS_M            # both wheels at 5 rad/s
# The controller turns by driving ONE wheel (other at 0), i.e. pivoting about the stopped wheel.
PIVOT_RAD_S = FORWARD_M_S / AXLE_M
TURN_90_S = (math.pi / 2) / PIVOT_RAD_S


def spawn_draw(seed, n, min_separation_fraction=0.5):
    """(start_cell, target_cell, start_heading_rad) exactly as spawn.randomize_spawn draws them."""
    rng = random.Random(seed)
    start = (rng.randrange(n), rng.randrange(n))
    target = (rng.randrange(n), rng.randrange(n))
    while math.dist(start, target) < n * min_separation_fraction:
        target = (rng.randrange(n), rng.randrange(n))
    return start, target, rng.uniform(-math.pi, math.pi)


def _open_between(walls, n, a, b):
    (c, r), (c2, r2) = a, b
    if not (0 <= c2 < n and 0 <= r2 < n):
        return False
    if r == r2:
        return ("e", min(c, c2), r) not in walls
    return ("s", c, min(r, r2)) not in walls


def _right_hand_walk(walls, n, start, target, heading_rad):
    """(cells traversed, 90-degree turns) until the target cell is first entered."""
    # world x decreases with column and y increases with row (see tools/generate_maze_world.py)
    dc, dr = -math.cos(heading_rad), math.sin(heading_rad)
    heading = (round(dc), 0) if abs(dc) >= abs(dr) else (0, round(dr))
    cell, moves, turns = start, 0, 0
    while cell != target:
        hc, hr = heading
        options = [(-hr, hc), (hc, hr), (hr, -hc), (-hc, -hr)]  # right, straight, left, back
        for k, (oc, orr) in enumerate(options):
            nxt = (cell[0] + oc, cell[1] + orr)
            if _open_between(walls, n, cell, nxt):
                turns += {0: 1, 1: 0, 2: 1, 3: 2}[k]
                heading, cell, moves = (oc, orr), nxt, moves + 1
                break
        if moves > 10 * n * n:
            raise RuntimeError("right-hand walk did not terminate (is the maze connected?)")
    return moves, turns


def fixed_spawn(text, seed):
    """(start_cell, target_cell, heading_rad) for the named fixed seeds
    (canonical, swapped, start1..start3) read from the world's customData,
    or None for any other seed."""
    fields = dict(kv.split("=", 1) for kv in re.search(r'customData "([^"]*)"', text).group(1).split(";") if "=" in kv)
    nums = lambda key: [float(v) for v in fields[key].split(",")]  # noqa: E731
    seed = str(seed)
    if seed == "canonical":
        return tuple(int(v) for v in nums("canon_start")), tuple(int(v) for v in nums("canon_target")), nums("canon_heading")[0]
    if seed == "swapped":
        return tuple(int(v) for v in nums("canon_target")), tuple(int(v) for v in nums("canon_start")), nums("swap_heading")[0]
    if seed in fields and seed.startswith("start"):
        c, r, h = nums(seed)
        return (int(c), int(r)), tuple(int(v) for v in nums("canon_target")), h
    return None


def ideal_wall_follower(world_path, seed):
    """Ideal right-hand wall follower's cost for one (world, seed). The wall
    graph and the shortest route both come from the real wall shapes, not the
    grid wall names."""
    text = Path(world_path).read_text(encoding="utf-8")
    n, cell = read_grid_meta(text)
    walls = route_field(str(world_path)).grid_walls()
    spawn = fixed_spawn(text, seed)
    start, target, heading = spawn if spawn is not None else spawn_draw(str(seed), n)

    def xy(c, r):
        return -(c + 0.5) * cell, -(n * cell) + cell * (r + 0.5)

    moves, turns = _right_hand_walk(walls, n, start, target, heading)
    shortest_m = shortest_path_length_m(world_path, xy(*start), xy(*target))
    return {
        "start_cell": start, "target_cell": target, "cell_m": cell,
        "shortest_m": shortest_m,
        "wallfollow_cells": moves, "wallfollow_m": moves * cell, "turns": turns,
        "ideal_time_s": moves * cell / FORWARD_M_S + turns * TURN_90_S,
        "shortest_time_s": shortest_m / FORWARD_M_S,
    }


def verify_against_log(world_path, seed, first_log_row):
    """True iff the cells drawn here match the start/target a real trial logged
    (first_log_row: dict with start_x/start_y/target_x/target_y)."""
    text = Path(world_path).read_text(encoding="utf-8")
    n, cell = read_grid_meta(text)
    spawn = fixed_spawn(text, seed)
    start, target, _ = spawn if spawn is not None else spawn_draw(str(seed), n)

    def xy(c, r):
        return -(c + 0.5) * cell, -(n * cell) + cell * (r + 0.5)

    ok = True
    for (c, r), kx, ky in ((start, "start_x", "start_y"), (target, "target_x", "target_y")):
        x, y = xy(c, r)
        ok &= abs(x - float(first_log_row[kx])) < 1e-3 and abs(y - float(first_log_row[ky])) < 1e-3
    return bool(ok)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--caps", nargs="+", type=float, default=[240, 400, 600, 900])
    parser.add_argument("--seeds", nargs="+", default=["canonical", "swapped", "start1", "start2", "start3"])
    args = parser.parse_args()

    print(f"forward {FORWARD_M_S:.4f} m/s, 90-degree pivot {TURN_90_S:.2f} s (one wheel stopped)\n")
    rows = []
    for world in sorted((REPO_ROOT / "training_worlds").glob("*.wbt")):
        text = world.read_text(encoding="utf-8")
        for seed in args.seeds:
            if seed.startswith("start") and fixed_spawn(text, seed) is None:
                continue  # this world has fewer than three extra starts
            try:
                rows.append((world.stem, seed, ideal_wall_follower(world, seed)))
            except RuntimeError as exc:
                print(f"# {world.stem} seed {seed}: {exc}")
    print("| maze | seed | shortest route (m) | ideal wall-follower (m) | turns | ideal time (s) |")
    print("|---|---|---|---|---|---|")
    for stem, seed, r in rows:
        print(f"| {stem} | {seed} | {r['shortest_m']:.1f} | {r['wallfollow_m']:.1f} | {r['turns']} | {r['ideal_time_s']:.0f} |")
    times = [r["ideal_time_s"] for _, _, r in rows]
    print(f"\nideal wall-follower time: median {statistics.median(times):.0f} s, max {max(times):.0f} s "
          f"(a robot that knew the route: median {statistics.median(r['shortest_time_s'] for _, _, r in rows):.0f} s)")
    for cap in args.caps:
        fit = sum(t <= cap for t in times)
        print(f"  fits within {cap:.0f} s: {fit}/{len(times)} ({100 * fit / len(times):.0f}%)")


if __name__ == "__main__":
    main()
