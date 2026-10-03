# maze3 collision: wall-following creep with no distance-proportional feedback

> **Superseded maze set (2026-09-21):** the maze-specific bugs documented below (maze3, maze6,
> maze7, maze9, maze11, etc.) were found on the retired 16-maze set (`train_maze_01..12`,
> `test_maze_13..15`), still recoverable via git history and backed up in `old_worlds/`. That set
> has been replaced by a new 20-maze set (see `maze_registry.csv`); these findings are historical
> and the numbered mazes referenced below no longer correspond to the current maze files.

**Source:** `manual_runs/manual-20260913_163315.csv` (train_maze_03, 122s manual-driven trial,
video `maze3_1_1.mp4`), cross-checked against the saved front-camera frames and their color-mask
("edge") images at `manual_runs/images/manual-20260913_163315/`.

## Symptom

Robot drives down a long straight corridor while following the wall on its right, and slowly
scrapes into that same wall from the side after ~8 seconds of otherwise-normal-looking driving.
No evasive turn is ever attempted before impact.

## What the data shows

At t=114.2s the robot locks onto continuous right-wall-following (`wall_right=True`), starting
at a safe 0.221m clearance (`dist_to_nearest_wall_m`). Over the next 7.7 seconds:

| t (s) | dist_to_nearest_wall_m | mean_right | right_density (front cam) | wall_front_right | heading |
|---|---|---|---|---|---|
| 114.21 | 0.221 | 0.45 | 0.164 | False | -1.981 |
| 115.74 | 0.193 | 0.68 | 0.204 | False | -1.979 |
| 117.28 | 0.132 | 0.99 | 0.263 | False | -1.979 |
| 117.79 | 0.112 | **1.0** | 0.298 | False | -1.979 |
| 118.82 | 0.071 | 1.0 | 0.439 | False | -1.979 |
| 120.35 | 0.052 | 1.0 | 0.312 | False | -1.663 |
| 121.89 | **0.038** | 1.0 | 0.433 | False | -1.663 |
| 121.95 | collision (ps2: 112 -> 255.3) | | | | |

Both wheels stay pinned at 5.0/5.0 (full speed, straight) the entire stretch. Heading barely
moves. This is a slow, monotonic drift into the wall, not a sudden misjudgment.

## Root cause

Two signals could in principle have caught this, and neither does:

1. **`mean_right` (right-camera wall-following confidence) saturates to 1.0 at t=117.8s, while
   the robot is still 11cm away from the wall.** It's computed as "% of a bottom-strip crop that
   matches the wall's color" — once the wall fills that whole strip, the value is capped at 1.0
   and cannot go any higher. For the remaining 4+ seconds, as real clearance shrinks from 11cm to
   3.8cm, this signal reports no change at all. There is no proportional/graded distance signal
   feeding the wall-following behavior — it's binary in practice once saturated.

2. **The front camera's own right-zone density (feeds the `wall_front_right` corner-avoidance
   gate) never crosses `WALL_FRAC_THRESHOLD=0.45`,** even at 3.8cm clearance (it tops out around
   0.43-0.44). Direct pixel comparison of the saved frames at 11cm and 3.8cm clearance shows
   they look almost identical in composition — because this wall runs *parallel* to the robot's
   direction of travel (beside it, not ahead of it), so it only ever occupies a narrow sliver on
   the right edge of the front camera's field of view. That fraction is capped by geometry, not
   by actual proximity — it would stay low even at 1cm clearance, because the camera is mostly
   looking down the open corridor ahead, not at the wall it's grazing.

Collision registers via `ps2` (95th-percentile proximity value climbing 112 -> 255.3 in the
final 0.6s) — consistent with a side/front-right flank contact, not a head-on hit.

## Why this matters

This is a distinct failure mode from the previously-documented maze3 seeded-audit collisions
(symmetric-corner gating gap, floor-domination + hue drift) — see
`memory/project_wall_detector_corner_blindspot.md` for the full running list of 8 root causes
found across the clean-baseline audit. This one is specific to wall-*following* (a long, mostly
straight corridor with a wall tracked continuously on one side) rather than wall-*avoidance*
(an oncoming or cornering wall), and neither of the two existing detectors is designed to notice
a slow inward drift once the tracking signal has already saturated.

## Fix candidates (not yet implemented)

- Replace `mean_right`'s binary/saturating output with a distance-proportional signal (e.g. keep
  measuring the *closest row* of the bottom-strip crop, or use ground-truth-free geometric cues
  like the vertical position of the wall/floor boundary in-frame, so it keeps changing as the
  robot gets closer instead of pinning at 1.0).
- Add a proportional correction term to wall-following (steer away in proportion to how "deep"
  `mean_right` has been saturated, or track a target clearance and adjust heading to hold it)
  rather than driving straight at full speed whenever `wall_right` is simply True.
- Alternatively/additionally, widen or reweight the front camera's side zones so a wall running
  parallel to travel can still accumulate enough fraction to trigger `wall_front_right` before
  contact, instead of requiring the wall to be nearly head-on to cross 0.45.

---

# maze5 collision: textured wall's hue sits on the tolerance boundary, flickering the mask

**Source:** `manual_runs/manual-20260913_165610.csv` (train_maze_05, 125.5s manual-driven trial),
matched to `Recording 2026-09-13 165722.mp4` via the on-screen console log ("Trial ended:
collided (t=125.472s)" appears identically in both). Cross-checked against the saved front-camera
frame at collision, `manual_runs/images/manual-20260913_165610/t0125.472s_front.png`.

## Symptom

Robot correctly detects the wall ahead and begins turning away from it with real lead time
(6.4cm clearance) — then the turn gets cancelled partway through, full speed resumes for several
steps, and it collides head-on shortly after.

## What the data shows

Last ~15 logged steps before collision (32ms apart):

| t (s) | wall_ahead | wall_front_right | left_density | right_density | left_vel | right_vel | dist_to_wall_m |
|---|---|---|---|---|---|---|---|
| 125.024 | False | **True** | 0.320 | 0.669 | 0.0 | 5.0 | 0.0636 |
| 125.120 | False | True | 0.441 | 0.551 | 0.0 | 5.0 | 0.0598 |
| 125.152 | False | True | 0.487 | 0.501 | 0.0 | 5.0 | 0.0583 |
| 125.184 | False | **False** | 0.540 | 0.482 | **5.0** | **5.0** | 0.0568 |
| 125.280 | False | False | 0.520 | 0.592 | 5.0 | 5.0 | 0.0479 |
| 125.312 | **True** | False | 0.498 | 0.645 | 0.0 | 5.0 | 0.0449 |
| 125.472 | True | False | 0.633 | 0.482 | 0.0 | 5.0 | **0.0373 (collision)** |

`wall_front_right` requires `right_frac > 0.45 AND left_frac < 0.45`. At t=125.184, `left_density`
crosses 0.45 too (both zones now read "wall" simultaneously), so the gate flips off mid-turn —
both wheels jump back to full speed for 4 more steps while clearance keeps shrinking, and by the
time `wall_ahead` re-triggers (t=125.312) there isn't enough room left to avoid contact.

## Root cause

Pulled the raw pixel HSV values from the point-blank collision frame (the wall fills essentially
100% of the camera view at this range):

- Nominal wall hue from `customData` (`wall_color=0.45,0.5,0.15`) is 34, tolerance band [22, 46].
- Actual **rendered** hue (Fabric-textured material) has **median 46 — sitting right at the edge
  of the band** — with pixel-to-pixel std of **2.3** from the weave texture itself.
- Only **58.9%** of the wall's own pixels pass the mask at this instant, even filling the whole
  frame. The rest drift 1-5 hue units past the boundary (47-51) and get excluded as "not wall."

So the texture isn't making the detector think there's no wall at all — it's making roughly half
the wall's pixels flicker in and out of the mask from frame to frame, because the material's true
color sits right on the tolerance boundary instead of safely inside it. That flicker is exactly
what pushed `left_density` over 0.45 at t=125.184 and cancelled the escape turn.

## Why this matters

This confirms and sharpens the maze5 root cause already tracked in
`memory/project_wall_detector_corner_blindspot.md` (cause #4, textured-material hue
miscalibration — previously observed on a different seed rendering at hue 47). This run shows
it's not a one-off, and reveals a more damaging consequence than reduced density alone: the
flicker actively interrupts a correctly-started, correctly-timed evasive turn.

## Fix candidates (not yet implemented)

- Widen this material's tolerance band (or derive it from the actual in-engine rendered hue
  distribution rather than the nominal `customData` RGB) so the boundary isn't sitting inside the
  texture's natural noise range.
- Once a turn has started (a gate has fired), don't let a *different* zone's momentary
  threshold-crossing cancel it — e.g. require the cancelling condition to hold for several
  consecutive frames too, matching the same debounce already applied to triggering.
- Smooth the density signal (e.g. a short moving average across frames) before comparing to
  `WALL_FRAC_THRESHOLD`, so single-frame texture noise can't flip a gate on its own.

---

# maze6 collision: color mask can't separate wall from floor at all

**Source:** `manual_runs/manual-20260913_171055.csv` (train_maze_06, 5.92s manual-driven trial),
matched to `Recording 2026-09-13 171101.mp4` via the console's "Trial ended: collided (t=5.92s)"
line. Cross-checked against saved frames in
`manual_runs/images/manual-20260913_171055/`.

## Symptom

Robot drives straight into a wall using only the default wall-following curve (left/right wheel
velocities pinned at 5.0/4.25 the entire trial) — no evasive turn is ever attempted, because
none of `wall_ahead`/`wall_left`/`wall_front_right`/`wall_right` fire even once. All three
front-camera zone densities read a flat **0.0** for the whole trial.

## What the data shows

Isolated a clean wall-only patch (upper part of a saved frame, clearly wall) from a clean
floor-only patch (lower part, clearly floor) in the same image:

| Region | Median Hue | Median Saturation | Median Brightness (V) |
|---|---|---|---|
| Wall (nominal hue should be 135, from `customData wall_color=0.4,0.2,0.6`) | **30** | 39 | 50 (dark) |
| Floor (`floor_color=0.97,0.88,0.82`) | 18 | 33 | 194 (bright) |

## Root cause

The wall's actual rendered hue (30) is **105 units away from where the detector expects it**
(135) — not a small drift, the `Plastic{type="padded"}` material renders as a dark, muddy
orange/brown under this maze's dim lighting instead of anywhere near its nominal purple. It also
lands only **12 hue units from the floor's own hue (18)**, with both regions' saturation sitting
right at or just under `MIN_SATURATION=40` (39 and 33). There is no hue/saturation threshold that
could cleanly separate wall from floor here — the two have converged to nearly the same color
signature.

This matches the audit memory's already-documented maze6 cause (#5, wall desaturates below the
floor-exclusion threshold under `Plastic{padded}` + dim `luminosity=0.7`) — but with a twist: the
previously-logged seed found the wall rendering at **median hue ~167-169**; this run finds
**hue 30** on the same maze and material. Same maze, same wall material, two very different
rendered hues across instances — this isn't a single fixed offset that a recalibrated constant
could fix; the material's actual in-engine color appears to shift substantially between runs
(likely viewing angle/distance-dependent shading of the "padded" bump texture, or per-instance
lighting variation), which undermines any fix based on picking a better fixed hue/tolerance band
for this material.

## Why this matters

This is the most severe instance of the color-mask failure found so far in the audit: not a
borderline miss or a flickering signal, but a **complete, whole-trial absence of any wall
detection** — the two colors the detector needs to distinguish have collapsed into
indistinguishable ranges under this maze's specific lighting/material combination.

## Fix candidates (not yet implemented)

- Since the material's rendered hue is unstable across instances/runs, a fixed expected-hue
  precomputed from `customData` (however it's derived) can't be trusted for this material at all
  — would need either a fundamentally different signal (e.g. relative wall/floor separation
  computed per-frame rather than an absolute expected hue) or a material-specific rendering
  calibration pass done at world-generation time, not detector-config time.
- Flag mazes using this wall appearance PROTO (or any material whose in-engine rendered hue swings
  this much) for regeneration with a non-textured/flat-color appearance, since color-based
  detection fundamentally depends on the rendered color being stable and predictable.

---

# maze9 collision: brightness/shadow shift during a turn fakes out the density signal

**Source:** `manual_runs/manual-20260913_171800.csv` (train_maze_09, 104.4s manual-driven trial),
matched to `Recording 2026-09-13 172007.mp4` via the on-screen sim-time counter and console log.

## Two separate findings from this run

### 1. Target never detected — but not because it was misread as floor

`target_pixel_count` is exactly **0 for all 3263 frames** of the full 104s trial — the target's
red color was never seen, not even one pixel. Checking why: the closest the robot ever got to
the target was 1.25m, and even at that closest point the target's bearing was **87.5° off the
robot's heading** — well outside the front camera's field of view the entire time. So this isn't
a color-confusion bug specific to maze9; the target simply never entered the camera's view,
because the wall-following path never pointed toward it. Matches the project's known baseline
finding that the target detector essentially never fires under clean conditions across the whole
dataset (see `memory/project_ral_reliability_paper.md`) — this run is a fresh confirmation of
that same behavior, not a new mechanism.

### 2. Collision: a shadow-to-lit transition during the turn released it too early

| t (s) | wall_front_right | L/C/R density | brightness | dist_to_wall |
|---|---|---|---|---|
| 102.59 | **True** (clean trigger) | 0.40/0.59/0.74 | 69.2 (dark) | 0.056m |
| 103.04 | True (holding) | 0.15/0.48/0.72 | 84.5 | 0.050m |
| 103.68 | True (holding) | 0.17/0.11/0.44 | 141.7 | 0.043m |
| 103.84 | True (hold expires) | 0.15/0.11/0.38 | 149.4 | 0.043m |
| 103.87 | **False** — both wheels jump to full speed | 0.15/0.11/0.37 | 149.5 | 0.043m |
| 104.42 | False | 0.17/0.12/0.43 | 142.2 | **0.038m (collision)** |

The turn triggered correctly and early, on a clean, unambiguous reading (0.74 right-density at
5.6cm clearance). Over the 1.28s the turn held, the frame brightened from 69 to 149 as the robot
rotated — confirmed visually in the saved frames (`t0102.432s_front.png` vs.
`t0103.968s_front.png`): same corner, but a clear shadow-to-lit transition. As it brightened, all
three zone densities collapsed (right zone: 0.74 -> 0.38) because the wall's color washes out at
higher brightness — the same overexposure effect found in the maze3 and maze5 writeups above.
Once the fixed-length turn-hold timer expired, the detector read "no wall" (density had
genuinely dropped under 0.45 by then) and released the turn back to full speed — but real
clearance had barely moved in that whole window (5.6cm -> 4.3cm). The corner hadn't actually
opened up; the brightening view faked the color mask into reporting a clear path. Collision
followed 0.54s later.

## Why this matters

Refines the maze9 entry already in `memory/project_wall_detector_corner_blindspot.md` (previously
attributed purely to "no reverse maneuver in a tight corner, turning in place can't create
clearance"). That's still true, but this run adds the missing piece for *why* the turn gave up
early: a real illumination shift mid-turn caused the density signal to report false progress,
triggering an early release of a turn that hadn't actually solved the corner.

## Fix candidates (not yet implemented)

- Gate the turn-hold's expiry on clearance actually increasing (via a smoothed density trend or
  the ground-truth-free geometric cues already discussed above), not just on density crossing
  back under threshold — so a brightness-driven density drop can't be mistaken for a solved
  corner.
- Normalize each zone's density by the frame's own brightness before comparing to
  `WALL_FRAC_THRESHOLD`, so a lighting change alone can't move a reading across the gate.
- Separately: give the target-seeking behavior some way to look toward the target periodically
  (rather than only ever facing forward along the wall-following path), since the target
  currently has no chance of entering view under this control scheme regardless of corruption.

---

# maze10 confirmation: navigation worked, but the clutter-color risk is real

**Source:** `manual_runs/manual-20260914_194039.csv` (train_maze_10, 122.2s manual-driven trial,
no collision), matched to `Recording 2026-09-14 194133.mp4`. User's own read after watching the
video: "worked as intended, only issue is the object looks red."

## What the data confirms

Both halves of that read check out:

- **Navigation worked cleanly this run.** `collided=False` for the entire 122.2s trial, the robot
  passed within 0.61m of `clutter_box_0` at closest approach and avoided it without incident, and
  wall-following stayed steady throughout (`wall_right=True, mean=1.0`, no erratic gating).
- **The "looks red" observation is not just a visual impression — it's the literal detection
  band.** `clutter_box_0`'s defined color (`baseColor 0.6 0.27 0.3492`) computes to **hue 173**,
  which sits squarely inside `detect_target`'s own red-detection range (`[170, 180]`). This is
  the same mechanism already documented for maze10 above (a fixed hue-rotation used to generate
  clutter color from the wall color, landing in the red band for this maze's wall hue) — this
  run is a second, independent confirmation of the same root cause via a completely different
  trial.
- This run didn't actually trigger a false chase (`target_pixel_count` stayed 0 even at the
  0.61m closest approach) — so whether the bug manifests as an actual chase-and-collide (as it
  did in the seeded-audit trial documented above) looks approach-angle/seed dependent, not
  guaranteed every time the robot passes nearby.

## Why this matters

Independent confirmation, from a different run/session, that the clutter color for maze10 sits
inside the target's own detection band — not a one-off artifact of the seeded-audit trial.
Reinforces that the fix is a color/generation-formula change (as already recommended above),
not something that will go away with a different spawn or seed.

---

# maze7 confirmation: permanent spin-lock, floor reads as wall in every direction

**Source:** `manual_runs/manual-20260914_200712.csv` (train_maze_07, 39s manual-driven trial,
never collides, never moves), matched to `Recording 2026-09-14 200722.mp4` via the console log
and on-screen sim clock.

## What the data confirms

Fresh, independent reproduction of the maze7 spin-lock already documented in the audit memory:

- Robot stays frozen in a ~5cm box (`robot_x` -3.26..-3.21, `robot_y` -3.25..-3.20) for the
  entire 39s trial. `left_velocity=0.0` for 99.9% of frames, `right_velocity` locked at 5.0 —
  permanent turn-in-place. Total unwrapped heading rotation: **32.6 rad (~5.2 full turns)**.
- `wall_ahead=True` for 99.9% of frames, with all three zone densities pinned at **0.94-1.0**
  (i.e. "100% wall" in every direction it faces).
- The saved front-camera frames show mostly **open floor** — visually nothing like a boxed-in
  cell.

Isolated the floor region from a saved frame and recomputed the actual color mask directly:

| Region | Median Hue | Median Saturation |
|---|---|---|
| Floor (`floor_color=0.82,0.95,0.95`) | **101** | 61 |
| Wall's expected band (`wall_color=0.1,0.5,0.55`, nominal hue 93) | [81, 105] | ≥40 required |

Floor hue (101) sits *inside* the wall's own tolerance band, and floor saturation (61) clears the
`MIN_SATURATION=40` floor-exclusion gate easily — so 100% of the floor patch's pixels pass the
wall mask. Recomputing the mask on the full saved frame gives L/C/R = 1.0/1.0/0.86, matching the
logged 0.94-1.0 almost exactly.

Same root cause as the seeded-audit finding (cause #6: wall/floor colors insufficiently
separated once actually rendered) — this is a second, independent confirmation on a fresh
manual session, not a one-off.

## One extra detail

The console log shows `Target detected! Direction: right` firing correctly several times during
the spin — the real target ball does rotate into the camera's view periodically, and the target
detector itself works fine here. The robot just never acts on it, because the false
`wall_ahead=True` signal keeps navigation stuck in avoidance mode the whole time.

## Why this matters

Confirms the maze7 spin-lock is reproducible outside the original seeded-audit trials, on a
completely different session/date — strengthens the case that this is a deterministic
consequence of this maze's specific wall/floor color pair rather than a rare seed-dependent
fluke.

---

# maze11 confirmation: same spin-lock, baked into the raw customData colors

**Source:** `manual_runs/manual-20260914_201504.csv` (train_maze_11, 56s manual-driven trial,
never collides, never moves), matched to `Recording 2026-09-14 201704.mp4`.

## What the data confirms

Same signature as maze7, same root cause family, on a different maze:

- Frozen in a ~5cm box the entire 56s trial, `left_velocity=0.0` for 99.9% of frames,
  `wall_ahead=True` 99.9%, **~7.4 full rotations** spun in place.
- The saved front frame shows mostly open (dark, cobblestone-textured) floor — yet logged
  densities read 0.62/0.77/0.81, all comfortably above `WALL_FRAC_THRESHOLD=0.45`.

Unlike maze7 (where the miscalibration only appeared once actually rendered in-engine), maze11's
bug is baked directly into the raw `customData` colors — no rendering surprises needed:

| | Hue | Saturation |
|---|---|---|
| Wall (`wall_color=0.28,0.3,0.35`) | 112, band `[100,124]` | 52 |
| Floor (`floor_color=0.15,0.15,0.25`), nominal | **120** (inside the wall's band) | **101** (far above the 40 floor) |

The maze generator picked a floor color that was never going to be separable from this wall
color, even before any lighting/rendering is applied.

## Why this matters

Second independent confirmation (after maze7) that this class of bug is a genuine maze-generation
defect — the random wall/floor color picker has no check keeping the two colors far enough apart
in hue+saturation space — rather than something tied to a specific seed or rendering quirk.

---

# Tried and rejected: classical CV replacements for the color mask (offline test only)

**Motivation:** maze7/maze11's spin-lock and maze6's total detection failure are all
color-mask problems. Before touching maze colors or detector thresholds, tested whether two
classical CV pipelines could replace `ColorWallDetector` outright: (1) Canny edge detection ->
morphological dilation -> Hough Line Transform, (2) thresholding -> morphological closing ->
contour detection. Tested offline against representative saved frames from every maze already
investigated (maze3, 5, 6, 7, 9, 10, 11) -- no Webots simulation time spent, just the existing
saved PNGs run through both pipelines in a scratch script.

## Pipeline A (Canny -> dilate -> Hough): rejected, fails in the worst possible way

| Frame | Ground truth | L/C/R line density |
|---|---|---|
| maze5, point-blank collision (wall fills 100% of frame) | Wall, as close as physically possible | 0.000 / 0.000 / 0.000 |
| maze7, open-floor frame (the spin-lock bug) | No wall nearby | 0.366 / 0.274 / 0.096 |

Backwards on both ends. A flat wall filling the entire frame has almost no texture/contrast left
to form Canny edges from -- confirms in numbers what `vision.py`'s own docstring already warned
about (edge detection "stopped working once every wall became a flat, unshaded color"). Meanwhile
maze7's actual open floor has more visible texture than a real wall does, so it generates *more*
Hough lines than a wall would -- exact same false-positive-on-floor bug we're trying to fix,
just reached through a different signal.

## Pipeline B (threshold -> morphological close -> contour): better, still not sufficient

| Frame | Ground truth | L/C/R wall-region fraction |
|---|---|---|
| maze5, point-blank collision | Wall, point-blank | 0.878 / 0.910 / 0.908 (correct) |
| maze9, tight corner | Real close wall | 0.736 / 0.818 / 0.900 (correct) |
| maze7, open-floor frame | No wall nearby | 0.500 / 0.440 / 0.176 (false positive) |
| maze11, open-floor frame | No wall nearby | 0.345 / 0.309 / 0.286 (false positive) |

Correctly reads point-blank/close walls as strongly "wall" (something Pipeline A completely
fails at). But Otsu thresholding produces two classes with no inherent label for which one is
"wall" -- unlike `ColorWallDetector`, which has `customData`'s wall color as a ground-truth
reference to check against. The quick class-selection heuristic tried here (whichever region
touches the top of the frame) isn't reliable enough to avoid picking the floor's own large flat
region on exactly the two mazes (7, 11) this was meant to fix.

## Decision

Neither classical pipeline is a clean drop-in replacement, and iterating further on hand-crafted
heuristics (better class-selection rules, adaptive thresholding, etc.) has diminishing expected
value here -- the user's call: defer a real fix for this class of bug to **Baseline 3**, a
learned perception approach (transformer / deep learning / reinforcement learning based), rather
than continuing to hand-tune classical CV. The maze7/maze11/maze6 color-mask bugs stay open in
the meantime, tracked as-is above and in `memory/project_wall_detector_corner_blindspot.md`.

# Baseline 2 (RelativeColorWallDetector) collides more than Baseline 1 across almost every condition

**Source:** full 792-trial corruption sweep, both detectors, `eval/results/baseline1_full_corruption_sweep/`
and `eval/results/baseline2_full_corruption_sweep/` (2026-09-15), cross-checked by recomputing both
masks directly on saved right-camera frames (`eval/results/*/trials/images/`).

## Symptom

Aggregate outcome across all 792 trials: Baseline1 (absolute, fixed `MIN_SATURATION=40`) collides in
581/792 (73.4%), times out in 210/792. Baseline2 (relative, 25th-percentile-of-candidates saturation
floor) collides in 700/792 (88.4%), times out in only 92/792. Baseline2 is mostly converting
Baseline1's timeouts into collisions, not into successes. The effect is present even on **clean**
frames (no corruption at all): 12/22 vs 19/22 collided. In every one of the 7 clean trials where the
two baselines' outcomes differ, it is always B1=timeout / B2=collided, never the reverse, and B2's
minimum wall clearance in those trials is consistently tighter (e.g. train_maze_01-clean-seed0: B1
bottoms out at 0.059m and recovers indefinitely; B2 crosses to 0.039m and collides).

Per corruption type, B2's collision rate is higher than B1's in every type except `brightness_contrast`
(where B2 is *lower*, 80.0% vs 90.0% -- see mechanism below, this is the one case that confirms the
design intent actually works). The starkest gap is on `defocus_blur`/`motion_blur` (B1 ~50% collision,
i.e. mostly timeouts, vs B2 ~83-85%) -- corruption types that don't touch hue/saturation at all, which
rules out any corruption-interaction explanation and points to something structural in the relative
detector itself.

## Root cause (confirmed by recomputing both masks pixel-for-pixel on saved frames)

`_relative_color_mask()` (`vision_color_relative.py`) sets each frame's saturation floor to the
25th percentile of that frame's own hue-matching *candidate* pixels, on the assumption that the
bottom of that population is floor/noise, not genuine wall. That assumption only holds if the
candidate population actually contains a meaningful low-saturation noise tail. Checking the wall
colors used by all 11 training mazes on their first clean frame shows it usually doesn't: 10 of 11
mazes have candidate-pixel saturation *medians* of 91-173 (out of 255) -- these wall colors are
already vivid/highly saturated by construction. Taking the 25th percentile of a population like
that lands at 89-171, i.e. **far above** the fixed 40 floor -- not because it's trimming noise, but
because it's cutting a genuine bottom quartile of real (if slightly less-saturated, e.g.
grazing-angle or partially-lit) wall pixels, every single frame:

| maze | wall RGB | candidate median sat | B2's picked floor | fixed_frac | relative_frac |
|---|---|---|---|---|---|
| train_maze_01 | (0.15,0.35,0.75) | 165 | 163 | 0.987 | 0.798 |
| train_maze_02 | (0.45,0.15,0.65) | 150 | 148 | 0.991 | 0.895 |
| train_maze_03 | (0.10,0.55,0.50) | 155 | 153 | 0.987 | 0.743 |
| train_maze_05 | (0.45,0.50,0.15) | 136 | 121 | 0.990 | 0.759 |
| train_maze_07 | (0.10,0.50,0.55) | 173 | 171 | 1.000 | 0.834 |
| train_maze_09 | (0.15,0.45,0.20) | 144 | 142 | 0.983 | 0.879 |
| train_maze_10 | (0.30,0.40,0.55) | 91  | 89  | 0.978 | 0.778 |
| train_maze_06 | (0.40,0.20,0.60) | 43  | 38  | 0.054 | 0.064 (already a known separate bug -- see below) |

This directly and consistently produces a weaker `right_density`/`mean_right` signal for Baseline2
(confirmed in aggregate: mean `mean_right` 0.450 for B1 vs 0.386 for B2 across all 792 trials), which
means the debounced `wall_right`/`wall_front_right` flags cross `WALL_FRAC_THRESHOLD=0.45` later and
less often, letting the robot creep measurably closer to the wall before any correction -- exactly
what the per-trial clearance comparison shows.

**The one case where this design is a net win, and it's exactly the case it was built for:**
`brightness_contrast` desaturates the whole frame (`s_factor` as low as 0.15 at severity 5). On a
sampled train_maze_01 frame at severity 5, the fixed detector reads **0.0% wall pixels** (every
candidate is below the fixed 40 floor -- total blindness) while the relative detector's floor adapts
down to 25 and still reads 96.0% wall pixels correctly. This is the one corruption type where B2
beats B1 in the aggregate table (80.0% vs 90.0% collision) -- proof the adaptive-floor idea is sound
in the regime it targets (severe desaturation), but actively counterproductive in the far more common
regime (normally-saturated frames), because the maze wall colors are already saturated enough that
there's no noise tail to trim in the first place.

`train_maze_06`'s tiny candidate-pixel count (410 px, vs ~4900-5000 for most other mazes) and its
floor landing near/below 40 is the previously-documented total-color-mask-failure bug (see the
"Tried and rejected" section above / `project_wall_detector_corner_blindspot.md`) -- a different,
already-known root cause, not this one.

## Not yet fixed

This is a diagnosis only, not a fix. Candidate directions for a future iteration (not implemented):
lower the percentile (e.g. 5-10th instead of 25th) so it only trims genuine outliers; cap the floor
at or near the fixed 40 rather than letting it float arbitrarily high; or derive the floor from the
whole frame's saturation distribution (the originally-planned design) rather than the hue-matched
candidates only, so it no longer inherits the candidate population's own high baseline saturation.
