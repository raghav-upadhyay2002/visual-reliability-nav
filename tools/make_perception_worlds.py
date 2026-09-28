"""Generate worlds for collecting segmentation training labels.

Writes ONLY into perception_worlds/ (refuses training_worlds/ and
testing_worlds/). Each world is a fresh random maze from
tools/generate_maze_world.py (so its layout is not one of the 20 navigation
mazes), with randomized wall/floor colors and materials, lighting, background,
cell size and clutter. After generating, it adds two RangeFinders to the
E-puck's turretSlot, aligned with the front camera and the right camera, and
sets the controller to collect_labels. generate_maze_world.py itself is not
modified.

Color "looks" are sampled on purpose so the model does not learn the current
shortcut (saturated wall vs. grey floor):
    distinct  saturated wall hue, low-saturation floor (like today's mazes)
    gray      low-saturation wall (white/grey/beige), any floor
    similar   floor color close to the wall color (the hard case)
    random    anything

Usage:
    python tools/make_perception_worlds.py --n 5 --dry-run     # print what it would do
    python tools/make_perception_worlds.py --n 5               # small pilot first
    python tools/make_perception_worlds.py --n 80 --start-index 5
"""

import argparse
import colorsys
import csv
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GENERATOR = REPO / 'tools' / 'generate_maze_world.py'
PROTECTED = {'training_worlds', 'testing_worlds', 'hard_case_worlds', 'worlds'}

WALL_MATERIALS = ['flat', 'glossy_paint', 'matte_paint', 'scuffed_plastic', 'plastic_rough',
                  'plastic_padded', 'fabric', 'red_bricks']
FLOOR_MATERIALS = ['flat', 'carpet_wooly', 'carpet_synthetic', 'carpet_pattern', 'matte_paint',
                   'glossy_paint', 'cement_tiles', 'parquetry']
BACKGROUNDS = ['dusk', 'empty_office', 'entrance_hall', 'factory', 'mars', 'noon_building_overcast',
               'noon_cloudy_countryside', 'noon_park_empty', 'mountains', 'music_hall', 'stadium',
               'stadium_dry']
LOOKS = [('distinct', 0.35), ('gray', 0.25), ('similar', 0.25), ('random', 0.15)]

# Inserted right after "turretSlot [". The turret slot sits at (-0.0095, 0, 0.0486)
# from the robot origin (E-puck.proto R2025a, DEF TURRET_SLOT) and the built-in
# front camera at (0.03, 0, 0.028) with rotation camera_rotation = 0 1 0 0.3,
# so the front range finder goes at (0.0395, 0, -0.0206) in slot coordinates.
# The right one copies camera_right's pose. collect_labels.py checks both.
RANGE_FINDERS = """    RangeFinder {
      translation 0.0395 0 -0.0206
      rotation 0 1 0 0.3
      name "depth_front"
      fieldOfView 1.4
      width 256
      height 192
      near 0.0055
      minRange 0.0055
      maxRange 5
    }
    RangeFinder {
      translation 0 -0.02 0
      rotation 0 0 1 -1.5708
      name "depth_right"
      fieldOfView 0.84
      width 256
      height 192
      minRange 0.01
      maxRange 5
    }
"""


def hsv(h, s, v):
    return tuple(round(c, 3) for c in colorsys.hsv_to_rgb(h % 1.0, s, v))


def sample_colors(rng, look):
    if look == 'distinct':
        wall = hsv(rng.random(), rng.uniform(0.6, 0.9), rng.uniform(0.6, 0.9))
        floor = hsv(rng.random(), rng.uniform(0.0, 0.2), rng.uniform(0.4, 0.95))
    elif look == 'gray':
        wall = hsv(rng.random(), rng.uniform(0.0, 0.15), rng.uniform(0.5, 0.95))
        floor = hsv(rng.random(), rng.uniform(0.0, 0.5), rng.uniform(0.3, 0.95))
    elif look == 'similar':
        h, s, v = rng.random(), rng.uniform(0.0, 0.8), rng.uniform(0.4, 0.9)
        wall = hsv(h, s, v)
        floor = hsv(h + rng.uniform(-0.03, 0.03), max(0.0, s + rng.uniform(-0.1, 0.1)),
                    min(1.0, max(0.2, v + rng.uniform(-0.1, 0.1))))
    else:
        wall = hsv(rng.random(), rng.random(), rng.uniform(0.3, 1.0))
        floor = hsv(rng.random(), rng.random(), rng.uniform(0.3, 1.0))
    return wall, floor


def pick_look(rng):
    r, acc = rng.random(), 0.0
    for name, p in LOOKS:
        acc += p
        if r < acc:
            return name
    return LOOKS[-1][0]


def world_params(index, base_seed):
    rng = random.Random(base_seed * 100003 + index)
    look = pick_look(rng)
    wall, floor = sample_colors(rng, look)
    return {
        'name': f'perc_{index:03d}',
        'maze_seed': base_seed * 1000 + index,
        'size': rng.choice([5, 6, 7, 8]),
        'cell_size': rng.choice([0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6]),
        'look': look,
        'wall_color': wall,
        'floor_color': floor,
        # plain materials more often, so color (not texture) stays the main variable
        'wall_material': rng.choice(['flat'] * 3 + WALL_MATERIALS[1:]),
        'floor_material': rng.choice(['flat'] * 3 + FLOOR_MATERIALS[1:]),
        'background': rng.choice(BACKGROUNDS),
        'luminosity': round(rng.uniform(0.5, 1.4), 2),
        'shadows': rng.random() < 0.5,
        'clutter': rng.randint(0, 4),
    }


def generator_cmd(p, out_stem):
    cmd = [sys.executable, str(GENERATOR), 'generate',
           '--size', str(p['size']), '--seed', str(p['maze_seed']),
           '--out', str(out_stem), '--controller', 'collect_labels',
           '--cell-size', str(p['cell_size']),
           '--wall-color', ','.join(map(str, p['wall_color'])),
           '--floor-color', ','.join(map(str, p['floor_color'])),
           '--wall-material', p['wall_material'], '--floor-material', p['floor_material'],
           '--background', p['background'], '--luminosity', str(p['luminosity']),
           '--clutter', str(p['clutter'])]
    if p['shadows']:
        cmd.append('--shadows')
    return cmd


def add_range_finders(wbt_path):
    text = wbt_path.read_text(encoding='utf-8')
    if 'name "depth_front"' in text:
        return
    marker = '  turretSlot [\n'
    if text.count(marker) != 1:
        raise RuntimeError(f'{wbt_path}: expected exactly one E-puck turretSlot block')
    wbt_path.write_text(text.replace(marker, marker + RANGE_FINDERS), encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--n', type=int, required=True, help='number of worlds to make')
    ap.add_argument('--start-index', type=int, default=0)
    ap.add_argument('--base-seed', type=int, default=7, help='changes every world; keep fixed for reproducibility')
    ap.add_argument('--out-dir', default='perception_worlds')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    out_dir = (REPO / args.out_dir).resolve()
    if out_dir.name in PROTECTED or any(part in PROTECTED for part in out_dir.relative_to(REPO).parts):
        sys.exit(f'refusing to write into {out_dir}: navigation worlds must stay untouched')
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = out_dir / 'manifest.csv'
    new_manifest = not manifest_path.exists()
    fields = ['name', 'maze_seed', 'size', 'cell_size', 'look', 'wall_color', 'floor_color', 'wall_material',
              'floor_material', 'background', 'luminosity', 'shadows', 'clutter', 'base_seed']

    rows = []
    for i in range(args.start_index, args.start_index + args.n):
        p = world_params(i, args.base_seed)
        out_stem = out_dir / p['name']
        cmd = generator_cmd(p, out_stem)
        print(' '.join(cmd) if args.dry_run else f"{p['name']}: look={p['look']} wall={p['wall_color']} "
                                                   f"floor={p['floor_color']} cell={p['cell_size']}")
        if args.dry_run:
            continue
        subprocess.run(cmd, check=True, cwd=REPO)
        add_range_finders(out_stem.with_suffix('.wbt'))
        rows.append({**p, 'wall_color': ' '.join(map(str, p['wall_color'])),
                     'floor_color': ' '.join(map(str, p['floor_color'])), 'base_seed': args.base_seed})

    if rows:
        with open(manifest_path, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            if new_manifest:
                writer.writeheader()
            writer.writerows(rows)
        print(f'wrote {len(rows)} worlds to {out_dir} (manifest: {manifest_path.name})')


if __name__ == '__main__':
    main()
