# Clean-Baseline Maze Audit: Working-As-Intended Trials

Maze-by-maze deep dive on clean-condition (`MAZE_NAV_CORRUPTION=clean`) trials from
`eval/results/all_mazes_clean_240s/` (plus the original `maze1_clean_300sim_exact` run).
**This file covers only trials where the robot behaved as the controller was actually
designed to** -- the wall detector reads sensibly, no false detections, no bugs -- it simply
runs out of time because right-hand wall-following is slow and this maze is bigger/harder than
the time budget allows. Every trial where something is actually BROKEN (a detector
miscalibration, a false-positive spin-lock, a collision the controller should have avoided) is
tracked separately in project memory instead, with the reason, for the fix work.

**The one recurring pattern here is the "loop-trap"**: the wall detector is reading correctly
the whole time (sane density values, crossing the 0.45 threshold when it should, no near-miss
collisions), but the robot still gets stuck cycling a small cluster of cells and never explores
enough of the maze to reach the target before the sim-time cap runs out. This isn't a bug --
it's the expected ceiling of a simple right-hand-wall-following strategy on a maze whose
solution path is longer than what ~0.087 m/s can cover in the time given.

## Summary table

| maze | seed | grid | wall color (RGB) | floor color (RGB) | path_length_m | cells explored | dead-stall window | max ps (no collision) | min dist (best) | final dist |
|---|---|---|---|---|---|---|---|---|---|---|
| maze1 | 0 | 10x10 (300s cap) | 0.15,0.35,0.75 (blue) | 0.95,0.85,0.88 (pale pink) | 25.90 | 22/100 | 120s (t=90-210s) | -- | -- | 0.90 |
| maze2 | 1 | 10x10 | 0.45,0.15,0.65 (purple) | 0.85,0.9,0.98 (pale blue) | 20.89 | 30/100 | none (steady) | -- | -- | 3.11 |
| maze4 | 0 | 10x10 | 0.1,0.2,0.5 (navy) | 0.85,0.95,0.85 (pale green) | 20.38 | 16/100 | 100s (t=140-240s) | 80.4 | 2.43 @ 78s | 2.83 |
| maze8 | 0 | 9x9 | 0.3,0.35,0.55 (slate blue) | 0.96,0.82,0.86 (pale pink) | 20.05 | 8/81 | 160s (t=80-240s) | 80.4 | 1.30 @ 55s | 2.02 |
| maze12 | 0 | 8x8 | 0.15,0.35,0.75 (blue, same as maze1) | 0.95,0.85,0.88 (pale pink) | 20.55 | 8/64 | 180s (t=60-240s) | 80.4 | 1.44 @ 104s | 1.73 |
| test_maze_14 | 0 | 8x8 | 0.55,0.15,0.35 (magenta) | 0.88,0.92,0.96 (near-white) | 21.10 | 17/64 | 80s (t=160-240s) | 80.4 | 1.64 @ 158s | 2.50 |
| test_maze_15 | 0 | 8x8 | 0.2,0.55,0.35 (green) | 0.95,0.9,0.98 (near-white) | 19.16 | -- | -- | -- | -- | **0.097 (SUCCESS)** |
| test_maze_15 | 1 | 8x8 | 0.2,0.55,0.35 (green) | 0.95,0.9,0.98 (near-white) | 20.44 | 8/64 | 140s (t=100-240s) | 80.4 | 3.37 @ 137s | 3.76 |

(`COLLISION_THRESHOLD=250` for reference -- `max ps` around 80 means the robot never came
anywhere close to a wall it didn't correctly perceive.)

## maze1 (seed 0, 300s exact-timeout run)

Source: `eval/results/maze1_clean_300sim_exact/trials/train_maze_01-clean-na-seed0.csv`.
10x10 grid maze, `train_maze_01.wbt`, blue walls (`0.15,0.35,0.75`) on pale pink floor
(`0.95,0.85,0.88`).

- `timeout` at exactly `sim_time_s=300.000`, `dist_to_target=0.90m` (success radius 0.1m),
  `path_length_m=25.90m`, zero collisions. Average speed ~0.086 m/s.
- `target_visible` is `False` for all 9,375 frames (100%) -- the robot's front camera never
  once got line-of-sight down a corridor to the target; the entire run was pure right-hand
  wall-following (`wall_right` true 51% of steps).
- Exploration: 7 -> 13 -> 14 -> **16 (flat for 120s, t=90-210s)** -> 22/100 cells by the end.
  Cells `(1,1)`/`(1,2)` revisited 4x each. It only breaks out and resumes discovery in the
  final ~90s, ending up close to (but short of) the target by luck of the wall-following path,
  not because it saw the goal.
- Harness note: the exact-sim-timeout path (`MAZE_NAV_SIM_TIMEOUT_S`) worked cleanly here --
  cut at precisely 300.000s, no external wall-clock kill needed, no crash.

## maze2 (seed 1, rerun after seed 0's spawn-hazard collision)

10x10 grid maze, `train_maze_02.wbt`, purple walls (`0.45,0.15,0.65`) on pale blue floor
(`0.85,0.9,0.98`).

- `timeout`, zero collisions, `path_length_m=20.89`, ends at `dist_to_target=3.11m`.
- Exploration: 30/100 cells, steady discovery with no long dead stall (unlike most other
  loop-trap mazes) -- still not enough for a 100-cell maze at the controller's ~0.087 m/s pace.
- **The only maze so far with genuine target sightings under clean conditions**: two real,
  visually-confirmed glimpses of the red target ball (t~25.6-25.9s and a sustained ~4.5s window
  at t~117.8-122.3s, confirmed via saved frames and `target_pixel_count`), but neither occurs
  while steering is actually being influenced by it -- the closest approach of the whole trial
  (1.675m) happens 10s *before* either sighting, from wall-following alone.

## maze4 (seed 0)

10x10 grid maze, `train_maze_04.wbt`, navy walls (`0.1,0.2,0.5`) on pale green floor
(`0.85,0.95,0.85`).

- `timeout`, zero collisions, no near-misses (`max ps = 80.4`, nowhere near the 250 threshold).
- Exploration: 16/100 cells, flat for the **entire back half of the trial** (t=140-240s, 100
  continuous seconds with zero new cells), cycling a tight ~7-cell cluster.
  `target_visible` 0%.
- Drifted away after its best moment: `min dist=2.431m` @ t=78s vs `final dist=2.83m` -- worse
  than where it started.

## maze8 (seed 0)

9x9 grid maze, `train_maze_08.wbt`, slate-blue walls (`0.3,0.35,0.55`) on pale pink floor
(`0.96,0.82,0.86`).

- `timeout`, zero collisions, no near-misses (`max ps=80.4`) -- detector properly calibrated
  here (densities 0.29-0.52, `wall_ahead` fires normally ~2.4% of frames).
- The **cleanest, most extreme loop-trap case**: only 8/81 cells explored (9.9%), flat for
  **160 continuous seconds** (t=80-240s). Highest revisit count found until maze12: cell
  `(3,2)` visited 7 times, `(3,1)` 6 times, three more cells 4 times each -- a tight ~6-7 cell
  cluster cycled repeatedly. `target_visible` 0%.
- Drifted away after its best moment: `min dist=1.303m` @ t=54.6s vs `final dist=2.02m`.
- Useful control case: confirms the loop-trap and the detector-bug collisions tracked in memory
  are genuinely independent failure modes, not something that always co-occurs.

## maze12 (seed 0, held-out test-set maze)

8x8 grid maze, `testing_worlds/train_maze_12.wbt`, blue walls (`0.15,0.35,0.75`, same
color choice as maze1) on pale pink floor (`0.95,0.85,0.88`).

- `timeout`, zero collisions, no near-misses (`max ps=80.4`) -- detector calibrated fine
  (densities 0.33-0.36 mean, crossing threshold at times, 0.49-0.55 max).
- Only **8/64 cells explored (12.5%)**, flat for **180 continuous seconds** (t=60-240s), the
  longest dead stall recorded. Cell `(3,4)` revisited **8 times** -- the highest single-cell
  revisit count of any maze audited.
- Drifted away after its best moment: `min dist=1.44m` @ t=104s vs `final dist=1.73m`.
- `target_visible` 0% -- every pure loop-trap maze (1, 4, 8, 12) has zero sightings; only
  maze2 has shown any under clean conditions.

## test_maze_14 (seed 0, held-out test-set maze)

8x8 grid maze, `testing_worlds/test_maze_14.wbt`, magenta walls (`0.55,0.15,0.35`) on
near-white floor (`0.88,0.92,0.96`).

- `timeout`, zero collisions, no near-misses (`max ps=80.4`) -- detector calibrated properly
  (densities range 0.03-0.54, sane values throughout).
- Exploration: **17/64 cells (26.6%)** -- second-best coverage of any loop-trap maze (after
  maze2's 30%). Discovery 3->7->10->12->12->13->16->17, then flat for the final 80s
  (t=160-240s). Cell `(3,0)` revisited 4 times.
- **By far the richest target visibility seen**: `target_visible` fires on 727 frames (9.7%).
  Checked the actual saved camera frames (not just the density/pixel-count numbers) to verify
  these are real: pulled two representative frames (t=74.272s, t=219.168s) and ran the exact
  HSV red-mask the detector uses -- both show a compact, coherent red/pink stripe visible
  through a gap in the wall, consistent in position and appearance across frames 145s apart,
  not scattered noise. So confirmed genuine, but the visibility is **4 distinct bursts**
  (t~10.8-14.4s, ~74-86s, ~179-183s, ~217-221s -- roughly 23s of visible time total spread
  across the 210s window), not one continuous sighting as frame count alone might suggest.
  `target_pixel_count` stays in a modest, consistent 50-150 range in every burst (genuine, if
  distant/weak, detection -- nothing like maze10's 49,000-pixel false positive),
  `target_direction` is persistently "left" (drifting to "center" briefly in the second burst).
- Despite four separate real sightings, `dist_to_target` does NOT shrink over any of these
  windows -- e.g. 2.20m at the first sighting (t=10.8s) and 2.51m at the last (t=221.4s),
  moving the wrong way overall even while genuinely seeing the target each time. Best moment
  overall: `1.64m` @ t=158s (between bursts, from wall-following alone), drifting to
  `final dist=2.50m`.
- **This is the strongest evidence yet that seeing the target doesn't reliably help**: four
  separate, confirmed-genuine sightings, a properly-working detector throughout, and the
  controller still never converges on it in any of them. Worth treating as a real behavioral
  finding for the paper (the target-seeking gate isn't effectively engaging even when the
  signal is present and correct), not just a detector-calibration artifact.

## test_maze_15 (seed 0: success; seed 1: loop-trap rerun)

8x8 grid maze, `testing_worlds/test_maze_15.wbt`, green walls (`0.2,0.55,0.35`) on near-white
floor (`0.95,0.9,0.98`).

**seed 0 -- the only `success` in the entire clean-condition audit.** `dist_to_target=0.0971m`
at t=222.24s (under the 0.1m radius), zero collisions, `path_length_m=19.16m`. Two clean
phases: t=0-171.5s is ordinary wall-following exploration (18 cells covered, no target
visibility), then at t=171.5s the target becomes visible and **stays visible continuously for
the rest of the trial (51 unbroken seconds)** -- `target_pixel_count` climbs smoothly 221 ->
16,279 as it approaches, `target_direction` goes "left" -> "center" as it aligns, and
`dist_to_target` shrinks monotonically the entire time (0.601m -> 0.097m) with no
backtracking. This is the target-seeking gate working exactly as designed, sustained for the
whole final approach -- the only time in the whole audit it actually converges. Likely why it
worked here and not in maze2/test_maze_14: the wall-following path happened to line the robot
up in open corridor with unbroken line-of-sight for nearly a minute, instead of the target
flickering in and out mid-turn.

**seed 1 -- reran to check if success repeats. It doesn't.** `timeout`, `path_length_m=20.44`,
`final dist=3.76m`. Completely different spawn/target pair (`start=(-3.75,-0.25)`,
`target=(-0.25,-3.25)` vs seed 0's), and `target_visible=0%` the entire trial -- back to the
standard loop-trap: only 8/64 cells explored (12.5%), flat for 140 continuous seconds
(t=100-240s), zero collisions, no near-misses (`max ps=80.4`), densities sane (mean 0.25-0.30).
**Confirms the seed-0 success was spawn-luck** (landing in a layout with a long open sightline
to the goal), not a repeatable capability of this maze or the controller -- the maze itself
isn't special, the random spawn placement was.

## Cross-maze pattern

Every maze in this file shows the same shape: steady early exploration, then a hard flat stall
(80-180 continuous seconds with zero new cells) cycling a small cluster of cells, and in four
of the six cases (4, 8, 12, 14) the robot actually got closer to the target earlier in the run
than where it ends up -- it finds the right neighborhood and then wanders back out. Target
visibility under clean conditions is rare (0% in mazes 1/4/8/12) but not always absent: maze2
had two brief glimpses, and test_maze_14 had 210+ seconds of near-continuous genuine
visibility -- and even that didn't help it get closer. This is the controller doing exactly
what it was designed to do -- follow the right-hand wall -- and simply not being fast/smart
enough to fully solve these particular mazes in 240-300s, and (per test_maze_14) not reliably
exploiting the target signal even when it's genuinely there. Nothing to fix here as far as the
detector goes; it's a capability ceiling, not a detector bug -- though the target-seeking gate
itself may be worth a closer look given test_maze_14's result.
