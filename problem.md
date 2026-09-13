# maze3 collision: wall-following creep with no distance-proportional feedback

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
