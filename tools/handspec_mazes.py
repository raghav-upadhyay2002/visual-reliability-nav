"""Hand-authored maze overrides: mazes specced out by hand (exact corridor
shape, specific textures/lighting, not the procedural tier generator in
build_maze_suite_v2.py), added one at a time as they're designed.

Re-running this script regenerates ONLY the mazes listed in HAND_SPECS and
patches their rows into maze_registry.csv in place -- it never touches any
other maze, and build_maze_suite_v2.py never touches a maze listed here
(the two scripts partition the 20-maze set by name, not by re-running
order), so running either script doesn't clobber the other's output.

A HAND_SPECS key's own name decides its split -- "train_maze_NN" builds
into training_worlds/, "test_maze_NN" into testing_worlds/ (the project's
held-out set, never used for training data collection). Naming a spec
"test_maze_01" here does NOT touch training_worlds/train_maze_01 -- they're
independent slots. If a maze needs to move from one split to the other
(e.g. reassigned from train to held-out), rename its HAND_SPECS key and
manually delete the old file + prune its now-stale registry row -- this
script only patches rows for names currently in HAND_SPECS, it doesn't
detect or clean up a renamed-away slot on its own.

Usage:
    python tools/handspec_mazes.py
"""
import csv
import hashlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_maze_world as gmw  # noqa: E402
import maze_topology as topo       # noqa: E402
import maze_validator as val       # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
TRAIN_DIR = REPO_ROOT / "training_worlds"
TEST_DIR = REPO_ROOT / "testing_worlds"
REGISTRY_PATH = REPO_ROOT / "maze_registry.csv"


# ---------------------------------------------------------------------------
# maze 1: straight corridor + 2 right turns (S/Z shape), simple tier.
# Segment A: 2.0m north (4 cells) / Turn 1 (N->E) / Segment B: 1.5m east
# (3 cells) / Turn 2 (E->S) / Segment C: 1.5m south (3 cells), ball near
# the far end. Two right turns in a row is the easy case for a right-wall
# follower -- the right wall just continues around each corner -- so this
# exists purely to prove camera -> wall-follow -> find-ball works, no
# ambiguity, no branches, no loops.
#
# n=5 grid, cell=0.5m (the "medium" width the brief asked for), corridor
# path only (0,4)->(0,0)->(3,0)->(3,3); every other cell in the 5x5 grid is
# off-path and stays fully walled off -- spawn.py's `valid_cells` support
# (see controllers/maze_nav/spawn.py) keeps random start/target confined to
# the 11 path cells so a spawn can never land in one of those sealed pockets.
# "Position randomize" per the user: no fixed target here (unlike the
# tier-generated mazes' target_mode axis) -- both start and ball position
# draw randomly from the path cells every eval trial, same as the project's
# original default spawn behavior, just correctly restricted to cells that
# are actually reachable.
_MAZE1_PATH = [
    (0, 4), (0, 3), (0, 2), (0, 1), (0, 0),  # segment A, north, 2.0m
    (1, 0), (2, 0), (3, 0),                  # segment B, east, 1.5m
    (3, 1), (3, 2), (3, 3),                  # segment C, south, 1.5m
]

# maze 2: 3-turn corridor (down / right / down / right), narrow tier.
# 6 columns x 5 rows -- this codebase's grid model is square (n x n), so we
# use n=6 (the larger dimension) and simply leave row 5 unused/off-path
# (path_to_walls only renders walls touching the path, so an unused row
# just stays open, unpartitioned floor -- confirmed harmless on maze 1).
_MAZE2_PATH = [
    (0, 4), (0, 3), (0, 2),          # segment A, down
    (1, 2), (2, 2), (3, 2),          # segment B, right
    (3, 1), (3, 0),                  # segment C, down
    (4, 0), (5, 0),                  # segment D, right
]

# maze 3: S-curve with chamfered (obtuse) turns, wide tier.
_MAZE3_PATH = [
    (0, 5), (0, 4), (0, 3),  # segment A, down
    (1, 3), (2, 3),          # segment B, right
    (2, 2), (2, 1), (2, 0),  # segment C, down
]

# maze 4: single straight run + one plain sharp turn, medium tier -- the
# simplest maze yet, an easy control case at medium width.
_MAZE4_PATH = [
    (0, 3), (0, 2), (0, 1),  # segment A, down
    (1, 1), (2, 1),          # segment B, right
]

# maze 5: zigzag with alternating left/right turns, narrow tier.
_MAZE5_PATH = [
    (0, 5), (0, 4), (0, 3),  # segment A, down
    (1, 3),                  # segment B, right
    (1, 2), (1, 1),          # segment C, down
    (2, 1),                  # segment D, right
    (2, 0), (3, 0),          # segment E, down-then-right
]
# maze 6: T-junction + dead-end side branch, medium tier -- the first maze
# with a real branch (every prior maze is one linear corridor). Main stem
# runs straight down column 0 then right along row 0; the side branch forks
# off the stem's (0,2) cell and dead-ends 2 cells to the right. Two segments
# that share the junction cell (0,2), built via maze_topology's
# branching_path_to_walls (not path_to_walls, which only understands a
# single linear corridor).
_MAZE6_MAIN = [
    (0, 4), (0, 3), (0, 2), (0, 1), (0, 0),  # stem, down
    (1, 0), (2, 0), (3, 0),                  # stem, right
]
_MAZE6_BRANCH = [
    (0, 2), (1, 2), (2, 2),  # side branch off the junction, right, dead-ends
]

# maze 7: two T-junctions + two dead-end branches, wide tier, held out. Main
# stem down column 0, then right along row 0; junction A forks right off the
# stem at (0,3), junction B forks up off the row-0 continuation at (2,0).
# Both junction cells are on a grid edge (column 0 / row 0 respectively), so
# each has exactly 3 path neighbors and needs zero interior walls of its
# own -- the 4th "side" is already closed by the arena's own outer rim, same
# reasoning as maze 6's single junction. Four segments (not two, like maze 6)
# built via branching_path_to_walls; junction A is the shared cell of
# segments 1+2, junction B the shared cell of segments 3+4.
_MAZE7_MAIN_STEM = [
    (0, 5), (0, 4), (0, 3), (0, 2), (0, 1), (0, 0),  # stem, down
]
_MAZE7_BRANCH_A = [
    (0, 3), (1, 3), (2, 3),  # junction A, right, dead-ends
]
_MAZE7_MAIN_CONTINUATION = [
    (0, 0), (1, 0), (2, 0), (3, 0), (4, 0),  # continues right along row 0
]
_MAZE7_BRANCH_B = [
    (2, 0), (2, 1), (2, 2),  # junction B, up, dead-ends
]

# maze 8: S-curve with one dead-end branch, medium tier, narrow corridor.
# Unlike mazes 6/7, the junction (1,3) is an interior cell (not on a grid
# edge), so it has a real 4th side -- (2,3) is off-path, so the "e" wall
# between (1,3) and (2,3) renders as a genuine closed wall there (unlike
# mazes 6/7's edge junctions, whose 4th side comes for free from the
# arena's own rim). branching_path_to_walls handles this automatically:
# it only leaves a wall key open where a segment actually passes through
# it, so (1,3)'s three real passages stay open and everything else
# touching it (including that 4th side) closes as usual -- no special
# casing needed here versus mazes 6/7.
_MAZE8_MAIN = [
    (0, 5), (0, 4), (0, 3),          # segment A, down
    (1, 3),                          # turn 1, right, into the junction
    (1, 2), (1, 1),                  # segment C, down
    (2, 1), (2, 0), (3, 0),          # segment D, the S (right/down/right)
]
_MAZE8_BRANCH = [
    (1, 3), (1, 4),  # dead-end branch off the junction, up
]

# maze 9: T-junction + a deliberately pinched "tight corner", medium tier,
# mixed width (0.5m standard, ~0.3m at the pinch) -- the first maze that
# varies corridor width *within* itself rather than across mazes. Junction
# at (0,2) is on column 0 (a grid edge), so -- same as mazes 6/7's edge
# junctions -- it needs zero interior walls; the tight corner at (0,0) is
# the grid's own corner cell (both c=-1 and r=-1 are off-grid), so it also
# has zero interior walls of its own regardless of the pinch.
_MAZE9_MAIN = [
    (0, 4), (0, 3), (0, 2), (0, 1), (0, 0),  # segment A+B, down
    (1, 0), (2, 0),                          # segment C, right
]
_MAZE9_BRANCH = [
    (0, 2), (1, 2),  # T-junction dead-end branch, right
]

# The "tight corner" pinch: (0,0) itself is the grid's own open corner (no
# interior walls possible there without blocking one of its two passages),
# so the narrowing is built as two independent inset stub pairs, each fully
# contained within the approach/departure cell it narrows -- (0,1)'s lower
# quarter (the vertical approach into the turn) and (1,0)'s left quarter
# (the horizontal departure out of it) -- rather than reaching into (0,0)
# itself, so neither pinch can ever wall off the other's direction of
# travel. Each pair insets 0.1m from that cell's normal 0.5m-wide bounds,
# leaving a 0.3m gap, matching the spec's "roughly 0.1m inset each side".
# Built as literal (x, y, length, angle) boxes -- the same shape
# maze_topology.compute_chamfer returns -- fed through _build_one's
# `extra_chamfers`, not a true diagonal chamfer (angle is 0 or pi/2, an
# axis-aligned straight stub, not a corner cut).
_MAZE9_PINCH = [
    # Vertical pinch, inside (0,1)'s lower quarter (y in [-2.0, -1.75]):
    # west stub at x=-0.4 (inset 0.1 from the real e_0_1 wall at x=-0.5),
    # east stub at x=-0.1 (inset 0.1 from the arena rim at x=0) -> 0.3m gap.
    (-0.4, -1.875, 0.25, math.pi / 2),
    (-0.1, -1.875, 0.25, math.pi / 2),
    # Horizontal pinch, inside (1,0)'s left quarter (x in [-0.75, -0.5]):
    # north stub at y=-2.1 (inset 0.1 from the real s_1_0 wall at y=-2.0),
    # south stub at y=-2.4 (inset 0.1 from the arena rim at y=-2.5).
    (-0.625, -2.1, 0.25, 0.0),
    (-0.625, -2.4, 0.25, 0.0),
]

CHECKER_TEXTURE_PATH = REPO_ROOT / "training_worlds" / "textures" / "checker.png"

HAND_SPECS = {
    "train_maze_01": dict(
        tier="simple",
        n=5,
        cell_size=0.5,
        wall_height=0.3,
        path=_MAZE1_PATH,
        start=(0, 4),
        target=(3, 3),
        # RedBricks has no tintable color field (see generate_maze_world.py's
        # WALL_MATERIALS comment) -- this is just an approximate brick-red
        # for ColorWallDetector's hue-matching customData, not the literal
        # rendered color (that's whatever RedBricks' own texture looks like).
        wall_material="red_bricks",
        wall_color=(0.60, 0.30, 0.23),
        floor_material="cement_tiles",
        floor_color=(0.85, 0.85, 0.82),
        background="empty_office",
        # Bright but not a hot spot: the skybox's TexturedBackgroundLight is
        # a whole-scene, inherently diffuse light (no falloff/distance to
        # tune), so it's the right tool for "even, soft illumination across
        # the whole corridor" -- a nearby PointLight at 4.0 intensity/0.24m
        # height was blowing out the floor directly beneath it. No local
        # point light at all now; if it still reads too bright/dim once
        # actually seen in Webots, this single number is what to adjust.
        luminosity=1.15,
        shadows=False,
        point_light=None,
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
        fix_target=False,  # maze1: "position randomize" -- both start+target random among valid_cells
    ),
    "train_maze_02": dict(
        tier="simple",
        n=6,  # 6 cols x 5 rows; row 5 simply stays unused/off-path (see comment above)
        cell_size=0.35,
        wall_height=0.3,
        path=_MAZE2_PATH,
        start=(0, 4),
        target=(3, 1),  # mid-path (segment C), not the true endpoint (5,0)
        target_mode="handspec_mid_path",
        fix_target=True,  # ball fixed at the mid-path cell every trial (that's
        # the whole point of this maze); start still randomizes among
        # valid_cells so an eval sweep isn't 100% identical trial to trial.
        wall_material="flat",  # plain PBRAppearance, no texture -- deliberately
        # different from maze1's RedBricks so texture doesn't correlate with
        # corridor shape. roughness/metalness are fixed inside
        # appearance_snippet()'s 'flat' branch (roughness 1, metalness 0),
        # matching the "moderate roughness, not glossy" ask.
        wall_color=(0.92, 0.92, 0.90),
        floor_material="parquetry",
        floor_color=(0.9, 0.75, 0.55),  # warm-toned multiply over the wood texture
        background="dusk",  # warmer-toned skybox preset than maze1's empty_office
        luminosity=0.6,
        shadows=False,
        # Warm tint, raised well above the corridor (z=1.4, vs. the old
        # wall_height*0.8=0.24 default) and given a constant attenuation
        # term (1, 0, 0.6) instead of pure quadratic (0, 0, 1) -- a low
        # light with quadratic-only falloff concentrates brightness right
        # underneath it (this is what produced maze1's blowout and a milder
        # version of the same thing here); raising the height makes
        # horizontal distance-to-floor much more uniform across the small
        # room, and the constant attenuation term further flattens the
        # near-vs-far contrast, at the cost of needing higher intensity to
        # stay visible -- net effect should read as diffuse, not a hot spot.
        point_light=(2, 2, 1.0, 3.0, (1.0, 0.82, 0.65), 1.4, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    # Held out, not used for training data collection -- see note above
    # HAND_SPECS. Occupies testing_worlds' test_maze_01 slot (was a
    # procedurally-generated placeholder there before this hand-spec).
    "test_maze_01": dict(
        tier="simple",
        n=6,  # "4 columns x 6 rows" -- n=6 (the larger dim), path only uses
        # columns 0-2 (3 of the 4 available), so column 3 (and any row past
        # 5, though none is needed here) stays unused/off-path floor.
        cell_size=0.55,
        wall_height=0.3,
        path=_MAZE3_PATH,
        start=(0, 5),
        target=(2, 0),  # far endpoint, per spec ("near end," not mid-path like maze2)
        target_mode="handspec_farthest",
        fix_target=True,
        # Both turns get a chamfer: (cell, in_delta, out_delta, cut_frac).
        # cut_frac is deliberately modest (0.35) relative to this maze's
        # wide 0.55m cell -- see maze_topology.compute_chamfer's docstring;
        # rendered and eyeballed before committing to this value.
        turns=[
            ((0, 3), (0, -1), (1, 0), 0.35),
            ((2, 3), (1, 0), (0, -1), 0.35),
        ],
        wall_material="painted_wood",
        wall_color=(0.55, 0.38, 0.24),  # warm wood-panel tone
        floor_material="carpet_wooly",
        floor_color=(0.6, 0.2, 0.2),  # deep red-toned carpet, distinct from
        # maze1's tile (near-white) and maze2's wood floor (warm tan)
        background="noon_cloudy_countryside",
        luminosity=0.9,
        shadows=True,  # need visible shadows for "shadows fall clearly to one side"
        # Off-center toward -x ("left"), moderate height (not low like the
        # original maze1/maze2 mistake), moderate intensity, neutral color
        # (the "angled" direction is the distinguishing feature here, not a
        # color tint like maze2's warm light).
        point_light=(4, 2, 2.0, 2.5, (1.0, 1.0, 1.0), 1.0, (1, 0, 0.7)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_04": dict(
        tier="simple",
        n=4,  # "3 columns x 4 rows" -- n=4 (the larger dim); path uses all
        # 4 rows but only columns 0-2 (3 of 4), so column 3 stays off-path.
        cell_size=0.5,  # medium, same as maze1
        wall_height=0.3,
        path=_MAZE4_PATH,
        start=(0, 3),
        target=(2, 1),  # far endpoint
        target_mode="handspec_farthest",
        fix_target=True,
        # No turns list -- plain sharp 90 deg corner, no chamfer, per spec.
        wall_material="rough_concrete",
        # Wall/floor colors are both grey per spec (0.55 wall / 0.6 floor),
        # but that's a narrow gap -- nudged apart (0.5 / 0.68) so the
        # wall/floor boundary stays visually distinguishable to the camera,
        # per the spec's own explicit "double-check, adjust if needed" note.
        wall_color=(0.5, 0.5, 0.5),
        floor_material="flat",  # plain PBRAppearance, no texture
        floor_color=(0.68, 0.68, 0.68),
        background="empty_office",  # same neutral preset as maze1
        luminosity=1.3,  # bright -- at/above maze1's tuned 1.15
        shadows=False,
        # Centered overhead (grid-center-ish, high z to stay diffuse per the
        # maze1/2 lesson), cool/blue tint -- direction isn't the point here,
        # color+brightness is.
        point_light=(1, 2, 2.0, 2.5, (0.85, 0.9, 1.0), 1.3, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.03,  # noticeably smaller than the 0.05 used so far
    ),
    "train_maze_05": dict(
        tier="medium",
        n=6,  # "4 columns x 6 rows" -- n=6 (larger dim); path uses columns
        # 0-3 (all 4) and rows 0-5 (all 6), so no unused rim this time.
        cell_size=0.3,  # narrow
        wall_height=0.3,
        path=_MAZE5_PATH,
        start=(0, 5),
        target=(1, 2),  # mid-path, inside segment C
        target_mode="handspec_mid_path",
        fix_target=True,
        # No turns list -- all 4 turns are plain sharp 90 deg (chamfering is
        # maze3's thing only); the zigzag itself comes purely from the path
        # shape (alternating turn handedness), not from wall treatment.
        wall_material="flat",
        wall_color=(0.2, 0.35, 0.65),  # painted blue
        # Checkered floor: no Webots PROTO fits (ChequeredParquetry has no
        # colorOverride and is a wood-toned pattern, thematically too close
        # to maze2's wood floor anyway) -- generated an actual black/white
        # checker PNG instead (see CHECKER_TEXTURE_PATH), applied via a
        # plain PBRAppearance + ImageTexture (render_wbt's `floor_texture`
        # param), not the WALL_MATERIALS/FLOOR_MATERIALS registry.
        # floor_material is irrelevant when floor_texture is set, but keep
        # it as documentation of intent.
        floor_material="checker_image",
        floor_color=(1, 1, 1),  # no tint -- keep the image's true black/white
        floor_texture=("textures/checker.png", 2.0),  # scale=2.0 -> ~0.11m
        # squares (image is 8x8 squares over a 1.8m floor at scale 1;
        # doubling the repeat count roughly halves square size, landing
        # comfortably under the 0.3m cell width instead of one giant square
        # per cell).
        background="empty_office",  # neutral preset, neutral white tint
        luminosity=0.45,  # dim -- well below maze1's 1.15
        shadows=False,
        # No point light at all -- centered-overhead + dim is exactly what
        # the skybox's own TexturedBackgroundLight already gives for free
        # (whole-scene diffuse, no hot-spot risk to manage), same choice as
        # maze1 after that lesson.
        point_light=None,
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_06": dict(
        tier="medium",
        n=5,  # "4 columns x 5 rows" -- n=5 (larger dim); path uses columns
        # 0-3 (all 4) and rows 0-4 (all 5), so no unused rim.
        cell_size=0.5,  # medium, per spec
        wall_height=0.3,
        segments=[_MAZE6_MAIN, _MAZE6_BRANCH],  # branching, not a single `path`
        start=(0, 4),
        target=(2, 2),  # dead end of the side branch
        target_mode="handspec_side_branch",
        fix_target=True,  # ball fixed at the branch dead-end; start still
        # randomizes among valid_cells so a sweep isn't identical trial to
        # trial. No "turns" chamfer list -- every corner here (including the
        # 3-way junction) is a plain sharp 90 deg meet, chamfering is
        # maze3's thing only.
        # Patterned tile wall, distinct from maze1's RedBricks (plain brick
        # texture) and maze4's RoughConcrete (no visible repeating pattern).
        # PorcelainChevronTiles verified via WebFetch against the R2025a
        # appearances protos dir -- has colorOverride, so wall_color still
        # drives ColorWallDetector's hue-matching the same way as every
        # other maze.
        wall_material="porcelain_chevron_tiles",
        wall_color=(0.82, 0.78, 0.68),  # warm cream/grout tone
        # CementTiles again (same PROTO as maze1) per the spec's "either is
        # fine" note, but a distinctly different colorOverride (cool
        # blue-grey vs. maze1's near-white 0.85/0.85/0.82) so maze1 and
        # maze6 don't read as visually identical despite sharing a floor
        # PROTO.
        floor_material="cement_tiles",
        floor_color=(0.55, 0.58, 0.62),
        background="stadium",  # a preset not yet used by any prior maze
        luminosity=1.0,  # neutral-to-bright, per spec -- direction is the
        # distinguishing feature here, not brightness/color temperature.
        shadows=False,
        # Mirror of maze3's angled-left light: same row (2, the grid's
        # vertical center for n=5), same z/attenuation/intensity, but at
        # column 0 instead of column 4. cell_x is a DEcreasing function of
        # column (see generate_maze_world.py's coordinate-convention
        # docstring), so low c sits at the *less-negative* (rightward, in
        # world x) end of the grid and high c sits at the more-negative
        # (leftward) end -- maze3 used c=4 (near the grid's high end) for
        # "angled left," so c=0 here is the mirrored "angled right" choice,
        # not just a smaller number picked at random.
        point_light=(0, 2, 2.0, 2.5, (1.0, 1.0, 1.0), 1.0, (1, 0, 0.7)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    # Held out, not used for training data collection -- see note above
    # HAND_SPECS. Occupies testing_worlds' test_maze_02 slot.
    "test_maze_02": dict(
        tier="complex",
        n=6,  # "5 columns x 6 rows" -- n=6 (larger dim); path uses columns
        # 0-4 (5 of 6) and rows 0-5 (all 6), so column 5 stays unused/off-path.
        cell_size=0.6,  # wide
        wall_height=0.3,
        segments=[_MAZE7_MAIN_STEM, _MAZE7_BRANCH_A, _MAZE7_MAIN_CONTINUATION, _MAZE7_BRANCH_B],
        start=(0, 5),
        target=(4, 0),  # far endpoint of the main path, not either branch
        target_mode="handspec_farthest",
        fix_target=True,
        # No turns list -- every corner, including both junctions, is a
        # plain sharp 90 deg meet (chamfering is maze3's thing only).
        # RedBricks again (same PROTO as maze1) -- has no colorOverride, so
        # wall_color is just approximate-hue metadata for
        # ColorWallDetector, same reasoning as maze1's entry.
        wall_material="red_bricks",
        wall_color=(0.60, 0.30, 0.23),
        # Parquetry again (same PROTO as maze2) but a darker, more reddish
        # walnut colorOverride instead of maze2's warm tan (0.9, 0.75, 0.55)
        # -- enough visual separation that maze2 and maze7 don't read as the
        # same floor despite sharing a PROTO.
        floor_material="parquetry",
        floor_color=(0.45, 0.30, 0.18),
        background="empty_office",  # same neutral-bright preset as maze1
        luminosity=1.2,  # at/above maze1's tuned 1.15 -- "clearly bright"
        shadows=False,
        # Centered point light (unlike maze1, which ended up with none at
        # all after its overexposure fix -- there's no "maze1 point light"
        # to literally reuse, so this borrows maze1's fix instead: raised
        # z + constant attenuation term to stay diffuse, same combo as
        # maze2/maze4's tuned lights). Neutral white, roughly over arena
        # center (n=6 grid -> center around c=2.5,r=2.5; (2,3) is the
        # nearest path cell to that).
        point_light=(2, 3, 2.5, 3.0, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_08": dict(
        tier="medium",
        n=6,  # "4 columns x 6 rows" -- n=6 (larger dim); path uses columns
        # 0-3 (4 of 6) and rows 0-5 (all 6), so columns 4-5 stay
        # unused/off-path.
        cell_size=0.35,  # narrow
        wall_height=0.3,
        segments=[_MAZE8_MAIN, _MAZE8_BRANCH],
        start=(0, 5),
        target=(1, 4),  # tip of the dead-end branch
        target_mode="handspec_dead_end",
        fix_target=True,  # ball fixed at the branch tip; start still
        # randomizes among valid_cells. No "turns" chamfer list -- every
        # corner (including the S-curve's two bends and the junction) is a
        # plain sharp 90 deg meet, chamfering is maze3's thing only.
        # PaintedWood again (same PROTO/tint as maze3's wall treatment) --
        # colorOverride so wall_color still drives ColorWallDetector's
        # hue-matching the same way.
        wall_material="painted_wood",
        wall_color=(0.55, 0.38, 0.24),
        # Plain flat grey again (same PROTO-less PBRAppearance/tint as
        # maze4's floor) -- fine to reuse since maze4's walls are concrete
        # (different material/texture), so this wall/floor pairing doesn't
        # duplicate maze4 overall.
        floor_material="flat",
        floor_color=(0.68, 0.68, 0.68),
        background="dusk",  # same warm preset as maze2
        luminosity=0.6,  # same as maze2, within the spec's 0.5-0.7 range
        shadows=False,
        # Same warm-tinted, anti-hotspot point light combo as maze2 (raised
        # z + constant attenuation term), just recentered near this maze's
        # own junction cell instead of maze2's grid center.
        point_light=(1, 3, 1.0, 3.0, (1.0, 0.82, 0.65), 1.4, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_09": dict(
        tier="complex",
        n=5,  # "4 columns x 5 rows" -- n=5 (larger dim); path uses columns
        # 0-2 (3 of 4) and rows 0-4 (all 5), so column 3 stays unused/off-path.
        cell_size=0.5,  # medium, matching maze1's scale (the pinch narrows
        # this locally to ~0.3m -- see _MAZE9_PINCH -- everywhere else stays
        # standard 0.5m).
        wall_height=0.3,
        segments=[_MAZE9_MAIN, _MAZE9_BRANCH],
        extra_chamfers=_MAZE9_PINCH,
        start=(0, 4),
        target=(0, 1),  # mid-path, between the junction and the tight corner
        target_mode="handspec_mid_path",
        fix_target=True,
        # No "turns" chamfer list -- the corner at (0,0) is a plain sharp
        # 90 deg meet (just narrowed, not diagonally cut); true diagonal
        # chamfering is maze3's thing only.
        # Plain flat off-white (same PROTO-less PBRAppearance/tint as
        # maze2's walls).
        wall_material="flat",
        wall_color=(0.92, 0.92, 0.90),
        # CarpetFibers again (same PROTO as maze3) but a cool blue-grey
        # colorOverride instead of maze3's deep red (0.6, 0.2, 0.2), so the
        # two carpets don't read as identical despite sharing a PROTO.
        floor_material="carpet_wooly",
        floor_color=(0.3, 0.35, 0.45),
        background="factory",  # a preset not yet used by any prior maze
        luminosity=0.5,  # moderate ambient, so the two point lights' own
        # intensity contrast is what actually reads as "uneven," not just
        # the skybox.
        shadows=False,
        # Two point lights of deliberately different intensity, the first
        # maze with genuinely uneven (not uniform) lighting: a bright one
        # over segment A/the junction (0,2), a dim one over segment C near
        # the tight corner (2,0) -- both use the same raised-z/constant-
        # attenuation anti-hotspot combo as every tuned light since maze2,
        # just at very different intensities, so the *contrast* is the
        # deliberate variable, not a hotspot bug.
        point_lights=[
            (0, 2, 3.0, 3.0, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),   # bright, over the junction
            (2, 0, 0.6, 2.0, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),   # dim, over the tight corner
        ],
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
}


def _build_one(name, spec):
    if spec.get("floor_texture") and not CHECKER_TEXTURE_PATH.exists():
        raise RuntimeError(f"{name}: floor_texture set but {CHECKER_TEXTURE_PATH} doesn't exist")
    n = spec["n"]
    # "segments": a list of path lists for a branching corridor (T-junction,
    # side branch off a main stem) -- segments may share cells to fork the
    # corridor there. "path": the old single-corridor shorthand, kept for
    # every earlier maze's spec. Exactly one of the two is set per spec.
    segments = spec.get("segments") or [spec["path"]]
    walls = topo.branching_path_to_walls(n, segments)
    start, target = spec["start"], spec["target"]
    chamfers = [
        topo.compute_chamfer(n, spec["cell_size"], cell, in_d, out_d, cut_frac)
        for (cell, in_d, out_d, cut_frac) in spec.get("turns", [])
    ]
    # "extra_chamfers": literal (x, y, length, angle) wall boxes, same shape
    # compute_chamfer() returns -- for geometry that isn't a diagonal corner
    # cut, e.g. maze9's straight inset "pinch" stubs that narrow a corridor
    # mid-cell. render_wbt's chamfers param already renders an arbitrary box
    # at any position/length/angle via DIAGONAL_WALL_TMPL, so this is just a
    # second source feeding the same list, not a new render_wbt feature.
    chamfers = chamfers + list(spec.get("extra_chamfers", ()))

    # A direct per-cell check restricted to the path, not the generic
    # exhaustive validator: that one assumes a fully-connected grid, which a
    # deliberately sparse hand-drawn corridor is not -- most cells here are
    # isolated off-path pockets by design.
    path_cells = sorted({cell for seg in segments for cell in seg})
    reach_failures = []
    for cell in path_cells:
        if cell == target:
            continue
        for heading_idx in range(4):
            reached, _steps, _reason = val.simulate_right_hand_follow(n, walls, cell, heading_idx, target)
            if not reached:
                reach_failures.append((cell, heading_idx))
    ok = len(reach_failures) == 0

    reached, steps, _reason = val.simulate_right_hand_follow(n, walls, start, 0, target)
    ratio = val.path_ratio(n, walls, start, target, steps) if reached else None

    is_train = name.startswith("train_")
    out_dir = TRAIN_DIR if is_train else TEST_DIR
    # "point_lights": a list of light tuples for genuinely uneven lighting
    # (e.g. maze9's bright-here/dim-there mix). "point_light": the older
    # single-light shorthand every earlier maze's spec uses. Exactly one is
    # set per spec (or neither, for skybox-only lighting).
    if spec.get("point_lights"):
        point_lights = tuple(spec["point_lights"])
    elif spec.get("point_light"):
        point_lights = (spec["point_light"],)
    else:
        point_lights = ()

    wbt_text = gmw.render_wbt(
        n, walls, start, target, controller="maze_nav",
        wall_color=spec["wall_color"], floor_color=spec["floor_color"],
        cell=spec["cell_size"], wall_material=spec["wall_material"],
        floor_material=spec["floor_material"], background=spec["background"],
        luminosity=spec["luminosity"], cast_shadows=spec["shadows"],
        num_clutter=spec.get("clutter", 0), clutter_seed=f"{name}_clutter",
        wall_height=spec["wall_height"], fix_target=spec.get("fix_target", False),
        target_mode=spec.get("target_mode"),
        point_lights=point_lights, directional_tint=spec.get("directional_tint"),
        ball_radius=spec.get("ball_radius"), valid_cells=path_cells, chamfers=chamfers,
        floor_texture=spec.get("floor_texture"),
    )
    svg_text = gmw.svg_dialect(n, walls)
    out_path = out_dir / name
    out_path.with_suffix(".wbt").write_text(wbt_text, encoding="utf-8")
    out_path.with_suffix(".svg").write_text(svg_text, encoding="utf-8")
    sha = hashlib.sha256(wbt_text.encode("utf-8")).hexdigest()

    print(f"{name}: path-reachable={ok} (failures={len(reach_failures)}), "
          f"path_ratio={ratio}, wrote {out_path.with_suffix('.wbt')}")

    return {
        "name": name, "split": "train" if is_train else "held_out", "tier": spec["tier"],
        "size": n, "cell_size": spec["cell_size"], "wall_height": spec["wall_height"],
        "topology_seed": "handspec", "loops_injected": 0, "room_opened": None,
        "dead_end_count": 0,
        "target_mode": spec.get("target_mode") or ("handspec_fixed_path" if spec.get("fix_target") else "handspec_random"),
        "target_cell": target,
        "start_cell": start, "wall_material": spec["wall_material"],
        "wall_color_rgb": spec["wall_color"], "floor_material": spec["floor_material"],
        "floor_color_rgb": spec["floor_color"], "background": spec["background"],
        "luminosity": spec["luminosity"], "shadows": spec["shadows"],
        "point_light": spec.get("point_lights") or spec.get("point_light"),
        "directional_tint_rgb": spec.get("directional_tint"),
        "clutter_count": spec.get("clutter", 0), "validator_pass": ok,
        "validator_coverage": None, "path_ratio": round(ratio, 3) if ratio else None,
        "build_attempts": 1, "sha256": sha,
    }


def _patch_registry(new_rows_by_name):
    if not REGISTRY_PATH.exists():
        raise RuntimeError(f"{REGISTRY_PATH} doesn't exist -- run build_maze_suite_v2.py first")
    with REGISTRY_PATH.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)

    for row in rows:
        if row["name"] in new_rows_by_name:
            new_row = new_rows_by_name[row["name"]]
            row.update({k: new_row.get(k, row.get(k)) for k in fields})

    with REGISTRY_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"patched {len(new_rows_by_name)} row(s) into {REGISTRY_PATH}")


def main():
    new_rows = {}
    for name, spec in HAND_SPECS.items():
        new_rows[name] = _build_one(name, spec)
    _patch_registry(new_rows)


if __name__ == "__main__":
    main()
