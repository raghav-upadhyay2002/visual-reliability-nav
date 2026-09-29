"""Generate the train / validation / sealed-test maze suite under worlds/.

Everything is deterministic from --master-seed, so the suite (and its checksums) can be regenerated and
verified. Each world gets its own maze layout, size, wall/floor colors and materials, skybox, light level and
shadows. Wall and floor colors are rejected unless they are clearly separable (CIELAB distance) and neither is
close to the target's red, so a vision-only method is never handed a maze whose walls and floor look alike
(the maze 6/7/11 problem in the legacy set). No clutter props: they were not physical but tripped the collision
flag, and the difficulty axis here is the visual corruption, not maze decoration.

Splits (defaults):
  train         sizes 4-7,  12 mazes each        -> 48
  val           sizes 4-8,   4 mazes each        -> 20
  sealed_test   sizes 4-8,   4 each, plus 9 and 10 (3 each)  -> 26   (larger than anything trained on)

The sealed set is for the final evaluation only: run_eval.py refuses it without --final, and --verify checks
every file against the checksums in worlds/manifest.json.

    python tools/make_world_suite.py                 # generate (refuses to overwrite a differing sealed world)
    python tools/make_world_suite.py --verify        # check every world against the manifest, generate nothing
"""

import argparse
import colorsys
import hashlib
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_maze_world as g  # noqa: E402

WORLDS_DIR = REPO_ROOT / "worlds"
MANIFEST = WORLDS_DIR / "manifest.json"

DEFAULT_MASTER_SEED = 20260919
SPLITS = {
    # split -> {maze size: how many}
    "train": {4: 12, 5: 12, 6: 12, 7: 12},
    "val": {4: 4, 5: 4, 6: 4, 7: 4, 8: 4},
    "sealed_test": {4: 4, 5: 4, 6: 4, 7: 4, 8: 4, 9: 3, 10: 3},
}
PREFIX = {"train": "tr", "val": "va", "sealed_test": "te"}

MIN_LAB_DISTANCE = 40.0          # wall vs floor, CIELAB Delta-E (76)
MIN_VALUE_GAP = 0.12             # and a brightness gap, so it survives desaturating corruptions somewhat
RED_HUE_BAND = 0.07              # keep wall and floor hues this far (in turns) from red, the target color
LUMINOSITY_RANGE = (0.8, 1.2)
WALL_MATERIALS = ["flat", "flat", "matte_paint", "glossy_paint", "scuffed_plastic", "plastic_rough", "fabric"]
FLOOR_MATERIALS = ["flat", "flat", "matte_paint", "glossy_paint", "carpet_wooly", "carpet_synthetic", "carpet_pattern"]


def lab(rgb):
    arr = np.array([[rgb]], dtype=np.float32)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2Lab)[0, 0]


def hue_far_from_red(h):
    return min(h, 1.0 - h) > RED_HUE_BAND


def sample_colors(rng):
    """(wall_rgb, floor_rgb) that are clearly separable and not red."""
    for _ in range(1000):
        wh = rng.random()
        fh = rng.random()
        if not (hue_far_from_red(wh) and hue_far_from_red(fh)):
            continue
        wall = colorsys.hsv_to_rgb(wh, rng.uniform(0.35, 0.95), rng.uniform(0.35, 0.9))
        floor = colorsys.hsv_to_rgb(fh, rng.uniform(0.05, 0.75), rng.uniform(0.3, 0.95))
        value_gap = abs(max(wall) - max(floor))
        if float(np.linalg.norm(lab(wall) - lab(floor))) >= MIN_LAB_DISTANCE and value_gap >= MIN_VALUE_GAP:
            return tuple(round(c, 3) for c in wall), tuple(round(c, 3) for c in floor)
    raise RuntimeError("could not sample separable wall/floor colors")


def world_spec(master_seed, split, size, index):
    rng = random.Random(f"{master_seed}/{split}/{size}/{index}")
    wall, floor = sample_colors(rng)
    return {
        "split": split, "size": size, "index": index,
        "name": f"{PREFIX[split]}_n{size:02d}_{index:02d}",
        "maze_seed": rng.randrange(2 ** 31),
        "wall_color": wall, "floor_color": floor,
        "wall_material": rng.choice(WALL_MATERIALS), "floor_material": rng.choice(FLOOR_MATERIALS),
        "background": rng.choice(g.BACKGROUND_TEXTURES),
        "luminosity": round(rng.uniform(*LUMINOSITY_RANGE), 2),
        "shadows": rng.random() < 0.5,
    }


def render_world(spec):
    n = spec["size"]
    walls = g.carve_maze(n, spec["maze_seed"])
    start, target = g.farthest_pair(n, walls)
    wbt = g.render_wbt(
        n, walls, start, target, controller="maze_nav",
        wall_color=tuple(spec["wall_color"]), floor_color=tuple(spec["floor_color"]),
        wall_material=spec["wall_material"], floor_material=spec["floor_material"],
        background=spec["background"], luminosity=spec["luminosity"], cast_shadows=spec["shadows"], num_clutter=0,
        world_dir=WORLDS_DIR / spec["split"])
    return wbt, g.svg_dialect(n, walls)


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_all(master_seed):
    out = []
    for split, sizes in SPLITS.items():
        for size, count in sizes.items():
            for index in range(count):
                spec = world_spec(master_seed, split, size, index)
                wbt, svg = render_world(spec)
                spec["sha256"] = sha256(wbt)
                out.append((spec, wbt, svg))
    return out


def verify():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    bad = []
    for spec in manifest["worlds"]:
        path = WORLDS_DIR / spec["split"] / f"{spec['name']}.wbt"
        if not path.exists():
            bad.append((spec["name"], "missing"))
        elif sha256(path.read_text(encoding="utf-8")) != spec["sha256"]:
            bad.append((spec["name"], "checksum differs"))
    if bad:
        print(f"VERIFY FAILED for {len(bad)} world(s):")
        for name, why in bad:
            print(f"  {name}: {why}")
        return 1
    counts = {}
    for spec in manifest["worlds"]:
        counts[spec["split"]] = counts.get(spec["split"], 0) + 1
    print(f"verified {len(manifest['worlds'])} worlds against {MANIFEST.name}: {counts}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--master-seed", type=int, default=DEFAULT_MASTER_SEED)
    parser.add_argument("--verify", action="store_true", help="check worlds against the manifest; generate nothing")
    args = parser.parse_args()
    if args.verify:
        sys.exit(verify())

    worlds = build_all(args.master_seed)

    if MANIFEST.exists():  # never silently change a sealed world that already exists
        old = {w["name"]: w for w in json.loads(MANIFEST.read_text(encoding="utf-8"))["worlds"]}
        changed = [s["name"] for s, _, _ in worlds
                   if s["split"] == "sealed_test" and s["name"] in old and old[s["name"]]["sha256"] != s["sha256"]]
        if changed:
            print(f"Refusing to overwrite {len(changed)} sealed world(s) whose content would change: {changed[:5]} ...",
                  file=sys.stderr)
            sys.exit(2)

    for spec, wbt, svg in worlds:
        folder = WORLDS_DIR / spec["split"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{spec['name']}.wbt").write_text(wbt, encoding="utf-8")
        (folder / f"{spec['name']}.svg").write_text(svg, encoding="utf-8")

    MANIFEST.write_text(json.dumps({
        "master_seed": args.master_seed,
        "min_lab_distance": MIN_LAB_DISTANCE,
        "note": "sealed_test is for the final evaluation only (run_eval.py needs --final); "
                "verify with: python tools/make_world_suite.py --verify",
        "worlds": [s for s, _, _ in worlds],
    }, indent=1), encoding="utf-8")
    counts = {}
    for spec, _, _ in worlds:
        counts[spec["split"]] = counts.get(spec["split"], 0) + 1
    print(f"wrote {len(worlds)} worlds under {WORLDS_DIR}: {counts}")


if __name__ == "__main__":
    main()
