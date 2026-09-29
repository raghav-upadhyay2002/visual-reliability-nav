"""Generate (or convert) maze layouts for this project's Webots worlds.

Two modes:
  generate  Carve a fresh NxN perfect maze (randomized DFS) from a seed,
            emit both .svg and .wbt.
  convert   Take an existing .svg (same dialect) and emit just the .wbt.

Grid/coordinate convention:
  - NxN grid of `cell`-meter cells (--cell-size, default 0.5). SVG uses
    10-unit cells regardless of physical cell size; col/row are 0-indexed.
  - Only internal walls are emitted as Wall nodes -- the outer perimeter
    comes from RectangleArena's own boundary.
  - "e" wall (vertical, between (c,r) and (c+1,r)):
      translation (-(c+1)*cell, -(N*cell) + cell*(r+0.5), 0)
      size "WALL_THICKNESS cell WALL_HEIGHT"
  - "s" wall (horizontal, between (c,r) and (c,r+1)):
      translation (-(c+0.5)*cell, -(N*cell) + cell*(r+1), 0)
      size "cell WALL_THICKNESS WALL_HEIGHT"
  - Cell center (E-puck start / Ball target):
      x = -(c + 0.5) * cell
      y = -(N*cell) + cell*(r + 0.5)
  - RectangleArena: translation (-N*cell/2, -N*cell/2, 0), floorSize (N*cell, N*cell)
  - Viewpoint: position (arena.x - 2*cell, arena.y, 2*cell*N)
  - E-puck resting z = 0.0248092, Ball resting z = 0.030379

Appearance/environment variety (all optional, default to the original flat
look for backward compatibility):
  - --wall-material / --floor-material: pick a tinted, textured Webots
    appearance PROTO (see WALL_MATERIALS / FLOOR_MATERIALS below) instead of
    a flat PBRAppearance. The maze's wall_color/floor_color still control
    the tint, so ColorWallDetector's hue-matching keeps working the same
    way -- only the fine texture detail changes.
  - --background: one of TexturedBackground's built-in skybox/lighting
    presets (see BACKGROUND_TEXTURES).
  - --luminosity / --shadows: overall light level and whether the
    directional light casts shadows.
  - --clutter: number of small, purely decorative props (no boundingObject,
    so they can never cause a collision or register on a proximity sensor)
    placed in dead-end cells away from the start/target.

Usage:
  python tools/generate_maze_world.py generate --size 8 --seed 42 \
      --out testing_worlds/test_maze_13

  python tools/generate_maze_world.py convert --svg some_maze.svg \
      --out testing_worlds/test_maze_14 --cell-size 0.15 \
      --wall-material glossy_paint --floor-material carpet_wooly \
      --background dusk --luminosity 0.8 --shadows --clutter 2
"""
import argparse
import colorsys
import os
import random
import re
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

DEFAULT_CELL = 0.5  # meters per grid cell

# The repo's patched E-puck.proto (see the LOCAL MODIFICATION note at its top: it drops the
# translucent body-LED shell that put a thin "V" into every front-camera frame). Worlds
# reference it by a URL relative to the .wbt file, so it depends on where the world is written.
EPUCK_PROTO = Path(__file__).resolve().parents[1] / "protos" / "E-puck.proto"


def epuck_proto_ref(world_dir):
    return Path(os.path.relpath(EPUCK_PROTO, Path(world_dir).resolve())).as_posix()


WALL_THICKNESS = 0.05
WALL_HEIGHT = 0.15


# Maze representation: walls is a set of ("e", c, r) / ("s", c, r) tuples
# for every closed internal boundary; passages are the complement.

def all_internal_walls(n):
    e = {("e", c, r) for c in range(n - 1) for r in range(n)}
    s = {("s", c, r) for c in range(n) for r in range(n - 1)}
    return e | s


def carve_maze(n, seed):
    """Randomized DFS carve -> a perfect (fully-connected, loop-free) maze.
    Returns the set of closed walls."""
    rng = random.Random(seed)
    visited = [[False] * n for _ in range(n)]

    def unvisited_neighbors(c, r):
        options = []
        if c + 1 < n and not visited[r][c + 1]:
            options.append((("e", c, r), (c + 1, r)))
        if c - 1 >= 0 and not visited[r][c - 1]:
            options.append((("e", c - 1, r), (c - 1, r)))
        if r + 1 < n and not visited[r + 1][c]:
            options.append((("s", c, r), (c, r + 1)))
        if r - 1 >= 0 and not visited[r - 1][c]:
            options.append((("s", c, r - 1), (c, r - 1)))
        return options

    start = (rng.randrange(n), rng.randrange(n))
    visited[start[1]][start[0]] = True
    stack = [start]
    open_passages = set()

    while stack:
        c, r = stack[-1]
        options = unvisited_neighbors(c, r)
        if not options:
            stack.pop()
            continue
        wall_key, nxt = rng.choice(options)
        open_passages.add(wall_key)
        visited[nxt[1]][nxt[0]] = True
        stack.append(nxt)

    return all_internal_walls(n) - open_passages


# SVG <-> wall-set

def svg_dialect(n, walls):
    dim = n * 10 + 20
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg"',
        '    xmlns:xlink="http://www.w3.org/1999/xlink"',
        f'    width="{dim}" height="{dim}" viewBox="-10 -10 {dim} {dim}">',
        '<defs>',
        '<style type="text/css"><![CDATA[',
        'line {',
        '    stroke-width: 2;',
        '}',
        ']]></style>',
        '</defs>',
    ]
    for kind, c, r in sorted(walls):
        if kind == "e":
            x = (c + 1) * 10
            lines.append(f'<line x1="{x}" y1="{r * 10}" x2="{x}" y2="{(r + 1) * 10}" stroke="green"/>')
        else:
            y = (r + 1) * 10
            lines.append(f'<line x1="{c * 10}" y1="{y}" x2="{(c + 1) * 10}" y2="{y}" stroke="red"/>')
    lines.append(f'<line x1="0" y1="0" x2="{n * 10}" y2="0"/>')
    lines.append(f'<line x1="0" y1="0" x2="0" y2="{n * 10}"/>')
    lines.append('</svg>')
    return "\n".join(lines) + "\n"


def parse_svg(path):
    """Parse an existing maze SVG (same dialect) back into (n, walls)."""
    tree = ET.parse(path)
    root = tree.getroot()
    ns = {"svg": "http://www.w3.org/2000/svg"}
    walls = set()
    max_coord = 0
    for line in root.findall(".//svg:line", ns) or root.findall(".//line"):
        stroke = line.get("stroke")
        if not stroke:
            continue  # unstyled border-decoration line, not a wall
        x1, y1, x2, y2 = (float(line.get(a)) for a in ("x1", "y1", "x2", "y2"))
        max_coord = max(max_coord, x1, y1, x2, y2)
        if stroke == "green":  # vertical -> "e" wall
            if x1 != x2:
                raise ValueError(f"green line not vertical: {line.attrib}")
            c = round(x1 / 10) - 1
            r = round(min(y1, y2) / 10)
            walls.add(("e", c, r))
        elif stroke == "red":  # horizontal -> "s" wall
            if y1 != y2:
                raise ValueError(f"red line not horizontal: {line.attrib}")
            r = round(y1 / 10) - 1
            c = round(min(x1, x2) / 10)
            walls.add(("s", c, r))
    n = round(max_coord / 10)
    return n, walls


# Grid geometry helpers (shared by WBT rendering + start/target placement)

def cell_x(c, cell):
    return -(c + 0.5) * cell


def cell_y(n, r, cell):
    return -(n * cell) + cell * (r + 0.5)


def e_wall_translation(n, c, r, cell):
    return (-(c + 1) * cell, cell_y(n, r, cell), 0)


def s_wall_translation(n, c, r, cell):
    return (cell_x(c, cell), -(n * cell) + cell * (r + 1), 0)


def open_neighbors(n, walls, c, r):
    """Grid cells reachable from (c, r) through an open passage."""
    candidates = (
        (("e", c, r), (c + 1, r)),
        (("e", c - 1, r), (c - 1, r)),
        (("s", c, r), (c, r + 1)),
        (("s", c, r - 1), (c, r - 1)),
    )
    result = []
    for wall_key, (nc, nr) in candidates:
        if 0 <= nc < n and 0 <= nr < n and wall_key not in walls:
            result.append((nc, nr))
    return result


def bfs_from(n, walls, start):
    """Grid-step distance from `start` to every reachable cell, as a dict."""
    dist = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nb in open_neighbors(n, walls, *cur):
            if nb not in dist:
                dist[nb] = dist[cur] + 1
                q.append(nb)
    return dist


def farthest_pair(n, walls, start=(0, 0)):
    """BFS-twice over the passage graph for a long, reachable start/target
    pair. `start` anchors the first sweep (default (0, 0), the original
    behavior) -- the returned pair is (far-from-start, far-from-that)."""
    dist_from_start = bfs_from(n, walls, start)
    a = max(dist_from_start, key=dist_from_start.get)
    dist_from_a = bfs_from(n, walls, a)
    b = max(dist_from_a, key=dist_from_a.get)
    return a, b


def dead_end_cells(n, walls, exclude=()):
    """Cells with exactly one open passage -- natural spots to tuck a
    decorative prop without sitting on the main through-routes."""
    exclude = set(exclude)
    cells = []
    for r in range(n):
        for c in range(n):
            if (c, r) in exclude:
                continue
            if len(open_neighbors(n, walls, c, r)) == 1:
                cells.append((c, r))
    return cells


def offset_hue_color(base_rgb, hue_offset_turns, saturation=0.55, value=0.6):
    """A color a given hue-rotation away from `base_rgb` -- used to keep
    clutter props visually distinct from this maze's wall color (and from
    the red target) regardless of what that wall color is."""
    h, _s, _v = colorsys.rgb_to_hsv(*base_rgb)
    h = (h + hue_offset_turns) % 1.0
    return colorsys.hsv_to_rgb(h, saturation, value)


# Appearance materials -- tintable, textured Webots PROTOs (verified against
# projects/appearances/protos in the R2025a release). 'flat' keeps the
# original untextured PBRAppearance look. Every non-flat entry exposes a
# color field so the maze's wall_color/floor_color customData -- and thus
# ColorWallDetector's hue-matching -- keeps meaning the same thing; only the
# fine surface detail (texture, wood grain, plastic scuffs...) changes.
WALL_MATERIALS = {
    'flat': None,
    'glossy_paint': ('GlossyPaint', 'baseColor', ''),
    'matte_paint': ('MattePaint', 'baseColor', ''),
    'scuffed_plastic': ('ScuffedPlastic', 'colorOverride', ''),
    'plastic_rough': ('Plastic', 'colorOverride', 'type "rough"'),
    'plastic_padded': ('Plastic', 'colorOverride', 'type "padded"'),
    'fabric': ('Fabric', 'colorOverride', ''),
    # RedBricks has no colorOverride/baseColor field (fixed brick-red texture)
    # -- color_field=None tells appearance_snippet() to skip tinting. The
    # maze's wall_color customData should still be set to roughly match the
    # actual rendered brick hue for ColorWallDetector's hue-matching.
    'red_bricks': ('RedBricks', None, ''),
    'painted_wood': ('PaintedWood', 'colorOverride', ''),
    'rough_concrete': ('RoughConcrete', 'colorOverride', ''),
    'porcelain_chevron_tiles': ('PorcelainChevronTiles', 'colorOverride', ''),
}

FLOOR_MATERIALS = {
    'flat': None,
    'carpet_wooly': ('CarpetFibers', 'colorOverride', 'type "wooly"'),
    'carpet_synthetic': ('CarpetFibers', 'colorOverride', 'type "synthetic"'),
    'carpet_pattern': ('CarpetFibers', 'colorOverride', 'type "pattern"'),
    'matte_paint': ('MattePaint', 'baseColor', ''),
    'glossy_paint': ('GlossyPaint', 'baseColor', ''),
    'cement_tiles': ('CementTiles', 'colorOverride', ''),
    'parquetry': ('Parquetry', 'colorOverride', 'type "light strip"'),
}

# TexturedBackground/TexturedBackgroundLight's non-deprecated skybox presets.
BACKGROUND_TEXTURES = [
    'dusk', 'empty_office', 'entrance_hall', 'factory', 'mars',
    'noon_building_overcast', 'noon_cloudy_countryside', 'noon_park_empty',
    'mountains', 'music_hall', 'stadium', 'stadium_dry',
]

APPEARANCE_PROTO_URL = "https://raw.githubusercontent.com/cyberbotics/webots/R2025a/projects/appearances/protos/{name}.proto"


def appearance_snippet(material_key, registry, color, indent="            "):
    """WBT source for one appearance field's value -- either the original
    flat inline PBRAppearance ('flat') or a tinted textured PROTO instance."""
    if material_key not in registry:
        raise ValueError(f"unknown material {material_key!r} (expected one of {sorted(registry)})")
    entry = registry[material_key]
    r, g, b = color
    if entry is None:
        return (f"PBRAppearance {{\n"
                f"{indent}    baseColor {r} {g} {b}\n"
                f"{indent}    roughness 1\n"
                f"{indent}    metalness 0\n"
                f"{indent}}}")
    proto_name, color_field, extra = entry
    if color_field is None:
        extra_line = f"\n{indent}    {extra}" if extra else ""
        return f"{proto_name} {{{extra_line}\n{indent}}}"
    extra_line = f"\n{indent}    {extra}" if extra else ""
    return (f"{proto_name} {{\n"
            f"{indent}    {color_field} {r} {g} {b}{extra_line}\n"
            f"{indent}}}")


def required_appearance_protos(wall_material, floor_material):
    names = set()
    for key, registry in ((wall_material, WALL_MATERIALS), (floor_material, FLOOR_MATERIALS)):
        entry = registry[key]
        if entry is not None:
            names.add(entry[0])
    return sorted(names)


# WBT rendering

WBT_HEADER = """#VRML_SIM R2025a utf8
EXTERNPROTO "https://raw.githubusercontent.com/cyberbotics/webots/R2025a/projects/objects/backgrounds/protos/TexturedBackground.proto"
EXTERNPROTO "https://raw.githubusercontent.com/cyberbotics/webots/R2025a/projects/objects/backgrounds/protos/TexturedBackgroundLight.proto"
EXTERNPROTO "https://raw.githubusercontent.com/cyberbotics/webots/R2025a/projects/objects/floors/protos/RectangleArena.proto"
EXTERNPROTO "https://raw.githubusercontent.com/cyberbotics/webots/R2025a/projects/objects/apartment_structure/protos/Wall.proto"
EXTERNPROTO "{epuck_proto}"
EXTERNPROTO "https://raw.githubusercontent.com/cyberbotics/webots/R2025a/projects/objects/balls/protos/Ball.proto"
{extra_externprotos}WorldInfo {{
info [
    "Simple e-puck simulation that can be controlled with ROS2."
]
    title "ROS2 simulation of the e-puck robot"
}}
Viewpoint {{
    orientation 0 2 0 1.52
    position {vx} {vy} {vz}
    follow "e-puck"
}}
TexturedBackground {{
  texture "{background}"
  luminosity {luminosity}
}}

TexturedBackgroundLight {{
  texture "{background}"
  luminosity {luminosity}
  castShadows {cast_shadows}
}}
{directional_tint_block}
Solid {{
    children [

        RectangleArena {{
            translation {ax} {ay} 0
            rotation 1 0 0 0
            floorSize {floor_size} {floor_size}
            wallAppearance {wall_appearance}
            floorAppearance {floor_appearance}
        }}
"""

WALL_TMPL = """
		Wall {{
			translation  {x} {y}  0
			rotation 1 0 0 0
			name "wall_{c}_{r}_{kind}"
			size {sx} {sy} {sz}
			appearance {wall_appearance}
		}}
"""

# A z-rotated wall for chamfering a turn's inside corner (see
# maze_topology.compute_chamfer) -- same Wall PROTO, just with an arbitrary
# rotation instead of WALL_TMPL's fixed identity rotation.
DIAGONAL_WALL_TMPL = """
		Wall {{
			translation  {x} {y}  0
			rotation 0 0 1 {angle}
			name "wall_chamfer_{idx}"
			size {length} {thickness} {sz}
			appearance {wall_appearance}
		}}
"""

# Purely decorative -- no boundingObject/Physics, so these can never cause a
# collision or register on a proximity sensor, regardless of placement.
CLUTTER_BOX_TMPL = """
		Solid {{
			translation {x} {y} {z}
			rotation 0 0 1 {rot}
			name "clutter_box_{idx}"
			children [
				Shape {{
					appearance PBRAppearance {{
						baseColor {r} {g} {b}
						roughness 1
						metalness 0
					}}
					geometry Box {{
						size {sx} {sy} {sz}
					}}
				}}
			]
		}}
"""

CLUTTER_CYLINDER_TMPL = """
		Solid {{
			translation {x} {y} {z}
			name "clutter_cylinder_{idx}"
			children [
				Shape {{
					appearance PBRAppearance {{
						baseColor {r} {g} {b}
						roughness 1
						metalness 0
					}}
					geometry Cylinder {{
						radius {radius}
						height {height}
					}}
				}}
			]
		}}
"""

# Optional local light for "uneven, brighter-here-dimmer-there" lighting (or
# a warm/cool-tinted accent light) -- additive on top of the skybox's
# TexturedBackgroundLight, off by default.
POINT_LIGHT_TMPL = """
		PointLight {{
			attenuation {att0} {att1} {att2}
			intensity {intensity}
			color {r} {g} {b}
			location {x} {y} {z}
			radius {radius}
			castShadows FALSE
		}}
"""

# Optional tinted directional light for "color temperature" variation
# (warm vs. cool) layered over the skybox's own light -- off by default.
DIRECTIONAL_TINT_TMPL = """DirectionalLight {{
  direction {dx} {dy} {dz}
  color {r} {g} {b}
  intensity {intensity}
  castShadows FALSE
}}
"""

FOOTER_TMPL = """	]
}}
E-puck {{
  translation {ex} {ey} 0.0248092
  rotation 0 0 1 {erot}
  controller "{controller}"
  supervisor TRUE
  customData "{custom_data}"
  camera_width 256
  camera_height 192
  # Wider than the proto default (0.84 rad / ~48deg), so a bit more of each
  # side wall is visible in frame -- helps the color-fraction zone split see
  # more context, not just a narrow forward sliver. Raised again to 1.4 after
  # the color-fraction detector was found saturating near-solid-wall (~1.0)
  # for most of a trial back when cells were 0.15m. Cells are now 0.5m (see
  # DEFAULT_CELL), which changes the close-range geometry this was tuned
  # against -- still unconfirmed against a fresh run at the new scale; check
  # center_density in the CSV log actually ramps instead of saturating.
  camera_fieldOfView 1.4
  # Pitched down (positive angle around Y, per the E-puck proto's own
  # "linear camera mode" reference) so the wall/floor boundary stays in
  # frame at close range -- level-mounted, the view saturates to all-wall
  # regardless of true distance. Not yet empirically tuned to an exact angle.
  camera_rotation 0 1 0 0.3
  turretSlot [
    Camera {{
      translation 0 0.02 0
      rotation 0 0 1 1.5708
      name "camera_left"
      fieldOfView 0.84
      width 256
      height 192
    }}
    Camera {{
      translation 0 -0.02 0
      rotation 0 0 1 -1.5708
      name "camera_right"
      fieldOfView 0.84
      width 256
      height 192
    }}
  ]
}}
DEF TARGET_BALL Ball {{
  translation {tx} {ty} 0.030379
  color 1 0 0{ball_radius_field}
}}
"""


def render_clutter(n, walls, exclude, cell, num_clutter, seed, wall_color):
    """Up to `num_clutter` small decorative props (alternating box/cylinder),
    placed in dead-end cells away from `exclude` (start/target), colored a
    hue rotation away from the wall color so they read as clearly distinct
    from both the walls and the red target."""
    if num_clutter <= 0:
        return []

    candidates = dead_end_cells(n, walls, exclude=exclude)
    rng = random.Random(f"{seed}_clutter")
    rng.shuffle(candidates)
    chosen = candidates[:num_clutter]

    snippets = []
    for idx, (c, r) in enumerate(chosen):
        x, y = cell_x(c, cell), cell_y(n, r, cell)
        if idx % 2 == 0:
            box_color = offset_hue_color(wall_color, 0.36)  # ~130 degrees
            size = cell * 0.22
            snippets.append(CLUTTER_BOX_TMPL.format(
                x=round(x, 10), y=round(y, 10), z=round(size / 2, 10),
                rot=round(rng.uniform(-3.14159, 3.14159), 4), idx=idx,
                r=round(box_color[0], 4), g=round(box_color[1], 4), b=round(box_color[2], 4),
                sx=round(size, 10), sy=round(size, 10), sz=round(size, 10),
            ))
        else:
            cyl_color = offset_hue_color(wall_color, 0.62)  # ~225 degrees
            radius = cell * 0.12
            height = cell * 0.4
            snippets.append(CLUTTER_CYLINDER_TMPL.format(
                x=round(x, 10), y=round(y, 10), z=round(height / 2, 10), idx=idx,
                r=round(cyl_color[0], 4), g=round(cyl_color[1], 4), b=round(cyl_color[2], 4),
                radius=round(radius, 10), height=round(height, 10),
            ))
    return snippets


def build_custom_data(n, cell, wall_color, floor_color, target_cell=None, target_mode=None,
                       wall_height=None, valid_cells=None, spawn_pair=None, extra_starts=()):
    """Build the E-puck's customData "key=value;..." string. Extra keys are
    additive -- world_meta.py's parser stores whatever's present, so old
    consumers ignore new keys and new consumers (spawn.py's fixed-target /
    restricted-spawn support) simply find nothing on worlds that don't set
    them.

    `valid_cells`: optional list of (c, r) grid cells spawn.py should
    randomize BOTH the start and target within, instead of the full n x n
    grid -- for a maze that's a single explicit corridor path carved out of
    a larger grid (most cells off-path and fully walled off), so a random
    spawn can never land in an isolated, unreachable pocket. Encoded as
    "c:r|c:r|..." (world_meta.py's generic parser falls back to a plain
    string for a value with no top-level comma, which this deliberately
    has none of)."""
    wr, wg, wb = wall_color
    fr, fg, fb = floor_color
    parts = [
        f"grid_size={n}", f"cell_size={cell}",
        f"wall_color={wr},{wg},{wb}", f"floor_color={fr},{fg},{fb}",
    ]
    if target_cell is not None:
        parts.append(f"target_cell={target_cell[0]},{target_cell[1]}")
    if target_mode is not None:
        parts.append(f"target_mode={target_mode}")
    if wall_height is not None:
        parts.append(f"wall_height={wall_height}")
    if valid_cells is not None:
        parts.append("valid_cells=" + "|".join(f"{c}:{r}" for c, r in valid_cells))
    if spawn_pair is not None:
        # (robot_cell, ball_cell, heading_canonical, heading_swapped): used by
        # controllers/maze_nav/spawn.py for the "canonical"/"swapped" seeds.
        (sc, sr), (tc, tr), h_canon, h_swap = spawn_pair
        parts += [f"canon_start={sc},{sr}", f"canon_target={tc},{tr}",
                  f"canon_heading={h_canon}", f"swap_heading={h_swap}"]
    for i, (c, r, h) in enumerate(extra_starts, start=1):
        parts.append(f"start{i}={c},{r},{h}")
    return ";".join(parts)


def render_wbt(n, walls, start, target, controller="maze_nav", start_rotation=4.71239,
                wall_color=(0.15, 0.35, 0.75), floor_color=(0.95, 0.85, 0.88),
                cell=DEFAULT_CELL, wall_material='flat', floor_material='flat',
                background='mountains', luminosity=1.0, cast_shadows=False,
                num_clutter=0, clutter_seed=None, wall_height=WALL_HEIGHT,
                target_mode=None, fix_target=False, point_lights=(), directional_tint=None,
                ball_radius=None, valid_cells=None, chamfers=(), floor_texture=None, decoys=(), pillars=(), spawn_pair=None, extra_starts=(),
                world_dir=None):
    """`fix_target`: also bake `target_cell`/`target_mode` into customData so
    controllers/maze_nav/spawn.py holds the target fixed and only randomizes
    the start cell at eval time, instead of randomizing both every trial.
    `point_lights`: iterable of (cell_c, cell_r, intensity, radius) for
    optional local "brighter here, dimmer there" lighting.
    `directional_tint`: optional (r, g, b, intensity) for a warm/cool tinted
    DirectionalLight layered over the skybox light (color-temperature
    variation). Both default to off, so existing callers are unaffected.
    `world_dir`: the folder the .wbt will be written to (required -- the E-puck
    EXTERNPROTO is a path relative to the world file)."""
    if world_dir is None:
        raise ValueError("render_wbt needs world_dir (folder the .wbt is written to) to point at protos/E-puck.proto")
    ax = ay = round(-n * cell / 2, 10)
    floor_size = round(n * cell, 10)
    vx, vy, vz = round(ax - 2 * cell, 10), ay, round(2 * cell * n, 10)
    wr, wg, wb = wall_color
    fr, fg, fb = floor_color

    wall_appearance = appearance_snippet(wall_material, WALL_MATERIALS, wall_color)
    if floor_texture is not None:
        # A local ImageTexture (e.g. a generated checker pattern) instead of
        # a registry PROTO -- no EXTERNPROTO needed, just a plain
        # PBRAppearance pointing at a relative image path (resolved next to
        # the .wbt file, same as any other relative Webots asset URL).
        tex_url, tex_scale = floor_texture
        sx_, sy_ = tex_scale if isinstance(tex_scale, (tuple, list)) else (tex_scale, tex_scale)
        fr_, fg_, fb_ = floor_color
        floor_appearance = (
            f"PBRAppearance {{\n"
            f"                baseColor {fr_} {fg_} {fb_}\n"
            f"                baseColorMap ImageTexture {{\n"
            f"                    url [\"{tex_url}\"]\n"
            f"                }}\n"
            f"                textureTransform TextureTransform {{\n"
            f"                    scale {sx_} {sy_}\n"
            f"                }}\n"
            f"                roughness 1\n"
            f"                metalness 0\n"
            f"            }}"
        )
    else:
        floor_appearance = appearance_snippet(floor_material, FLOOR_MATERIALS, floor_color, indent="            ")

    proto_names = required_appearance_protos(wall_material, floor_material if floor_texture is None else 'flat')
    extra_externprotos = "".join(
        f'EXTERNPROTO "{APPEARANCE_PROTO_URL.format(name=name)}"\n' for name in proto_names
    )

    if directional_tint is not None:
        dr, dg, db, dintensity = directional_tint
        directional_tint_block = DIRECTIONAL_TINT_TMPL.format(
            dx=0.4, dy=0.4, dz=-1.0, r=dr, g=dg, b=db, intensity=dintensity,
        )
    else:
        directional_tint_block = ""

    out = [WBT_HEADER.format(
        vx=vx, vy=vy, vz=vz, ax=ax, ay=ay, floor_size=floor_size,
        wall_appearance=wall_appearance, floor_appearance=floor_appearance,
        extra_externprotos=extra_externprotos, background=background, epuck_proto=epuck_proto_ref(world_dir),
        luminosity=luminosity, cast_shadows="TRUE" if cast_shadows else "FALSE",
        directional_tint_block=directional_tint_block,
    )]

    # Outer-rim positions sit on RectangleArena's own boundary wall -- skip them.
    interior_walls = [(kind, c, r) for kind, c, r in walls
                       if not (kind == "e" and c == n - 1) and not (kind == "s" and r == n - 1)]

    for kind, c, r in sorted(interior_walls):
        if kind == "e":
            x, y, _ = e_wall_translation(n, c, r, cell)
            sx, sy, sz = WALL_THICKNESS, cell, wall_height
        else:
            x, y, _ = s_wall_translation(n, c, r, cell)
            sx, sy, sz = cell, WALL_THICKNESS, wall_height
        out.append(WALL_TMPL.format(x=x, y=y, c=c, r=r, kind=kind, sx=sx, sy=sy, sz=sz,
                                     wall_appearance=wall_appearance))

    for idx, (dx, dy, dlength, dangle) in enumerate(chamfers):
        out.append(DIAGONAL_WALL_TMPL.format(x=round(dx, 10), y=round(dy, 10), angle=round(dangle, 10),
                                              idx=idx, length=round(dlength, 10), thickness=WALL_THICKNESS,
                                              sz=wall_height, wall_appearance=wall_appearance))

    seed = clutter_seed if clutter_seed is not None else f"{n}x{n}_{start}_{target}"
    out.extend(render_clutter(n, walls, exclude={start, target}, cell=cell,
                               num_clutter=num_clutter, seed=seed, wall_color=wall_color))

    # Explicitly placed non-target props (collision-free, like clutter):
    # each is (col, row, "box"|"cylinder", (r, g, b)).
    for idx, (dc, dr, shape, dcolor) in enumerate(decoys):
        x, y = cell_x(dc, cell), cell_y(n, dr, cell)
        if shape == "box":
            size = cell * 0.22
            out.append(CLUTTER_BOX_TMPL.format(
                x=round(x, 10), y=round(y, 10), z=round(size / 2, 10), rot=0.0, idx=f"decoy_{idx}",
                r=dcolor[0], g=dcolor[1], b=dcolor[2],
                sx=round(size, 10), sy=round(size, 10), sz=round(size, 10)))
        else:
            radius_, height = cell * 0.12, cell * 0.4
            out.append(CLUTTER_CYLINDER_TMPL.format(
                x=round(x, 10), y=round(y, 10), z=round(height / 2, 10), idx=f"decoy_{idx}",
                r=dcolor[0], g=dcolor[1], b=dcolor[2],
                radius=round(radius_, 10), height=round(height, 10)))

    # Free-standing square posts, each (col, row, side_m), rendered as Wall
    # nodes (wall appearance) so they collide like walls and are picked up by
    # wall_geometry.collect_wall_boxes -- a plain Solid would not be.
    for idx, (pc, pr, side) in enumerate(pillars):
        out.append(WALL_TMPL.format(x=round(cell_x(pc, cell), 10), y=round(cell_y(n, pr, cell), 10),
                                     c="pillar", r=idx, kind="x", sx=side, sy=side, sz=wall_height,
                                     wall_appearance=wall_appearance))

    for light in point_lights:
        pc, pr, intensity, radius = light[:4]
        lr, lg, lb = light[4] if len(light) > 4 else (1, 1, 1)
        # z default matches the original (low, near-floor) placement for
        # backward compat; att default matches the original pure-quadratic
        # falloff. Both are overridable per-light -- a low z + pure
        # quadratic falloff is exactly what produced maze1's and (milder)
        # maze2's overexposure hot spot: raising z and/or adding a constant
        # attenuation term spreads the same intensity over a much wider
        # area instead of concentrating it directly underneath.
        z = light[5] if len(light) > 5 else wall_height * 0.8
        att = light[6] if len(light) > 6 else (0, 0, 1)
        px, py = cell_x(pc, cell), cell_y(n, pr, cell)
        out.append(POINT_LIGHT_TMPL.format(x=round(px, 10), y=round(py, 10), z=round(z, 10),
                                            intensity=intensity, radius=radius, r=lr, g=lg, b=lb,
                                            att0=att[0], att1=att[1], att2=att[2]))

    ex, ey = cell_x(start[0], cell), cell_y(n, start[1], cell)
    tx, ty = cell_x(target[0], cell), cell_y(n, target[1], cell)
    custom_data = build_custom_data(
        n, cell, wall_color, floor_color,
        target_cell=target if fix_target else None,
        target_mode=target_mode if fix_target else None,
        wall_height=wall_height,
        valid_cells=valid_cells, spawn_pair=spawn_pair, extra_starts=extra_starts,
    )
    ball_radius_field = f"\n  radius {ball_radius}" if ball_radius is not None else ""
    out.append(FOOTER_TMPL.format(ex=ex, ey=ey, erot=start_rotation, controller=controller,
                                   custom_data=custom_data, tx=tx, ty=ty,
                                   ball_radius_field=ball_radius_field))
    return "".join(out)


# CLI

def parse_cell_arg(value):
    c, r = value.split(",")
    return (int(c), int(r))


def parse_color_arg(value):
    r, g, b = value.split(",")
    return (float(r), float(g), float(b))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)

    gen = sub.add_parser("generate", help="carve a fresh maze and emit .svg + .wbt")
    gen.add_argument("--size", type=int, default=8, help="grid size NxN (default: 8, per project convention)")
    gen.add_argument("--seed", type=int, required=True, help="RNG seed, for reproducibility")

    conv = sub.add_parser("convert", help="convert an existing maze .svg to .wbt only")
    conv.add_argument("--svg", required=True, help="path to an existing maze .svg")

    for p in (gen, conv):
        p.add_argument("--out", required=True, help="output path without extension, e.g. testing_worlds/test_maze_13")
        p.add_argument("--controller", default="maze_nav")
        p.add_argument("--start", type=parse_cell_arg, default=None, help="'col,row' -- default: auto-picked far pair")
        p.add_argument("--target", type=parse_cell_arg, default=None, help="'col,row' -- default: auto-picked far pair")
        p.add_argument("--start-rotation", type=float, default=4.71239)
        p.add_argument("--wall-color", type=parse_color_arg, default=None)
        p.add_argument("--floor-color", type=parse_color_arg, default=None)
        p.add_argument("--cell-size", type=float, default=DEFAULT_CELL,
                        help=f"meters per grid cell (default: {DEFAULT_CELL})")
        p.add_argument("--wall-material", choices=sorted(WALL_MATERIALS), default="flat",
                        help="textured wall appearance PROTO (default: flat PBRAppearance, as before)")
        p.add_argument("--floor-material", choices=sorted(FLOOR_MATERIALS), default="flat",
                        help="textured floor appearance PROTO (default: flat PBRAppearance, as before)")
        p.add_argument("--background", choices=BACKGROUND_TEXTURES, default="mountains",
                        help="TexturedBackground/TexturedBackgroundLight skybox+lighting preset")
        p.add_argument("--luminosity", type=float, default=1.0, help="overall light level multiplier")
        p.add_argument("--shadows", action="store_true", help="let the directional light cast shadows")
        p.add_argument("--clutter", type=int, default=0,
                        help="number of purely decorative props (no collision geometry) tucked into dead-end cells")
        p.add_argument("--clutter-seed", default=None,
                        help="seed for clutter placement/coloring (default: derived from --out)")

    args = parser.parse_args()

    if args.mode == "generate":
        n = args.size
        walls = carve_maze(n, args.seed)
        svg_text = svg_dialect(n, walls)
    else:
        n, walls = parse_svg(args.svg)
        svg_text = None  # input file is already the source of truth

    if args.start and args.target:
        start, target = args.start, args.target
    else:
        start, target = farthest_pair(n, walls)

    wall_color = args.wall_color or (0.15, 0.35, 0.75)
    floor_color = args.floor_color or (0.95, 0.85, 0.88)
    clutter_seed = args.clutter_seed or Path(args.out).stem

    wbt_text = render_wbt(n, walls, start, target, controller=args.controller,
                           start_rotation=args.start_rotation,
                           wall_color=wall_color, floor_color=floor_color,
                           cell=args.cell_size, wall_material=args.wall_material,
                           floor_material=args.floor_material, background=args.background,
                           luminosity=args.luminosity, cast_shadows=args.shadows,
                           num_clutter=args.clutter, clutter_seed=clutter_seed,
                           world_dir=Path(args.out).parent)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if svg_text is not None:
        out.with_suffix(".svg").write_text(svg_text, encoding="utf-8")
        print(f"wrote {out.with_suffix('.svg')}")
    out.with_suffix(".wbt").write_text(wbt_text, encoding="utf-8")
    print(f"wrote {out.with_suffix('.wbt')}  (grid {n}x{n}, start {start}, target {target})")


if __name__ == "__main__":
    main()
