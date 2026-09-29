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

# maze 10: two dead-end branches off a compact main path, medium tier, short.
# Both junctions sit on a grid edge (column 0 / row 0), so like mazes 6/7/9
# each has exactly 3 path neighbors and needs zero interior walls of its own.
_MAZE10_MAIN = [
    (0, 3), (0, 2), (0, 1), (0, 0),  # stem, down
    (1, 0), (2, 0),                  # stem, right
]
_MAZE10_BRANCH_1 = [(0, 2), (1, 2)]  # junction 1, right, dead-ends
_MAZE10_BRANCH_2 = [(1, 0), (1, 1)]  # junction 2, up, dead-ends

# maze 11: three dead-end branches off a main stem, complex tier, narrow.
# Branch tips (1,3)/(1,2) and (2,2)/(2,1) are directly adjacent on different
# branches -- the wall between each pair is NOT a passage in any segment, so
# branching_path_to_walls closes it automatically (it closes every wall
# touching a path cell unless a segment passes through it); no manual
# loop-prevention wall is added, but _build_one's degree/edge audit below
# confirms the graph stays a tree.
_MAZE11_MAIN = [
    (0, 4), (0, 3), (0, 2), (0, 1), (0, 0),  # stem, down
    (1, 0), (2, 0), (3, 0),                  # stem, right
]
_MAZE11_BRANCH_1 = [(0, 3), (1, 3)]
_MAZE11_BRANCH_2 = [(0, 2), (1, 2), (2, 2)]
_MAZE11_BRANCH_3 = [(2, 0), (2, 1)]

# maze 12: 2 junctions + 2 dead ends, one chamfered turn + one sharp turn,
# three corridor widths (pinched / 0.45m baseline / widened), complex tier.
# n=6, cell=0.45: cell_x(c)=-(c+.5)*.45, cell_y(r)=-2.7+.45*(r+.5).
_MAZE12_MAIN = [
    (0, 5), (0, 4), (0, 3), (0, 2), (0, 1),  # segments A+B, down
    (1, 1), (2, 1), (3, 1), (4, 1),          # segments C+D, right
    (4, 0),                                  # segment E, down
]
_MAZE12_BRANCH_1 = [(0, 3), (1, 3)]  # junction A, right, dead-ends
_MAZE12_BRANCH_2 = [(2, 1), (2, 0)]  # junction B, down, dead-ends
_MAZE12_PINCH_AND_WIDEN = [
    # Pinch (maze9 technique) at junction B's exit, wholly inside cell (3,1)
    # (x in [-1.6,-1.35]) so it can't block branch 2's opening at x>=-1.35:
    # stubs inset 0.1m from row 1's y bounds (-1.8 / -2.25) -> 0.25m gap.
    (-1.475, -1.9, 0.25, 0.0),
    (-1.475, -2.15, 0.25, 0.0),
    # Widen segment E by 0.1m per side (0.45 -> 0.65m): the west wall
    # (e_4_1 + e_4_0, x=-2.25) moves to x=-2.35 over y in [-2.7,-1.8], the
    # east wall of row 0 (e_3_0, x=-1.8) moves to x=-1.7 over y in
    # [-2.7,-2.25]. The 0.125m top-wall extension seals the gap the shifted
    # west wall would otherwise leave next to s_4_1 (x in [-2.25,-1.8]).
    (-2.35, -2.25, 0.9, math.pi / 2),
    (-1.7, -2.475, 0.45, math.pi / 2),
    (-2.3125, -1.8, 0.125, 0.0),
]
_MAZE12_OMIT = [("e", 4, 1), ("e", 4, 0), ("e", 3, 0)]

# maze 13: long stem + 3 side branches + natural terminus (4 dead ends),
# complex tier, narrow. Branch tips (2,2)/(2,1) are directly adjacent; the
# wall between them isn't a passage in any segment, so
# branching_path_to_walls closes it automatically (verified in the audit).
_MAZE13_MAIN = [
    (0, 6), (0, 5), (0, 4), (0, 3), (0, 2), (0, 1), (0, 0),  # stem, down
    (1, 0), (2, 0), (3, 0),                                  # stem, right
]
_MAZE13_BRANCH_1 = [(0, 4), (1, 4)]
_MAZE13_BRANCH_2 = [(0, 2), (1, 2), (2, 2)]
_MAZE13_BRANCH_3 = [(2, 0), (2, 1)]

# maze 14: dense turns + one intentional 4-cell loop + decoy dead end, medium.
# The loop (1,2)-(1,1)-(2,1)-(2,2) has all four internal boundaries open, so
# in the wall grid alone it is an open 2x2 room with no hole to circulate
# around; _MAZE14_PILLAR adds a small plus-shaped post at the shared vertex
# (x=-1.0, y=-1.5) so the loop is physically a ring. Two unintended
# adjacencies, (2,1)|(3,1) and (3,1)|(4,1), close automatically (no segment
# passes through them) -- audited in the build check.
_MAZE14_MAIN = [
    (0, 4), (0, 3), (0, 2), (1, 2),          # entry
    (1, 1), (2, 1), (2, 2), (1, 2),          # the loop, closing back on (1,2)
]
_MAZE14_EXIT = [(2, 1), (2, 0), (3, 0), (4, 0), (4, 1)]
_MAZE14_DECOY = [(3, 0), (3, 1)]
_MAZE14_PILLAR = [
    (-1.0, -1.5, 0.2, 0.0),
    (-1.0, -1.5, 0.2, math.pi / 2),
]

# maze 15: one long path with pinched / standard / widened sections, held out.
# n=8, cell=0.35 (narrow baseline): column c spans x in [-(c+1)*.35, -c*.35],
# row r spans y in [-2.8+.35r, -2.8+.35(r+1)]. The turn cells (0,4), (1,4),
# (1,0) stay at standard width.
_MAZE15_PATH = [
    (0, 7), (0, 6), (0, 5), (0, 4),  # A, down (tight)
    (1, 4),                          # B, right (standard)
    (1, 3), (1, 2),                  # C, down (wide)
    (1, 1), (1, 0),                  # D, down (tight)
    (2, 0), (3, 0),                  # E, right (standard)
]
_MAZE15_WIDTHS = [
    # Tight A (0.22m): maze9-style stubs inset 0.065m from the col-0 west
    # wall (x=-0.35) and the arena rim (x=0), over rows 7-5 (y in [-1.05,0]).
    (-0.31, -0.525, 1.05, math.pi / 2),
    (-0.04, -0.525, 1.05, math.pi / 2),
    # Wide C (0.55m): maze12-style shift. Col-1 walls x=-0.35 / x=-0.7 move
    # to x=-0.25 / x=-0.8 over rows 3-2 (y in [-2.1,-1.4]); the 0.1m steps
    # at y=-1.4 (east side; the west side is already covered by s_0_3) and
    # y=-2.1 (both sides) seal the transitions.
    (-0.25, -1.75, 0.7, math.pi / 2),
    (-0.8, -1.75, 0.7, math.pi / 2),
    (-0.75, -1.4, 0.1, 0.0),
    (-0.30, -2.1, 0.1, 0.0),
    (-0.75, -2.1, 0.1, 0.0),
    # Tight D (0.22m): stubs inset 0.065m inside row 1 (y in [-2.45,-2.1]).
    (-0.39, -2.275, 0.35, math.pi / 2),
    (-0.66, -2.275, 0.35, math.pi / 2),
]
_MAZE15_OMIT = [("e", 0, 3), ("e", 0, 2), ("e", 1, 3), ("e", 1, 2)]
CHECKER_GREY_PATH = TEST_DIR / "textures" / "checker_grey.png"

# maze 16: entrance + 8-cell ring around a walled-off island (1,2), tricky.
# Island (1,2) is off-path but all four of its neighbours are path cells, so
# branching_path_to_walls closes all four of its boundaries automatically
# (each touches a path cell and no segment passes through it) -- audited.
_MAZE16_MAIN = [
    (0, 5), (0, 4), (0, 3),                    # entrance
    (0, 2), (0, 1), (1, 1), (2, 1),            # ring, left side then bottom
    (2, 2), (2, 3), (1, 3), (0, 3),            # ring, right side then top, closing
]

# maze 17: straight corridor with two back-to-back single-cell pockets on
# consecutive rows (a perceptual trap for a right-wall follower), held out.
# Pocket tips (1,3)/(1,2) are adjacent; the wall between them isn't a passage
# in any segment, so branching_path_to_walls closes it automatically.
_MAZE17_MAIN = [(0, 6), (0, 5), (0, 4), (0, 3), (0, 2), (0, 1), (0, 0)]
_MAZE17_POCKET_A = [(0, 3), (1, 3)]
_MAZE17_POCKET_B = [(0, 2), (1, 2)]

# maze 18: one junction with a 1-cell dead end early in the route, tricky.
_MAZE18_MAIN = [
    (0, 4), (0, 3), (0, 2), (0, 1), (0, 0),  # stem, down
    (1, 0), (2, 0), (3, 0),                  # stem, right
]
_MAZE18_BRANCH = [(0, 2), (1, 2)]

# maze 19: open 3x3 room feeding a pinched corridor, sparse tier, held out.
# Unlike every earlier maze this is NOT a tree: all 12 internal room
# boundaries stay open (each row and column of the room is its own segment
# so every adjacent pair is a passage), and only the room's outer boundary
# and the corridor get walls. The abstract right-hand-rule validator is
# expected to fail from open-room states -- it turns right forever in open
# space -- so validator_pass=False here is a property of the maze, not a bug.
_MAZE19_SEGMENTS = [
    [(0, 3), (1, 3), (2, 3)], [(0, 4), (1, 4), (2, 4)], [(0, 5), (1, 5), (2, 5)],
    [(0, 3), (0, 4), (0, 5)], [(1, 3), (1, 4), (1, 5)], [(2, 3), (2, 4), (2, 5)],
    [(1, 3), (1, 2), (1, 1), (1, 0)],  # exit + corridor
]
# Corridor pinch (maze9 technique): col-1 walls sit at x=-0.5 / x=-1.0 for
# rows 2-0 (y in [-3.0,-1.5]); stubs 0.1m inside each -> 0.3m centre gap.
_MAZE19_PINCH = [
    (-0.6, -2.25, 1.5, math.pi / 2),
    (-0.9, -2.25, 1.5, math.pi / 2),
]

# maze 20: corridor -> open 3x3 room with a free-standing pillar, sparse.
# Same open-room construction as maze 19 (every room boundary a passage). The
# room is NOT a tree (cyclomatic number 4 in the cell graph), and the right-
# hand-rule validator is expected to fail from room states.
_MAZE20_SEGMENTS = [
    [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],  # corridor
    [(0, 4), (1, 4), (2, 4)], [(0, 5), (1, 5), (2, 5)], [(0, 6), (1, 6), (2, 6)],
    [(0, 4), (0, 5), (0, 6)], [(1, 4), (1, 5), (1, 6)], [(2, 4), (2, 5), (2, 6)],
]

CHECKER_TEXTURE_PATH = REPO_ROOT / "training_worlds" / "textures" / "checker.png"
# Two-tone checker whose tones aren't black/white, so maze10's floor doesn't
# double up with maze5's (the default checker is multiplied by floor_color,
# which can only tint black/white -- black stays black -- so a genuinely
# different two-tone scheme needs its own image).
CHECKER_TRAIN_GREY_PATH = REPO_ROOT / "training_worlds" / "textures" / "checker_grey.png"


def _ensure_checker_png(path, dark_rgb, light_rgb, squares=8, px=512):
    if path.exists():
        return
    from PIL import Image
    img = Image.new("RGB", (px, px))
    step = px // squares
    for j in range(squares):
        for i in range(squares):
            color = dark_rgb if (i + j) % 2 == 0 else light_rgb
            img.paste(color, (i * step, j * step, (i + 1) * step, (j + 1) * step))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


_ensure_checker_png(CHECKER_TRAIN_GREY_PATH, (110, 116, 128), (236, 239, 243))
_ensure_checker_png(CHECKER_GREY_PATH, (110, 116, 128), (236, 239, 243))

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
        wall_material="porcelain_chevron_tiles",
        wall_color=(0.8, 0.2, 0.8),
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
        wall_color=(0.2, 0.41, 0.8),  # green
        floor_material="flat",
        floor_color=(0.55, 0.55, 0.58),  # neutral grey
        background="entrance_hall",  # warmer-toned skybox preset than maze1's empty_office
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
        point_light=(2, 2, 1.0, 3.0, (1.0, 0.93, 0.85), 1.4, (1, 0, 0.6)),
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
        wall_material="porcelain_chevron_tiles",
        wall_color=(0.45, 0.2, 0.8),  # warm wood-panel tone
        floor_material="carpet_wooly",
        floor_color=(0.30, 0.42, 0.70),  # slate blue (was red)  # deep red-toned carpet, distinct from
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
        wall_color=(0.2, 0.64, 0.8),  # blue-violet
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
        wall_color=(0.57, 0.2, 0.8),  # painted blue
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
        luminosity=0.8,  # dim -- well below maze1's 1.15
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
        wall_color=(0.68, 0.2, 0.8),  # warm cream/grout tone
        # CementTiles again (same PROTO as maze1) per the spec's "either is
        # fine" note, but a distinctly different colorOverride (cool
        # blue-grey vs. maze1's near-white 0.85/0.85/0.82) so maze1 and
        # maze6 don't read as visually identical despite sharing a floor
        # PROTO.
        floor_material="cement_tiles",
        floor_color=(0.55, 0.58, 0.62),
        background="noon_building_overcast",  # no red seats/crowd (stadium tripped the target detector)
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
        wall_material="rough_concrete",
        wall_color=(0.22, 0.2, 0.8),
        # Parquetry again (same PROTO as maze2) but a darker, more reddish
        # walnut colorOverride instead of maze2's warm tan (0.9, 0.75, 0.55)
        # -- enough visual separation that maze2 and maze7 don't read as the
        # same floor despite sharing a PROTO.
        floor_material="flat",
        floor_color=(0.55, 0.55, 0.57),  # neutral grey (walnut read as brick)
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
        wall_material="flat",  # flat paint: wood grain tripped the target detector
        wall_color=(0.2, 0.8, 0.61),  # cyan-blue
        # Plain flat grey again (same PROTO-less PBRAppearance/tint as
        # maze4's floor) -- fine to reuse since maze4's walls are concrete
        # (different material/texture), so this wall/floor pairing doesn't
        # duplicate maze4 overall.
        floor_material="flat",
        floor_color=(0.68, 0.68, 0.68),
        background="noon_cloudy_countryside",  # same warm preset as maze2
        luminosity=0.6,  # same as maze2, within the spec's 0.5-0.7 range
        shadows=False,
        # Same warm-tinted, anti-hotspot point light combo as maze2 (raised
        # z + constant attenuation term), just recentered near this maze's
        # own junction cell instead of maze2's grid center.
        point_light=(1, 3, 1.0, 3.0, (1.0, 0.93, 0.85), 1.4, (1, 0, 0.6)),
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
        wall_color=(0.6, 0.8, 0.2),  # yellow-green
        # CarpetFibers again (same PROTO as maze3) but a cool blue-grey
        # colorOverride instead of maze3's deep red (0.6, 0.2, 0.2), so the
        # two carpets don't read as identical despite sharing a PROTO.
        floor_material="carpet_wooly",
        floor_color=(0.3, 0.35, 0.45),
        background="empty_office",  # a preset not yet used by any prior maze
        luminosity=0.8,  # moderate ambient, so the two point lights' own
        # intensity contrast is what actually reads as "uneven," not just
        # the skybox.
        shadows=False,
        # Two point lights of deliberately different intensity, the first
        # maze with genuinely uneven (not uniform) lighting: a bright one
        # over the start end of segment A (0,4), a dim one over segment C
        # near the tight corner (2,0) -- same raised-z/constant-attenuation
        # anti-hotspot combo as every tuned light since maze2, just at very
        # different intensities, so the *contrast* is the deliberate
        # variable, not a hotspot bug.
        # The bright light must NOT sit near the ball (0,1): an earlier
        # version put it at (0,2), making the ball's cell the brightest
        # patch -- a spurious "target = brightest spot" cue that defeats
        # the point of an uneven-lighting axis independent of target
        # location. It now sits at (0,4), 3 cells from the ball, with a
        # radius (1.8) short enough that the ball's cell falls outside it
        # entirely (3D distance ~2.0m at z=1.4); see the irradiance check
        # in the maze9 build notes.
        point_lights=[
            (0, 4, 3.0, 1.8, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),   # bright, over the start
            (2, 0, 0.6, 2.0, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),   # dim, over the tight corner
        ],
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_10": dict(
        tier="medium",
        n=4,  # "3 columns x 4 rows" -- n=4 (larger dim); path uses columns
        # 0-2 (3 of 4) and rows 0-3 (all 4), so column 3 stays off-path.
        cell_size=0.5,
        wall_height=0.3,
        segments=[_MAZE10_MAIN, _MAZE10_BRANCH_1, _MAZE10_BRANCH_2],
        start=(0, 3),
        target=(2, 0),  # far endpoint of the main path, not either branch
        target_mode="handspec_farthest",
        fix_target=True,
        # RoughConcrete again (maze4's PROTO), but a darker, cooler grey
        # colorOverride than maze4's (0.5, 0.5, 0.5).
        wall_material="rough_concrete",
        wall_color=(0.2, 0.76, 0.8),  # magenta
        # Checker floor via a maroon/cream image (not maze5's black/white),
        # so concrete + checker here doesn't double up with maze5's blue
        # walls + black/white checker. floor_color stays white: the image's
        # own tones are the scheme, the multiply tint is a no-op.
        floor_material="checker_image",
        floor_color=(1, 1, 1),
        floor_texture=("textures/checker_grey.png", 2.0),
        background="noon_cloudy_countryside",  # no stadium seating
        luminosity=1.3,  # bright, same as maze4
        shadows=False,
        # Centered overhead, cool tint -- maze4's light, at the same n=4 grid
        # cell (1,2). Direction isn't the variable here.
        point_light=(1, 2, 2.0, 2.5, (0.85, 0.9, 1.0), 1.3, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.03,  # small, same as maze4's far/small ball
    ),
    "train_maze_11": dict(
        tier="complex",
        n=5,  # "4 columns x 5 rows" -- n=5; columns 0-3 and rows 0-4 all used
        # by some path cell's bounding box, column 4 stays off-path.
        cell_size=0.35,  # narrow
        wall_height=0.3,
        segments=[_MAZE11_MAIN, _MAZE11_BRANCH_1, _MAZE11_BRANCH_2, _MAZE11_BRANCH_3],
        start=(0, 4),
        target=(2, 2),  # tip of branch 2
        target_mode="handspec_side_branch",
        fix_target=True,
        wall_material="flat",
        wall_color=(0.2, 0.8, 0.26),  # painted blue, slightly brighter than maze5's
        floor_material="cement_tiles",
        floor_color=(0.58, 0.62, 0.7),  # warm terracotta -- distinct from maze1 (near-white) and maze6 (blue-grey)
        background="entrance_hall",  # not used by any prior maze
        luminosity=0.8,  # dim, same as maze5
        shadows=False,
        point_light=None,  # skybox-only, centered/diffuse, same as maze5
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_12": dict(
        tier="complex",
        n=6,  # "5 columns x 6 rows" -- n=6; column 5 stays off-path
        cell_size=0.45,
        wall_height=0.3,
        segments=[_MAZE12_MAIN, _MAZE12_BRANCH_1, _MAZE12_BRANCH_2],
        turns=[((0, 1), (0, -1), (1, 0), 0.5)],  # chamfer at (0,1) only (cut_frac 0.5: 0.35 read as noise at this cell size);
        # (4,1) stays a plain sharp 90 deg turn
        extra_chamfers=_MAZE12_PINCH_AND_WIDEN,
        render_omit_walls=_MAZE12_OMIT,
        start=(0, 5),
        target=(4, 0),
        target_mode="handspec_farthest",
        fix_target=True,
        wall_material="porcelain_chevron_tiles",
        wall_color=(0.25, 0.8, 0.2),  # lime green
        floor_material="cement_tiles",
        floor_color=(0.45, 0.55, 0.72),  # slate blue
        background="noon_park_empty",
        luminosity=0.9,
        shadows=True,
        point_light=(4, 4, 2.0, 2.5, (1.0, 1.0, 1.0), 1.0, (1, 0, 0.7)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_13": dict(
        tier="complex",
        n=7,  # "5 columns x 7 rows" -- n=7; path uses columns 0-3
        cell_size=0.35,  # narrow
        wall_height=0.3,
        segments=[_MAZE13_MAIN, _MAZE13_BRANCH_1, _MAZE13_BRANCH_2, _MAZE13_BRANCH_3],
        start=(0, 6),
        target=(1, 0),  # through-cell on the stem, mid-path
        target_mode="handspec_mid_path",
        fix_target=True,
        # RedBricks has no colorOverride (fixed texture), so a distinct tint
        # is impossible; wall_color is only hue-matching metadata.
        wall_material="rough_concrete",
        wall_color=(0.2, 0.8, 0.49),
        floor_material="flat",
        floor_color=(0.42, 0.43, 0.45),  # darker than maze4/8's 0.68 grey
        background="noon_building_overcast",  # not used by any prior maze
        luminosity=1.2,
        shadows=False,
        # Centered over the arena (n=7 -> cell (3,3)), maze2/4/7's raised-z
        # anti-hotspot combo. Ball's cell scores 0.80 vs a 0.71-1.08 range,
        # i.e. neither brightest nor dimmest.
        point_light=(3, 3, 2.5, 3.0, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_14": dict(
        tier="complex",
        n=5,
        cell_size=0.5,
        wall_height=0.3,
        segments=[_MAZE14_MAIN, _MAZE14_EXIT, _MAZE14_DECOY],
        extra_chamfers=_MAZE14_PILLAR,
        start=(0, 4),
        target=(4, 1),  # main path terminus
        target_mode="handspec_terminus",
        fix_target=True,
        wall_material="rough_concrete",
        wall_color=(0.2, 0.8, 0.38),
        floor_material="carpet_wooly",
        floor_color=(0.35, 0.45, 0.28),  # olive; maze3 red, maze9 blue-grey
        background="noon_park_empty",  # not used by any prior maze
        luminosity=1.0,
        shadows=False,
        # Maze 6's angled-right light (column 0 = +x side).
        point_light=(0, 2, 2.0, 2.5, (1.0, 1.0, 1.0), 1.0, (1, 0, 0.7)),
        directional_tint=None,
        clutter=0,
        # Non-red, non-spherical decoy in the dead end beside the ball's cell.
        ball_radius=0.05,
    ),
    # Held out -- occupies testing_worlds' test_maze_03 slot.
    "test_maze_03": dict(
        tier="complex",
        n=8,  # "4 columns x 8 rows" -- n=8; path uses columns 0-3
        cell_size=0.35,
        wall_height=0.3,
        path=_MAZE15_PATH,
        extra_chamfers=_MAZE15_WIDTHS,
        render_omit_walls=_MAZE15_OMIT,
        start=(0, 7),
        target=(3, 0),  # far endpoint
        target_mode="handspec_farthest",
        fix_target=True,
        wall_material="flat",
        wall_color=(0.2, 0.29, 0.8),  # teal-green
        floor_material="checker_image",
        floor_color=(1, 1, 1),
        floor_texture=("textures/checker_grey.png", 3.0),  # ~0.117m squares
        background="empty_office",
        luminosity=0.6,
        shadows=False,
        point_light=(3, 3, 1.0, 3.0, (1.0, 0.93, 0.85), 1.4, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.03,
    ),
    "train_maze_16": dict(
        tier="tricky",
        n=6,  # "5 columns x 6 rows" -- n=6; path uses columns 0-2
        cell_size=0.5,
        wall_height=0.3,
        segments=[_MAZE16_MAIN],
        start=(0, 5),
        target=(2, 2),  # far side of the ring
        target_mode="handspec_ring_far_side",
        fix_target=True,
        wall_material="rough_concrete",
        wall_color=(0.34, 0.2, 0.8),  # violet
        floor_material="cement_tiles",
        floor_color=(0.52, 0.62, 0.50),  # sage, vs maze1 near-white / maze6 blue-grey / maze11 terracotta
        background="mountains",  # not used by any prior maze
        luminosity=0.8,
        shadows=False,
        # Maze9-style uneven pair. Neither light is near the ball (2,2):
        # bright over the entrance (0,4), dim over (1,1); the ball's cell
        # ranks 7th of 10 in the rough per-cell estimate, not an extreme.
        point_lights=[
            (0, 4, 3.0, 2.2, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),
            (1, 1, 0.6, 2.0, (1.0, 1.0, 1.0), 1.4, (1, 0, 0.6)),
        ],
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    # Held out -- occupies testing_worlds' test_maze_04 slot.
    "test_maze_04": dict(
        tier="tricky",
        n=7,  # "3 columns x 7 rows" -- n=7; path uses columns 0-1
        cell_size=0.35,
        wall_height=0.3,
        segments=[_MAZE17_MAIN, _MAZE17_POCKET_A, _MAZE17_POCKET_B],
        start=(0, 6),
        target=(0, 0),  # corridor terminus
        target_mode="handspec_terminus",
        fix_target=True,
        wall_material="flat",
        wall_color=(0.37, 0.8, 0.2),  # sky blue, vs maze5 (0.2,0.35,0.65) / maze11 (0.18,0.33,0.68)
        floor_material="cement_tiles",
        floor_color=(0.58, 0.62, 0.7),  # pale ash, vs maze2 tan / maze7 walnut / maze12 cherry
        background="empty_office",
        luminosity=1.3,
        shadows=False,
        # Centered over the arena (n=7 -> cell (3,3)), cool tint, maze4/10's
        # combo. The corridor is symmetric about row 3, so start and ball tie
        # for dimmest -- brightness can't single out the ball.
        point_light=(3, 3, 2.0, 2.5, (0.85, 0.9, 1.0), 1.3, (1, 0, 0.6)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    "train_maze_18": dict(
        tier="tricky",
        n=5,  # "4 columns x 5 rows" -- n=5; path uses columns 0-3
        cell_size=0.6,  # wide
        wall_height=0.3,
        segments=[_MAZE18_MAIN, _MAZE18_BRANCH],
        start=(0, 4),
        target=(1, 2),  # tip of the 1-cell branch
        target_mode="handspec_side_branch",
        fix_target=True,
        wall_material="porcelain_chevron_tiles",
        wall_color=(0.2, 0.53, 0.8),  # saturated teal (pale rose was only partly detected)
        floor_material="flat",
        floor_color=(0.84, 0.84, 0.86),  # light grey, vs maze4/8 0.68 / maze13 0.42
        background="empty_office",
        luminosity=0.8,  # dim, skybox-only, same as maze5/11
        shadows=False,
        point_light=None,
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
    # Held out -- occupies testing_worlds' test_maze_05 slot.
    "test_maze_05": dict(
        tier="sparse",
        n=6,  # "3 columns x 6 rows" -- n=6; path uses columns 0-2
        cell_size=0.5,
        wall_height=0.3,
        segments=_MAZE19_SEGMENTS,
        extra_chamfers=_MAZE19_PINCH,
        start=(0, 5),  # the room's far corner from the exit
        target=(1, 0),  # corridor's far end
        target_mode="handspec_farthest",
        fix_target=True,
        # RedBricks has no colorOverride, so a tint distinct from mazes 1/7/13
        # isn't possible; wall_color is only hue-matching metadata.
        wall_material="flat",
        wall_color=(0.48, 0.8, 0.2),  # green
        floor_material="carpet_wooly",
        floor_color=(0.55, 0.40, 0.60),  # plum; maze3 red, maze9 blue-grey, maze14 olive
        background="noon_park_empty",
        luminosity=0.9,
        shadows=True,
        # Angled left (toward -x) at cell (3,2), just left of the room and
        # beside the corridor mouth; the ball's cell ranks 7th of 12.
        point_light=(3, 2, 2.0, 2.5, (1.0, 1.0, 1.0), 1.0, (1, 0, 0.7)),
        directional_tint=None,
        clutter=0,
        ball_radius=0.03,
    ),
    "train_maze_20": dict(
        tier="sparse",
        n=7,  # "5 columns x 7 rows" -- n=7; path uses columns 0-2
        cell_size=0.5,
        wall_height=0.3,
        segments=_MAZE20_SEGMENTS,
        # 0.18m square post at the room's centre cell (1,5): >=0.35m of
        # clearance to the decoy and ball cells, >0.6m to every room wall.
        pillars=[(1, 5, 0.18)],
        start=(0, 0),  # far end of the corridor
        target=(2, 6),  # room's far corner
        target_mode="handspec_room_far_corner",
        fix_target=True,
        wall_material="porcelain_chevron_tiles",
        # Medium oak, yellower than the walnut (0.55, 0.38, 0.24) used on
        # mazes 3/8/14 and every wood floor so far.
        wall_color=(0.2, 0.8, 0.73),
        floor_material="checker_image",
        floor_color=(1, 1, 1),
        floor_texture=("textures/checker.png", 2.0),  # 16x16 squares, ~0.22m
        background="empty_office",
        luminosity=1.2,
        shadows=False,
        # Single main light over the arena's exact centre, cell (3,3) for n=7
        # (not over the room or the ball); no fill needed -- corridor and room
        # means are within ~10% and the ball's cell ranks 8th of 13 in the
        # rough per-cell estimate. Intensity kept near the earlier tuned
        # lights (a first draft at 4.0 would have been ~1.6x brighter).
        point_lights=[(3, 3, 2.5, 4.5, (1.0, 1.0, 1.0), 1.6, (1, 0, 0.4))],
        directional_tint=None,
        clutter=0,
        ball_radius=0.05,
    ),
}







def _build_one(name, spec):
    if spec.get("floor_texture"):
        tex_file = (TRAIN_DIR if name.startswith("train_") else TEST_DIR) / spec["floor_texture"][0]
        if not tex_file.exists():
            raise RuntimeError(f"{name}: floor_texture set but {tex_file} doesn't exist")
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

    # Deterministic-seed spawn info: robot heading = direction of the first
    # step along the shortest route toward the other cell, so neither the
    # "canonical" nor the "swapped" spawn faces a wall at t=0.
    def _first_step_heading(a, b):
        _dist, parent = topo._bfs_parents(n, walls, a)
        route = topo._reconstruct_path(parent, b)
        (c0, r0), (c1, r1) = route[0], route[1]
        return {(1, 0): math.pi, (-1, 0): 0.0, (0, 1): math.pi / 2,
                (0, -1): 3 * math.pi / 2}[(c1 - c0, r1 - r0)]
    spawn_pair = (start, target, round(_first_step_heading(start, target), 5),
                  round(_first_step_heading(target, start), 5))

    # Extra fixed starts (seeds start1..start3): the ball stays at `target`;
    # robot cells are picked by farthest-point sampling (BFS distance) from
    # {start, target}, at least 2 steps from the ball where possible, and
    # face the first step of the shortest route to the ball.
    blocked = {(pc, pr) for pc, pr, _ in spec.get("pillars", ())}
    cands = [c for c in path_cells if c not in blocked and c not in (start, target)]
    def _bfs_dist(a):
        return topo._bfs_parents(n, walls, a)[0]
    dist_to_target = _bfs_dist(target)
    far = [c for c in cands if dist_to_target.get(c, 0) >= 2] or cands
    chosen, anchors = [], [start, target]
    anchor_dists = [_bfs_dist(a) for a in anchors]
    while far and len(chosen) < 3:
        best = max(far, key=lambda c: (min(d.get(c, 0) for d in anchor_dists), -far.index(c)))
        chosen.append(best)
        far.remove(best)
        anchor_dists.append(_bfs_dist(best))
    extra_starts = [(c, r, round(_first_step_heading((c, r), target), 5)) for c, r in chosen]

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
        # "render_omit_walls": wall keys dropped from the rendered .wbt only
        # (validation above still sees them) because extra_chamfers supplies
        # a shifted replacement -- e.g. maze12's widened stretch.
        n, walls - set(spec.get("render_omit_walls", ())), start, target, controller="maze_nav",
        wall_color=spec["wall_color"], floor_color=spec["floor_color"],
        cell=spec["cell_size"], wall_material=spec["wall_material"],
        floor_material=spec["floor_material"], background=spec["background"],
        luminosity=spec["luminosity"], cast_shadows=spec["shadows"],
        num_clutter=spec.get("clutter", 0), clutter_seed=f"{name}_clutter",
        wall_height=spec["wall_height"], fix_target=spec.get("fix_target", False),
        target_mode=spec.get("target_mode"),
        point_lights=point_lights, directional_tint=spec.get("directional_tint"),
        ball_radius=spec.get("ball_radius"), valid_cells=[c for c in path_cells if c not in {(pc, pr) for pc, pr, _ in spec.get("pillars", ())}], chamfers=chamfers,
        floor_texture=spec.get("floor_texture"), decoys=spec.get("decoys", ()), pillars=spec.get("pillars", ()), spawn_pair=spawn_pair, extra_starts=extra_starts,
        world_dir=out_dir,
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

    seen = set()
    for row in rows:
        if row["name"] in new_rows_by_name:
            new_row = new_rows_by_name[row["name"]]
            row.update({k: new_row.get(k, row.get(k)) for k in fields})
            seen.add(row["name"])
    # A hand-spec that fills a slot with no pre-existing registry row (e.g.
    # train_maze_20) is appended rather than silently dropped.
    for name, new_row in new_rows_by_name.items():
        if name not in seen:
            rows.append({k: new_row.get(k, "") for k in fields})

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
