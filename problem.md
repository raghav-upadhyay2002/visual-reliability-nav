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
