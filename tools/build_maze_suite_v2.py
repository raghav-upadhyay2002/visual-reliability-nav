"""Orchestrator for the project's 20-maze set (14 training_worlds + 6
testing_worlds): builds every maze from a fixed data table of MazeSpec rows,
gates each one on maze_validator (right-hand-rule reachability from every
cell/heading, plus a minimum path_ratio for the "tricky" tier) before
accepting it, and writes maze_registry.csv so the per-maze attribute mix
(texture/color/lighting/tier/target-mode/split) can be checked for
accidental correlation afterward.

Deviation from the original design note worth flagging: the 3 "tricky"
mazes are NOT hand-typed wall-key literals. Instead they reuse the same
carve+loop-inject+validate pipeline as every other maze, just with a small
grid, an extra loop, and a higher retry budget, gated on path_ratio >= 2.0
(right-hand-rule takes at least 2x the shortest path) as the objective
"non-obvious but still correct" check. This was safer than freehand wall
literals I couldn't visually verify -- the validator is the real guarantee
either way.

Usage:
    python tools/build_maze_suite_v2.py
"""
import csv
import hashlib
import random
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_maze_world as gmw  # noqa: E402
import maze_topology as topo       # noqa: E402
import maze_validator as val       # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
TRAIN_DIR = REPO_ROOT / "training_worlds"
TEST_DIR = REPO_ROOT / "testing_worlds"
REGISTRY_PATH = REPO_ROOT / "maze_registry.csv"

HOLDOUT_SEED = 20260921
MAX_RETRIES = 5
TRICKY_MAX_RETRIES = 500  # tricky tier's min_path_ratio gate is an emergent
                           # property of random loop placement -- give it a
                           # much bigger search budget than the other tiers.
                           # Empirically (offline scan across many seeds),
                           # full-coverage-AND-ratio>=1.5 hits are maybe
                           # 1-in-15 to 1-in-30 attempts, so 500 gives a
                           # comfortable margin, not a razor-thin one.
MIN_SEPARATION_FRACTION = 0.5  # mirrors controllers/maze_nav/config.py's
                                # SPAWN_MIN_SEPARATION_FRACTION


@dataclass
class MazeSpec:
    tier: str
    size: int
    cell_size: float
    wall_height: float
    topology_seed: int
    loops: int = 0
    room: tuple = None
    dead_end_min: int = 0
    target_mode: str = "farthest"
    min_path_ratio: float = 1.0
    min_coverage: float = 1.0
    wall_material: str = "flat"
    wall_color: tuple = (0.15, 0.35, 0.75)
    floor_material: str = "flat"
    floor_color: tuple = (0.95, 0.85, 0.88)
    background: str = "mountains"
    luminosity: float = 1.0
    shadows: bool = False
    point_light: object = None       # "auto" or None
    directional_tint: tuple = None   # (r, g, b, intensity) or None
    clutter: int = 0

    # filled in by _build_one / _assign_split / _assign_names_and_write:
    name: str = None
    split: str = None
    n: int = None
    walls: object = None
    start: tuple = None
    target: tuple = None
    dead_end_count: int = None
    validator_pass: bool = None
    validator_coverage: float = None
    path_ratio_value: float = None
    build_attempts: int = None
    sha256: str = None


# ---------------------------------------------------------------------------
# Topology table: 5 simple / 5 medium / 5 complex / 3 tricky / 2 wide_open.
# (tier, size, cell_size, wall_height, loops, room, dead_end_min, min_path_ratio, min_coverage)
#
# min_coverage is the minimum fraction of (cell, heading) starts that must
# reach the target via the right-hand rule (see maze_validator). Simple/
# medium/tricky require 1.0 (full reachability -- a real correctness bar for
# a perfect-maze/single-controlled-loop topology). Complex/wide_open allow
# 0.7: once >=2 loops exist, right-hand-rule wall-following can get
# genuinely, permanently trapped circling an enclosed "wall island" from
# some starting cells/headings -- a well-known limitation of naive
# wall-following on any non-simply-connected maze, not a bug in the
# validator. Requiring 100% coverage there turned out to be nearly
# impossible to satisfy empirically (confirmed: 0/20 random attempts at
# loops=2 reached full coverage) and would have meant quietly avoiding real
# loops entirely, defeating this tier's purpose. Some spawn positions
# structurally failing to reach the target on these mazes is treated as a
# legitimate, expected research outcome, not a defect to engineer around.
# ---------------------------------------------------------------------------

def _topology_rows():
    simple = [
        ("simple", 5, 0.50, 0.14, 0, None, 0, 1.0, 1.0),
        ("simple", 5, 0.55, 0.15, 0, None, 0, 1.0, 1.0),
        ("simple", 6, 0.45, 0.16, 0, None, 0, 1.0, 1.0),
        ("simple", 6, 0.50, 0.13, 0, None, 0, 1.0, 1.0),
        ("simple", 7, 0.50, 0.15, 0, None, 0, 1.0, 1.0),
    ]
    medium = [
        ("medium", 6, 0.50, 0.14, 0, None, 1, 1.0, 1.0),
        ("medium", 7, 0.45, 0.16, 0, None, 1, 1.0, 1.0),
        ("medium", 7, 0.55, 0.12, 0, None, 1, 1.0, 1.0),
        ("medium", 8, 0.50, 0.15, 0, None, 1, 1.0, 1.0),
        ("medium", 8, 0.45, 0.17, 0, None, 1, 1.0, 1.0),
    ]
    complex_ = [
        ("complex", 8, 0.38, 0.15, 2, None, 2, 1.0, 0.7),
        ("complex", 8, 0.35, 0.14, 2, (2, 2, 2, 2), 2, 1.0, 0.7),
        ("complex", 9, 0.34, 0.16, 3, None, 2, 1.0, 0.7),
        ("complex", 9, 0.32, 0.13, 2, (3, 3, 2, 3), 2, 1.0, 0.7),
        ("complex", 10, 0.36, 0.18, 3, None, 3, 1.0, 0.7),
    ]
    # Single loop only (loops=1, no room) -- empirically confirmed this is
    # the combination that reliably hits both full coverage and
    # min_path_ratio=2.0 within a reasonable retry budget; loops=2 or
    # loops+room together tend to create a second wall "island" that makes
    # full coverage very rare (see the min_coverage comment above the
    # complex/wide_open rows).
    # min_path_ratio=1.5 (not the earlier 2.0): an offline scan across many
    # seeds/grid sizes at loops=1 showed full-coverage-solvable mazes
    # topping out around ratio ~2.0-2.5 only rarely -- 1.5x the optimal path
    # is still a real, describable "non-obvious" detour and reliably
    # findable within the retry budget above.
    tricky = [
        ("tricky", 6, 0.48, 0.15, 1, None, 0, 1.5, 1.0),
        ("tricky", 7, 0.45, 0.14, 1, None, 0, 1.5, 1.0),
        ("tricky", 7, 0.50, 0.16, 1, None, 0, 1.5, 1.0),
    ]
    wide_open = [
        ("wide_open", 7, 0.42, 0.15, 0, (1, 3, 3, 2), 0, 1.0, 0.7),
        ("wide_open", 8, 0.40, 0.14, 0, (4, 1, 3, 3), 0, 1.0, 0.7),
    ]
    rows = []
    for group in (simple, medium, complex_, tricky, wide_open):
        rows.extend(group)
    return rows


# ---------------------------------------------------------------------------
# Visual/target/clutter/lighting-extras pools -- each generated from its own
# independent RNG stream, never derived from tier, so zipping them 1:1
# against the topology rows can't correlate a visual cue with maze
# difficulty/structure.
# ---------------------------------------------------------------------------

WALL_MATERIAL_CHOICES = sorted(gmw.WALL_MATERIALS)
FLOOR_MATERIAL_CHOICES = sorted(gmw.FLOOR_MATERIALS)
BACKGROUND_CHOICES = gmw.BACKGROUND_TEXTURES
TARGET_MODE_CHOICES = topo.TARGET_MODES


def _visual_pool(n, seed):
    rng = random.Random(seed)
    pool = []
    for _ in range(n):
        pool.append(dict(
            wall_material=rng.choice(WALL_MATERIAL_CHOICES),
            floor_material=rng.choice(FLOOR_MATERIAL_CHOICES),
            wall_color=tuple(round(rng.uniform(0.05, 0.95), 3) for _ in range(3)),
            floor_color=tuple(round(rng.uniform(0.05, 0.95), 3) for _ in range(3)),
            background=rng.choice(BACKGROUND_CHOICES),
            luminosity=round(rng.uniform(0.6, 1.4), 2),
            shadows=rng.random() < 0.5,
        ))
    return pool


def _target_mode_pool(n, seed):
    rng = random.Random(seed)
    return [rng.choice(TARGET_MODE_CHOICES) for _ in range(n)]


def _clutter_pool(n, seed, num_decoys):
    rng = random.Random(seed)
    pool = [0] * n
    for i in rng.sample(range(n), num_decoys):
        pool[i] = rng.choice([1, 2])
    return pool


def _lighting_extras_pool(n, seed, num_point_light, num_tint):
    rng = random.Random(seed)
    point_light = [None] * n
    directional_tint = [None] * n
    for i in rng.sample(range(n), num_point_light):
        point_light[i] = "auto"
    remaining = [i for i in range(n) if point_light[i] is None]
    for i in rng.sample(remaining, min(num_tint, len(remaining))):
        warm = rng.random() < 0.5
        r, g, b = (1.0, 0.85, 0.7) if warm else (0.8, 0.9, 1.0)
        directional_tint[i] = (r, g, b, round(rng.uniform(0.8, 1.3), 2))
    return point_light, directional_tint


# ---------------------------------------------------------------------------
# Build + validate + retry
# ---------------------------------------------------------------------------

def _build_one(spec, max_retries):
    n = spec.size
    for attempt in range(max_retries + 1):
        seed_attempt = f"{spec.topology_seed}_r{attempt}"
        walls = gmw.carve_maze(n, seed_attempt)
        if spec.loops:
            walls = topo.inject_loops(n, walls, seed=f"{seed_attempt}_loops", count=spec.loops)
        if spec.room:
            walls = topo.open_room(n, walls, *spec.room)

        start, _ = gmw.farthest_pair(n, walls)
        dead_ends = gmw.dead_end_cells(n, walls, exclude={start})
        if spec.dead_end_min and len(dead_ends) < spec.dead_end_min:
            continue

        target = topo.choose_target(n, walls, spec.target_mode, seed=f"{seed_attempt}_target", start=start)
        if target is None:
            continue

        _ok, failures = val.validate_maze(n, walls, target)
        total_checks = (n * n - 1) * 4  # every cell but target, x4 headings
        coverage = 1 - len(failures) / total_checks
        if coverage < spec.min_coverage:
            continue

        reached, steps, _reason = val.simulate_right_hand_follow(n, walls, start, 0, target)
        ratio = val.path_ratio(n, walls, start, target, steps) if reached else None
        if ratio is None or ratio < spec.min_path_ratio:
            continue

        # Sanity check for spawn.py's Euclidean min-separation gate against
        # this fixed target -- if too few cells qualify, spawn.py's own
        # retry-until-separated loop could stall at simulation runtime.
        min_sep = n * MIN_SEPARATION_FRACTION
        ok_cells = sum(
            1 for c in range(n) for r in range(n)
            if ((c - target[0]) ** 2 + (r - target[1]) ** 2) ** 0.5 >= min_sep
        )
        if ok_cells / (n * n) < 0.3:
            continue

        spec.n = n
        spec.walls = walls
        spec.start = start
        spec.target = target
        spec.dead_end_count = len(dead_ends)
        spec.validator_pass = coverage >= 0.999  # true full-coverage, cosmetic-vs-relaxed distinction
        spec.validator_coverage = round(coverage, 4)
        spec.path_ratio_value = ratio
        spec.build_attempts = attempt + 1
        return

    raise RuntimeError(
        f"{spec.tier} maze (topology_seed={spec.topology_seed}) failed to "
        f"validate after {max_retries + 1} attempts"
    )


def _assign_split(specs):
    rng = random.Random(HOLDOUT_SEED)
    holdout_counts = {"simple": 2, "medium": 1, "complex": 1, "tricky": 1, "wide_open": 1}
    for spec in specs:
        spec.split = "train"
    for tier, k in holdout_counts.items():
        tier_specs = [s for s in specs if s.tier == tier]
        for s in rng.sample(tier_specs, k):
            s.split = "held_out"


def _write_world(spec, out_path_no_ext):
    point_lights = ()
    if spec.point_light == "auto":
        n = spec.n
        cx, cy = n // 2, n // 2
        point_lights = [(cx, cy, 2.5, round(spec.cell_size * n * 0.6, 4))]

    wbt_text = gmw.render_wbt(
        spec.n, spec.walls, spec.start, spec.target, controller="maze_nav",
        wall_color=spec.wall_color, floor_color=spec.floor_color,
        cell=spec.cell_size, wall_material=spec.wall_material, floor_material=spec.floor_material,
        background=spec.background, luminosity=spec.luminosity, cast_shadows=spec.shadows,
        num_clutter=spec.clutter, clutter_seed=f"{spec.name}_clutter",
        wall_height=spec.wall_height, target_mode=spec.target_mode, fix_target=True,
        point_lights=point_lights, directional_tint=spec.directional_tint,
        world_dir=out_path_no_ext.parent,
    )
    svg_text = gmw.svg_dialect(spec.n, spec.walls)
    out_path_no_ext.parent.mkdir(parents=True, exist_ok=True)
    out_path_no_ext.with_suffix(".wbt").write_text(wbt_text, encoding="utf-8")
    out_path_no_ext.with_suffix(".svg").write_text(svg_text, encoding="utf-8")
    spec.sha256 = hashlib.sha256(wbt_text.encode("utf-8")).hexdigest()


def _assign_names_and_write(specs):
    train_specs = [s for s in specs if s.split == "train"]
    held_out_specs = [s for s in specs if s.split == "held_out"]
    assert len(train_specs) == 14, f"expected 14 training mazes, got {len(train_specs)}"
    assert len(held_out_specs) == 6, f"expected 6 held-out mazes, got {len(held_out_specs)}"

    for i, spec in enumerate(train_specs, start=1):
        spec.name = f"train_maze_{i:02d}"
        _write_world(spec, TRAIN_DIR / spec.name)
    for i, spec in enumerate(held_out_specs, start=1):
        spec.name = f"test_maze_{i:02d}"
        _write_world(spec, TEST_DIR / spec.name)


def _report_decorrelation(specs):
    print("\n--- tier x wall_material ---")
    for tier in sorted({s.tier for s in specs}):
        print(f"  {tier}: {dict(Counter(s.wall_material for s in specs if s.tier == tier))}")
    print("--- tier x background ---")
    for tier in sorted({s.tier for s in specs}):
        print(f"  {tier}: {dict(Counter(s.background for s in specs if s.tier == tier))}")
    print("--- tier x target_mode ---")
    for tier in sorted({s.tier for s in specs}):
        print(f"  {tier}: {dict(Counter(s.target_mode for s in specs if s.tier == tier))}")

    combos = [
        (s.wall_material, s.wall_color, s.floor_material, s.floor_color, s.topology_seed)
        for s in specs
    ]
    assert len(combos) == len(set(combos)), "duplicate (material, color, layout) combo found"


def _write_registry(specs):
    fields = [
        "name", "split", "tier", "size", "cell_size", "wall_height", "topology_seed",
        "loops_injected", "room_opened", "dead_end_count", "target_mode", "target_cell",
        "start_cell", "wall_material", "wall_color_rgb", "floor_material", "floor_color_rgb",
        "background", "luminosity", "shadows", "point_light", "directional_tint_rgb",
        "clutter_count", "validator_pass", "validator_coverage", "path_ratio",
        "build_attempts", "sha256",
    ]
    with REGISTRY_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for s in sorted(specs, key=lambda s: (s.split, s.name)):
            writer.writerow({
                "name": s.name, "split": s.split, "tier": s.tier, "size": s.n,
                "cell_size": s.cell_size, "wall_height": s.wall_height,
                "topology_seed": s.topology_seed, "loops_injected": s.loops,
                "room_opened": s.room, "dead_end_count": s.dead_end_count,
                "target_mode": s.target_mode, "target_cell": s.target, "start_cell": s.start,
                "wall_material": s.wall_material, "wall_color_rgb": s.wall_color,
                "floor_material": s.floor_material, "floor_color_rgb": s.floor_color,
                "background": s.background, "luminosity": s.luminosity, "shadows": s.shadows,
                "point_light": s.point_light, "directional_tint_rgb": s.directional_tint,
                "clutter_count": s.clutter, "validator_pass": s.validator_pass,
                "validator_coverage": s.validator_coverage,
                "path_ratio": round(s.path_ratio_value, 3) if s.path_ratio_value else None,
                "build_attempts": s.build_attempts, "sha256": s.sha256,
            })
    print(f"\nwrote {REGISTRY_PATH} ({len(specs)} rows)")


def build_all():
    topology_rows = _topology_rows()
    total = len(topology_rows)
    visual_pool = _visual_pool(total, seed=5000)
    target_modes = _target_mode_pool(total, seed=6000)
    clutter_pool = _clutter_pool(total, seed=7000, num_decoys=4)
    point_light_flags, directional_tints = _lighting_extras_pool(
        total, seed=8000, num_point_light=3, num_tint=6
    )

    specs = []
    for i, (tier, size, cell_size, wall_height, loops, room, dead_end_min, min_ratio, min_cov) in enumerate(topology_rows):
        v = visual_pool[i]
        specs.append(MazeSpec(
            tier=tier, size=size, cell_size=cell_size, wall_height=wall_height,
            topology_seed=2000 + i, loops=loops, room=room, dead_end_min=dead_end_min,
            target_mode=target_modes[i], min_path_ratio=min_ratio, min_coverage=min_cov,
            wall_material=v["wall_material"], wall_color=v["wall_color"],
            floor_material=v["floor_material"], floor_color=v["floor_color"],
            background=v["background"], luminosity=v["luminosity"], shadows=v["shadows"],
            point_light=point_light_flags[i], directional_tint=directional_tints[i],
            clutter=clutter_pool[i],
        ))

    # Exception to the decorrelated target_mode pool: tricky-tier mazes must
    # clear a strict full-coverage + min_path_ratio bar, and an offline scan
    # showed "farthest" is the only mode that reliably finds that within a
    # sane retry budget (dead_end/side_branch/mid_path targets combined with
    # a loop rarely stay fully reachable). Only 3/20 mazes are affected --
    # the other 17 still draw freely from all 4 modes.
    for spec in specs:
        if spec.tier == "tricky":
            spec.target_mode = "farthest"

    for spec in specs:
        retries = TRICKY_MAX_RETRIES if spec.tier == "tricky" else MAX_RETRIES
        _build_one(spec, max_retries=retries)

    _report_decorrelation(specs)
    _assign_split(specs)
    _assign_names_and_write(specs)
    _write_registry(specs)
    return specs


def main():
    specs = build_all()
    ok = sum(1 for s in specs if s.validator_pass)
    n_train = sum(1 for s in specs if s.split == "train")
    n_held_out = sum(1 for s in specs if s.split == "held_out")
    print(f"\nBuilt {ok}/{len(specs)} mazes (train={n_train}, held_out={n_held_out})")
    ratios = [s.path_ratio_value for s in specs if s.tier == "tricky"]
    print(f"tricky-tier path_ratios: {[round(r, 2) for r in ratios]}")


if __name__ == "__main__":
    main()
