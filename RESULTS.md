# Results — Three-Week Update

Direct answers to the three questions from the kickoff email, structured around the three work
items requested for this update. Everything below is measured, not guessed — from a full test
sweep of 792 runs per detector (11 training mazes x [clean + 7 kinds of camera corruption] x 5
severity levels x 2 seeds) plus a failure-prediction model trained on the same runs. Every number
is reproducible: `python eval/run_eval.py --world-set train --timeout 300` regenerates the sweep
(see `README.md`), and `eval/predictor/artifacts/v1/metrics.json` plus its saved per-row
predictions back every number in the prediction section without needing to retrain anything.

"The current controller" means the main wall-detector (`ColorWallDetector`, fixed
color-saturation cutoff). A second detector (`RelativeColorWallDetector`, adaptive cutoff) is
compared against it in Part 2.

**The three things you asked to understand, answered up front:**

1. **How well does the current controller navigate under clean conditions?** Poorly — 0% success
   across 22 clean runs. See Part 1a.
2. **Which corruptions cause failures, and how do rates change with severity?** All of them make
   things worse or equal to clean, never better, and split into two clear groups by mechanism. See
   Part 1b.
3. **Can we detect an unreliable decision before it fails?** Yes, measurably better than naive
   brightness/blur rules, but with real limits — false alarms remain the open problem. See Part 3.

---

## Part 1: Analysis of existing results

### 1a. Clean-condition baseline, and what actually goes wrong (obstacle detection / target detection / action selection)

**We ran the robot on all 11 training mazes, 2 seeds each (22 runs), camera completely clean.
Result: 0/22 succeeded, 12/22 (54.5%) crashed, 10/22 (45.5%) timed out at 240 simulated seconds.**
Since clean performance is this poor, we dug into *why* before looking at corruption at all — every
failure below was individually traced to a specific mechanism, not just labeled "crashed."

| Maze | Seed 0 | Seed 1 |
|---|---|---|
| 1 | timeout (240.0s) | timeout (240.0s) |
| 2 | collided (5.7s) | timeout (240.0s) |
| 3 | collided (3.9s) | collided (66.3s) |
| 4 | timeout (240.0s) | timeout (240.0s) |
| 5 | collided (2.8s) | collided (18.0s) |
| 6 | collided (3.6s) | collided (3.3s) |
| 7 | timeout (240.0s) | timeout (240.0s) |
| 8 | timeout (240.0s) | collided (54.6s) |
| 9 | collided (53.8s) | collided (163.9s) |
| 10 | collided (83.5s) | timeout (240.0s) |
| 11 | timeout (240.0s) | collided (13.4s) |

**What went wrong, sorted into the categories you asked for:**

| Category | Mazes | What went wrong |
|---|---|---|
| **Obstacle (wall) detection — signal genuinely broken** | 6 | Wall material renders desaturated under this maze's dim lighting, dropping below the color-detector's floor-exclusion cutoff. All 3 zone densities stay pinned near zero the whole trial; the robot never even attempts an evasive turn. |
| **Obstacle detection — false positive (the floor reads as a wall)** | 7, 11 | These two mazes' wall and floor colors render too close together. The camera sees ordinary open floor and reports "wall in every direction," so the robot spins in place in a ~5cm box for the entire run (confirmed in the logs: `left_velocity=0.0` for 7499/7500 steps on maze 7; visually confirmed on the saved frame too — the first frame is mostly open floor with the wall only a thin strip near the horizon). |
| **Obstacle detection — correct signal, but the decision logic doesn't act on it** | 3 (seed 0), 5, 9 | Three distinct sub-cases: (i) a symmetric inside-corner where both `wall_left` and `wall_front_right` require the *other* side to read clear, so with a wall on both sides at once neither gate ever fires (maze 3, seed 0); (ii) a true dead-end/tight-corner cell where the detector fires correctly and early, but the controller has no reverse/backup maneuver — only forward-drive and turn-in-place — so it can't create clearance once wedged in (maze 5, seed 0; maze 9); (iii) a wall running parallel to the robot's own heading only ever occupies a thin sliver of the front camera's field of view, so the front-camera gate never crosses its threshold regardless of true proximity, while the separate right-camera wall-following signal saturates to its maximum near-instantly and then gives zero further warning as the robot keeps drifting closer (maze 3, seed 1). |
| **Target detection — false positive** | 10 | A background decorative prop's color happens to fall inside the target detector's red hue band. The robot actively steers toward and chases the prop, confirmed by its pixel-count signal ballooning to 49,000 while the real target gets farther away. |
| **Action selection / exploration efficiency** | 1, 2, 4, 8 | No detector bug — the robot wall-follows cleanly with zero or one collision, but never purposefully steers toward the target. This is really a consequence of the next row. |
| **Target detection — false negative (the deepest, most general issue)** | all 22 runs | Across all 22 clean runs, the target is visible in **0 frames** for 17 of them; the other 5 only glimpse it briefly. The robot is essentially always driving blind to where the target actually is, wall-following and hoping to bump into it by chance rather than steering toward it on purpose. This is the reason "finishing the maze" almost never happens, independent of any corruption question — and it's a separate, deeper problem from visual-reliability-under-corruption that this project should flag for scoping, not something a better wall detector or predictor fixes. |

Full pixel-level evidence for every mechanism above is in `problem.md`.

### 1b. Corruption sweep: success / collision / timeout / completion time, by type and severity

Full table, current controller, **n = 22 runs per row** (11 mazes x 2 seeds):

| Corruption type | Severity | Success | Collision | Timeout | Completion time (successful runs) |
|---|---|---|---|---|---|
| clean | — | 0/22 (0%) | 12/22 (54.5%) | 10/22 (45.5%) | — |
| brightness_contrast | 1 | 0/22 (0%) | 16/22 (72.7%) | 6/22 (27.3%) | — |
| brightness_contrast | 2 | 0/22 (0%) | 17/22 (77.3%) | 5/22 (22.7%) | — |
| brightness_contrast | 3 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| brightness_contrast | 4 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| brightness_contrast | 5 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| low_illumination | 1 | 0/22 (0%) | 13/22 (59.1%) | 9/22 (40.9%) | — |
| low_illumination | 2 | 0/22 (0%) | 19/22 (86.4%) | 3/22 (13.6%) | — |
| low_illumination | 3 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| low_illumination | 4 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| low_illumination | 5 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| noise | 1 | 0/22 (0%) | 12/22 (54.5%) | 10/22 (45.5%) | — |
| noise | 2 | 0/22 (0%) | 17/22 (77.3%) | 5/22 (22.7%) | — |
| noise | 3 | 0/22 (0%) | 20/22 (90.9%) | 2/22 (9.1%) | — |
| noise | 4 | 0/22 (0%) | 21/22 (95.5%) | 1/22 (4.5%) | — |
| noise | 5 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| occlusion | 1 | 0/22 (0%) | 11/22 (50.0%) | 11/22 (50.0%) | — |
| occlusion | 2 | 0/22 (0%) | 13/22 (59.1%) | 9/22 (40.9%) | — |
| occlusion | 3 | **1/22 (4.5%)** | 15/22 (68.2%) | 6/22 (27.3%) | **89.7s** (one run only) |
| occlusion | 4 | 0/22 (0%) | 21/22 (95.5%) | 1/22 (4.5%) | — |
| occlusion | 5 | 0/22 (0%) | 22/22 (100%) | 0/22 (0%) | — |
| reduced_fov | 1 | 0/22 (0%) | 13/22 (59.1%) | 9/22 (40.9%) | — |
| reduced_fov | 2 | 0/22 (0%) | 16/22 (72.7%) | 6/22 (27.3%) | — |
| reduced_fov | 3 | 0/22 (0%) | 20/22 (90.9%) | 2/22 (9.1%) | — |
| reduced_fov | 4 | 0/22 (0%) | 20/22 (90.9%) | 2/22 (9.1%) | — |
| reduced_fov | 5 | 0/22 (0%) | 20/22 (90.9%) | 2/22 (9.1%) | — |
| defocus_blur | 1 | 0/22 (0%) | 12/22 (54.5%) | 10/22 (45.5%) | — |
| defocus_blur | 2 | 0/22 (0%) | 12/22 (54.5%) | 10/22 (45.5%) | — |
| defocus_blur | 3 | 0/22 (0%) | 11/22 (50.0%) | 11/22 (50.0%) | — |
| defocus_blur | 4 | 0/22 (0%) | 10/22 (45.5%) | 12/22 (54.5%) | — |
| defocus_blur | 5 | 0/22 (0%) | 10/22 (45.5%) | 12/22 (54.5%) | — |
| motion_blur | 1 | 0/22 (0%) | 11/22 (50.0%) | 11/22 (50.0%) | — |
| motion_blur | 2 | 0/22 (0%) | 11/22 (50.0%) | 11/22 (50.0%) | — |
| motion_blur | 3 | 0/22 (0%) | 10/22 (45.5%) | 12/22 (54.5%) | — |
| motion_blur | 4 | 0/22 (0%) | 11/22 (50.0%) | 11/22 (50.0%) | — |
| motion_blur | 5 | 0/22 (0%) | 11/22 (50.0%) | 11/22 (50.0%) | — |

**One success in all 792 runs.** It's real (occlusion severity 3, one specific maze/seed, 89.7s) but
it's luck, not a fix — the blocked patch happened to land somewhere harmless that run. Every other
cell of this table is 0% success, which is why "completion time for successful runs" is blank
almost everywhere: there is essentially no successful-run population to measure yet. This is the
Part 1a finding (target essentially never seen) dominating every column here, corrupted camera or
not — worth keeping in view when interpreting the rest of this table.

**The corruptions split into two groups by mechanism, both confirmed at the pixel level (`problem.md`):**

- **Group A — gets steadily more dangerous with severity:** `brightness_contrast`, `low_illumination`,
  `noise`, `occlusion`, `reduced_fov`. All five climb to 90-100% crashes by severity 5. What they
  share: each one degrades the wall's *color* signal (washing it out, darkening it, adding
  speckle, hiding part of the frame, or shrinking the field of view) — this is squarely an
  **obstacle-detection** failure mode. Once the color signal the robot depends on disappears, it
  simply doesn't know a wall is there.
- **Group B — stays flat around 45-55% regardless of severity:** `defocus_blur`, `motion_blur`.
  Blurring spreads color around but doesn't destroy it, so the wall-color detector keeps working,
  just less precisely — the robot gets confused and drifts rather than going blind, more often
  ending in a timeout than a hard crash. Turning the blur up further barely changes the outcome.

**Bottom line: the robot's biggest weakness is anything that damages the *color* signal, not image
sharpness.** That's the clearest, most useful finding here for motivating the reliability model.

### 1c. Videos: clean vs. corrupted, same starting configuration

Same maze, same spawn seed, same target position — only the camera condition differs. Links below
are placeholders; video files are being uploaded to Drive separately.

| Comparison | Link |
|---|---|
| Maze 1 — clean vs. brightness_contrast (severity 5) | `[PASTE DRIVE LINK]` |
| Maze 1 — clean vs. low_illumination (severity 5) | `[PASTE DRIVE LINK]` |
| Maze 1 — clean vs. noise (severity 5) | `[PASTE DRIVE LINK]` |
| Maze 1 — clean vs. occlusion (severity 5) | `[PASTE DRIVE LINK]` |
| Maze 1 — clean vs. reduced_fov (severity 5) | `[PASTE DRIVE LINK]` |
| Maze 1 — clean vs. defocus_blur (severity 5) | `[PASTE DRIVE LINK]` |
| Maze 1 — clean vs. motion_blur (severity 5) | `[PASTE DRIVE LINK]` |
| Bonus: maze 7 vs. maze 9, clean only (the two obstacle-detection failure modes above, side by side) | `[PASTE DRIVE LINK]` |

---

## Part 2: Baseline 2 — normalized/relative thresholds

**Short answer: it fixes exactly the one problem it was designed for, and makes almost everything
else slightly worse. Establishes clearly that most of the failures in Part 1 need a different kind
of fix than better thresholds — not a general-purpose upgrade.**

### What we built and how we tested it

The current controller decides "is this pixel part of the wall?" using one fixed color-saturation
cutoff, the same for every frame. Baseline 2 (`RelativeColorWallDetector`) instead recomputes the
cutoff fresh every frame from that frame's own pixels — aimed at the original motivating failure
mode: a fixed cutoff going completely blind under bad lighting, since real wall pixels can drop
below any fixed number picked in advance. We ran it through the *exact same* 792-run sweep as the
current controller, so the comparison is apples-to-apples.

### Result: worse overall, for one specific, well-understood reason

| | Current controller (Baseline 1) | New controller (Baseline 2) |
|---|---|---|
| Success | 1 / 792 (0.1%) | 0 / 792 (0%) |
| Crashed | 581 / 792 (73.4%) | 700 / 792 (88.4%) |
| Timed out | 210 / 792 (26.5%) | 92 / 792 (11.6%) |

By corruption type (crash rate):

| Corruption type | Baseline 1 | Baseline 2 |
|---|---|---|
| clean | 54.5% | 86.4% |
| low_illumination | 89.1% | 95.5% |
| **brightness_contrast** | **90.0%** | **80.0%** ← the one type it improves |
| noise | 83.6% | 94.5% |
| occlusion | 74.5% | 92.7% |
| reduced_fov | 80.9% | 89.1% |
| defocus_blur | 50.0% | 84.5% |
| motion_blur | 49.1% | 82.7% |

It mostly turns Baseline 1's timeouts into crashes, not into successes — worse in every column
except `brightness_contrast`, and worse even on a totally clean camera with no corruption applied.

### Why: traced to the actual pixels

The new detector's per-frame cutoff is set near the bottom of that frame's own wall-colored
pixels, on the assumption that the bottom of that group is noise, not real wall — safe to throw
away. Checked directly against all 11 mazes' actual rendered wall colors: **this assumption holds
for about 9 of 11 mazes.** These wall colors are already vivid by design, so there's no "junk" at
the bottom of the group — the bottom is genuine (if slightly less-saturated, e.g. grazing-angle or
partially-shadowed) wall. Throwing it away every frame gives a measurably weaker "wall is close"
signal (mean `mean_right` 0.450 for Baseline 1 vs. 0.386 for Baseline 2 across all 792 trials), so
the robot corrects later and drifts closer before reacting. Two of the eleven mazes are genuine,
separately-documented exceptions where this same relative-thresholding idea is *not* the problem
(maze 6's color-mask failure, and maze 11's wall/floor colors already sitting too close together —
see Part 1a) — both were already broken for Baseline 1 too, for unrelated reasons.

The one case where the "trim the noisy bottom" assumption is genuinely true, and Baseline 2 wins,
is severe `brightness_contrast`: it washes out the whole frame's color for real, so there
genuinely is no clean signal for a fixed cutoff to find. On one representative frame, the fixed
detector reads 0% of the wall (total blindness) while the adaptive one still reads the majority of
it — a real, direct win, and proof the "adapt every frame" idea is sound *in the regime it targets*.
**Caveat worth flagging honestly:** re-checked this across all 11 mazes at severity 5, and Baseline
2 also collapses to near-zero wall-pixel coverage on 3 of them — so this fix is real but
maze-dependent, not a uniform guarantee even within its one confirmed win.

### Which Part 1a failures does this actually fix?

| From Part 1a | Fixed by Baseline 2? |
|---|---|
| Obstacle detection going fully color-blind under severe lighting washout | **Yes** — this is the one confirmed, direct win. |
| Target detection false negative (never seeing the target) | No — unrelated detector, unrelated root cause. No wall-cutoff change touches this. |
| Maze 3's saturating/non-proportional signal and symmetric-corner gating gap | No — these are signal-shape and decision-logic problems, not a calibration problem. A different kind of signal (graded distance) or gating logic is needed, not a better cutoff. |
| Maze 6/7/11's color-collision failures | No — no cutoff, fixed or adaptive, can separate two colors that have already collapsed into each other. Two classical CV alternatives (edge detection, threshold+contour) were also tried offline and both failed for related reasons — this is being deferred to a future learned-perception baseline. |
| The general case (most mazes, most of the time) | No — since most walls are already vivid, "adapt the cutoff every frame" fights the normal case instead of helping it. Not a safe default replacement for the fixed cutoff. |

**Bottom line for the paper:** normalized thresholds are a real, targeted fix for one specific,
well-understood failure (severe lighting washout), not a general reliability upgrade. The larger
set of failures — target detection, non-proportional control signals, decision-logic gaps, and
colors that collide — come from different root causes that threshold tuning, in either direction,
structurally cannot reach. Full pixel-level evidence for all of this is in `problem.md`.

---

## Part 3: Early failure prediction

**Short answer: yes, measurably — a model using the robot's own perception readings plus its
recent action history clearly beats a "just check if it's dark" rule and catches most upcoming
crashes on maze layouts it never trained on. It does not yet give more than ~3 seconds of
*provable* advance warning under the task as defined, and false alarms are still too frequent for
unsupervised deployment.**

*(Methodology note: this section's code was rebuilt from scratch on 2026-09-17 after an earlier
version's implementation was lost before being committed. Every number below is reproducible from
`eval/predictor/artifacts/v1/metrics.json` and its saved per-row predictions — nothing here depends
on re-running training.)*

### Exactly what we're predicting

One specific, narrow question, asked fresh every control step (~32ms, ~31Hz): *"will this robot
collide with a wall in the next 3 seconds, given it keeps driving as it currently is?"* Scoped to
collisions only, as requested — a run that ends in a timeout is a plain "no crash coming" case
throughout, never folded into a general "something's wrong" label. Predicting timeouts is a
separate question, not attempted here.

### What goes into the prediction, and how the requested split constraints are enforced

Only things the robot can already measure on its own, every step:

- **Camera-derived features:** image sharpness, brightness (mean + spread), color saturation.
- **Perception outputs:** the wall-detector's own zone readings (left/center/right/wall-following
  density and their frame-to-frame deltas), whether each of the four wall-flags is on, and the
  target detector's output (visible/not, direction, pixel count).
- **Action history:** how many consecutive frames each wall-flag has stayed on; the past 1
  second's average and jitter (standard deviation) of the wall-following reading and the
  front-camera center reading; how hard the robot has been steering over the past second; its
  current wheel-speed imbalance; and the wall-following reading from 1 second ago.

**Confirming the specific split requirements from the kickoff email, point by point:**

- *"Split the data by maze layout"* — done: all 11 training mazes are partitioned 7 train / 2
  validation / 2 test, and a maze can only belong to one split (`eval/predictor/splits.py`).
- *"Both starting configurations and all corruption variants from a given layout must remain in
  the same split"* — guaranteed structurally, not just by convention: the split key is the maze
  layout itself, so every seed and every corruption type/severity for a given maze is assigned to
  that maze's split as a block.
- *"Use validation layouts to select thresholds and reserve unseen test layouts for final
  evaluation"* — done: all four candidates' decision thresholds are chosen on the 2 validation
  mazes only, then applied unchanged to the 2 test mazes (`train_maze_10`, `train_maze_11`) for
  every number reported below.
- *"Simulator ground truth may be used to construct labels and evaluate performance, but it must
  not be an input to the method at test time"* — enforced by a hard runtime check, not just a
  promise: `dataset.py` asserts that none of the model's input features overlap with the set of
  ground-truth/simulator-only columns (position, heading, proximity sensors, collision flag,
  corruption identity/severity) before training can proceed.
- **One caveat we want on the record rather than glossed over:** all 11 training mazes are drawn
  from the same procedurally-generated pool. This is a fair test of generalizing to an unseen
  *layout*, not a guaranteed test of generalizing to a genuinely different *environment
  distribution* — that would additionally require sweeping the project's separate, currently-unused
  `testing_worlds` mazes.

### Compared against two deliberately simple rules

To check the models are earning their complexity, we compared them against the simplest possible
one-signal rules: alarm purely because the image looks dark (`brightness_rule`), or purely because
it looks blurry (`blur_rule`) — plus a plain logistic regression on the full feature set as a
middle-ground sanity check.

**How well each one separates "about to crash" from "driving normally"** (0.50 = coin flip, 1.00 = perfect):

| Method | Val AUROC | Test AUROC (unseen layout) | Test AUPRC |
|---|---|---|---|
| Full model (gradient boosting) | 0.86 | 0.78 | 0.28 |
| Full model (plain logistic regression) | 0.79 | **0.79** | 0.22 |
| Brightness alone | 0.60 | 0.49 (worse than a coin flip) | 0.08 |
| Blur alone | 0.40 (worse than a coin flip) | 0.36 (worse than a coin flip) | 0.03 |

Plain logistic regression is *not* a weak middle ground — it generalizes to the unseen layout
essentially as well as gradient boosting (0.79 vs. 0.78 test AUROC), though gradient boosting fits
the tuning mazes better and ranks its positive predictions more precisely (0.28 vs. 0.22 AUPRC).
Brightness alone **completely fails to generalize** — worse than random guessing on a new layout,
because darkness is roughly constant for an entire corrupted run (it can flag "this run is riskier
overall," the Part 1b finding) but can't say *which second* a crash is imminent, and the brightness
level that means "danger" shifts from maze to maze. Blur alone is actively counterproductive on the
unseen layout, not merely weak.

### How early, and how often it cries wolf

Picked a threshold on the validation mazes for two target catch-rates, applied unchanged to the
test mazes (112 runs there end in a real crash):

| Method | Target catch-rate | Actual frames caught | Crashes given *some* warning | Frame-level false-positive rate | False alarms (distinct alerts/hour) |
|---|---|---|---|---|---|
| Full model (GB) | 50% | 48% | 80% (90/112) | 4.8% | 755/hour |
| Full model (GB) | 80% | 73% | 97% (109/112) | 24.8% | 1,859/hour |
| Logistic regression | 50% | 50% | 75% (84/112) | 6.4% | 414/hour |
| Logistic regression | 80% | 74% | 94% (105/112) | 38.0% | 1,008/hour |
| Brightness alone | 50% | 92% | 94% (105/112) | **99.9%*** | 44/hour |
| Brightness alone | 80% | 100% | 100% (112/112) | **100%*** | 46/hour |
| Blur alone | 50% | 62% | 67% (75/112) | 88.0%* | 189/hour |
| Blur alone | 80% | 83% | 83% (93/112) | 98.1%* | 44/hour |

*The two rule baselines' low false-alarm-per-hour numbers are misleading, not good. At the
threshold needed to catch even half the crashes, both rules are wrong on 88-100% of every
individual negative frame — they're not raising occasional alerts, they're on almost permanently,
so there are very few on/off *transitions* to count as distinct events even though the alarm is
essentially never off. Both ML models, by contrast, keep frame-level false-positive rates under
40% even at their more sensitive threshold — a fundamentally more usable failure mode.

("False alarms" are counted as distinct alerts — an alarm turning on counts once, not once per
frame it stays on.)

**On "how early":** we're not reporting a median-warning-time column, and want to explain why.
Once a model's alert is required to land inside the true 3-second window to count as a real catch
(the only sound way to measure it, given the task is defined as "within 3 seconds"), lead time for
any method that catches a case at all is mechanically capped at ~3.0 seconds — it cannot exceed the
horizon that defines the task. We checked the alternative (measuring from a model's *first* alarm
regardless of whether it landed inside the formal window): every method, including the blur rule
whose test AUROC is worse than chance, comes back with a near-identical median around 11 seconds.
That number isn't tracking any method's actual skill — it's dominated by unrelated structure in how
these trials unfold — which is why we're not using it as a comparison point.

### Plain-English verdict

Both ML models clearly beat either single-signal rule at separating "about to crash" from "driving
normally" on a maze layout neither has seen, and land close to each other doing it. "Just check if
it's dark" still fails to generalize at all; "just check if it's blurry" is actively harmful.
Under the task as defined, a provable catch buys at most ~3 seconds of warning — a real but modest
result. False alarms remain the dominant open problem: even the better model is wrong on roughly a
quarter of all negative frames at the sensitivity needed to catch nearly every crash. The natural
next step is requiring the warning to hold for several consecutive frames before alerting, rather
than reacting to any single one — which is effectively what Part 4 below already tests.

---

## Part 4 (preview): does stopping and re-observing reduce collisions?

Your email framed this as the next step *if* early prediction looks promising — it does, with the
caveats above, so we ran an initial test rather than waiting for the next cycle. This is a preview,
not one of the three requested items, and we have not attempted stronger-model escalation.

**Short answer: not reliably, on this first test.** A simple rule-based version — watch the same
wall-density readings the controller already computes; if either stays above a strict "still very
close" level for ~2/3 of a second straight, stop, re-average over a half-second pause, then either
resume or make a short corrective turn — is a genuine, partial fix for one specific failure
pattern, mildly negative for another, and structurally blind exactly where it's needed most.

Tested on 6 mazes chosen to cover the different failure types from Part 1a x {clean, low_illumination,
defocus_blur} x severities {1, 3, 5} x both seeds = 84 runs, against the identical 84 runs recorded
for the current controller without this feature.

| | Without | With stop-and-reobserve |
|---|---|---|
| Success | 0/84 (0%) | 0/84 (0%) |
| Collided | 58/84 (69.0%) | 57/84 (67.9%) |
| Timed out | 26/84 (31.0%) | 27/84 (32.1%) |

Essentially unchanged overall, but that hides real, opposite-direction effects:

| Maze | Without: coll/timeout | With: coll/timeout | What happened |
|---|---|---|---|
| 1 | 4/10 | 6/8 | Worse — 2 runs that used to finish safely now crash. |
| 3 | 14/0 | 14/0 | No change — the maze this feature was built around (see below). |
| 5 | 13/1 | 14/0 | Slightly worse — its one safe run now crashes too. |
| 7 | 4/10 | 4/10 | No change, as expected (deliberate negative control). |
| 9 | 14/0 | 12/2 | Better — 2 runs that used to crash now finish safely, but 2 *other* maze-9 runs newly regress, crashing 115-119 seconds earlier than before when the forced corrective turn sends the robot into a wall it would otherwise have avoided. |
| 10 | 9/5 | 7/7 | Net better (4 wins, 2 new regressions netting to +2) — not the clean 2-for-0 win it looks like at the table level. |

Why: the trigger depends on the wall-density reading actually being high — under severe
low-light corruption, the single biggest cause of crashes in this whole study, that reading never
gets high in the first place, because the corruption already washed the color out before the guard
could see it (measured directly: the guard fired on 0% of frames across all 24 severity 3/5
low-light runs here). A safety check built on the same signal the corruption is already breaking
can't catch that corruption's failures. Where it does fire, maze 3 — the case that motivated
building this — didn't improve at all, even though the guard triggered in 5 of its 14 runs (14-33
times per run) and genuinely delayed several of those crashes by well over a minute; a wall running
parallel to the direction of travel doesn't create a clean "turn away" the way an oncoming or
cornering wall does.

**Verdict:** a simple stop-and-check rule is not, on its own, a reliable way to cut collisions —
genuinely helpful in a couple of tight-corner cases, genuinely harmful in a couple of otherwise-fine
ones, and structurally unable to help against the corruption type causing the most damage. This is
a useful result on its own: it's the justification for testing stronger-model escalation next,
rather than assuming a lightweight rule-based safety layer is sufficient.

---

## Summary

1. **Clean performance is poor (0/22 success)** and the dominant reason is that the target is
   almost never visible to the camera during normal wall-following — separate from, and prior to,
   any corruption-robustness question. The remaining clean-condition failures split cleanly into
   obstacle-detection bugs (4 distinct mechanisms), a target-detection false positive, and one
   general target-detection false negative.
2. **Corruptions that damage color (brightness/lighting/noise/occlusion/FOV) are far more dangerous
   than corruptions that damage sharpness (blur)**, climbing to 90-100% crash rates by severity 5
   vs. a flat ~50% for blur.
3. **Normalized thresholds (Baseline 2) fix exactly the failure they were designed for** (severe
   lighting washout) **and make almost everything else worse** — a targeted patch, not a general
   upgrade. Most remaining failures need a different signal or different decision logic, not a
   better cutoff.
4. **Early failure prediction works, modestly.** The full model clearly beats naive rules and
   generalizes to an unseen maze layout; a plain logistic regression is nearly as good, which
   simplifies the choice going forward. False alarms, not detection sensitivity, are the limiting
   factor for real deployment.
5. **A first pass at stop-and-reobserve doesn't reliably reduce collisions**, and specifically
   cannot help against the corruption type that causes the most damage — motivating stronger-model
   escalation as the next real step, per your original framing, rather than more rule-tuning.

**Recommendation for the reliability model:** given (4) and (5), we'd suggest the next cycle focus
on (a) requiring sustained/multi-frame agreement before an alert fires, to bring the false-alarm
rate down to something deployable, and (b) a first design pass at the ESCALATE branch (calling a
stronger model only on flagged frames), rather than further tuning the rule-based REOBSERVE
response — happy to discuss before committing either direction.
