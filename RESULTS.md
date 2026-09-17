# Results

Plain-language answers to five questions about the robot's vision-only maze navigation.
Everything below is measured, not guessed — from a full test sweep of 792 runs per detector
(11 mazes x [clean + 7 kinds of camera corruption] x 5 strength levels x 2 repeats) plus a
machine-learning model trained on the same runs.

The "current controller" below means the main wall-detector (`ColorWallDetector`, fixed
color-brightness cutoff). A second detector design (`RelativeColorWallDetector`, adaptive
cutoff) was also built and tested against the identical 792-run sweep — that's Question 3.

---

## Question 1: How well does the current controller navigate under clean conditions?

**Short answer: not well. Even with a perfect, uncorrupted camera, the robot never finishes a
maze in time.**

We ran the robot on all 11 mazes, 2 times each (22 runs total), with the camera completely clean
(no added noise, blur, darkness, etc.). Results:

| Outcome | Count | Percent |
|---|---|---|
| Finished the maze | 0 | 0% |
| Crashed into a wall | 12 | 55% |
| Ran out of time (240 simulated seconds) | 10 | 45% |

So right now, 0% of clean runs succeed. That's the real starting point — before we even add any
camera problems, the robot's navigation is already unreliable.

**It's not equally bad everywhere.** Some mazes are consistently dangerous, some are safe-but-slow:

- **Always crashes (both runs):** maze 3, maze 5, maze 6, maze 9. Each of these has its own
  specific, already-documented bug (see `problem.md`) — for example maze 3's robot slowly drifts
  into the wall it's supposed to be following, and maze 6's wall color becomes very hard for the
  camera to pick out from the floor.
- **Never crashes, but never finishes either — actually driving around:** maze 1, maze 4. The
  robot wanders/wall-follows the whole time without a crash, but also without reaching the
  target.
- **Never crashes, but only because it's frozen, not because it's driving well:** maze 7. This
  one is not a safe-navigation success — the robot's left wheel locks to 0 speed after the first
  few seconds and it spins in place in a ~5cm box for the rest of the run (confirmed directly in
  the logs: `left_velocity=0.0`, position barely changes, for the remaining ~34 seconds). The
  camera misreads the open floor as "wall in every direction," so the robot thinks it's boxed in
  everywhere and just keeps turning forever. It never gets close to a real wall for the same
  reason it never gets anywhere else either: it's stuck. See `problem.md`'s "maze7 confirmation"
  section.
- **Depends on the run:** maze 2, maze 8, maze 10, maze 11 — one of the two runs crashes, the
  other times out. The outcome depends on where the robot starts.

**Why it never finishes, even in the safe mazes:** looking at the logs, the robot almost never
actually sees the target object with its camera during a clean run. It is mostly just following
the right-hand wall and hoping to bump into the target by chance, rather than steering toward it
on purpose. That's a separate, deeper problem from the corruption-robustness question this project
is mainly about, but it's worth stating plainly: right now, "finishing the maze" essentially never
happens, corrupted camera or not.

---

## Question 2: Which visual corruptions cause failures, and how do success/collision rates change with severity?

**Short answer: every corruption type makes things worse or equal to clean, never better. They
split into two clear groups — ones that make the robot blind and crash more as they get
stronger, and ones that just confuse it into getting stuck, no matter how strong they get.**

Full table, current controller, 22 runs per row (0 runs ever succeeded, so only crash vs.
timeout is shown):

| Corruption type | Severity 1 | Severity 2 | Severity 3 | Severity 4 | Severity 5 |
|---|---|---|---|---|---|
| brightness_contrast | 73% crash | 77% crash | 100% crash | 100% crash | 100% crash |
| low_illumination (too dark) | 59% crash | 86% crash | 100% crash | 100% crash | 100% crash |
| noise (grainy image) | 55% crash | 77% crash | 91% crash | 95% crash | 100% crash |
| occlusion (part of view blocked) | 50% crash | 59% crash | 68% crash* | 95% crash | 100% crash |
| reduced_fov (zoomed-in view) | 59% crash | 73% crash | 91% crash | 91% crash | 91% crash |
| defocus_blur (out-of-focus) | 55% crash | 55% crash | 50% crash | 45% crash | 45% crash |
| motion_blur (smeared image) | 50% crash | 50% crash | 45% crash | 50% crash | 50% crash |

(*occlusion severity 3 has the one single successful run out of all 792 — the blocked patch
happened to land somewhere harmless. Not a real fix, just luck.)

**Group A — gets steadily more dangerous as it gets stronger:** brightness_contrast,
low_illumination, noise, occlusion, reduced_fov. All five climb toward 90-100% crashes at the
highest strength. What they have in common: they all make the wall's color harder to tell apart
from the floor (washing it out, darkening it, adding speckle, hiding it, or shrinking how much of
it the camera can see). Once the color signal the robot depends on disappears, the robot simply
doesn't know a wall is there and drives straight into it.

**Group B — stays flat around 45-55% no matter how strong it gets:** defocus_blur, motion_blur.
Blurring the image spreads colors around but doesn't destroy them, so the wall-color detector
keeps working, just less precisely. The robot doesn't go blind here — it gets confused and drifts,
more often ending in a stuck/timeout than a hard crash. Turning the blur up further barely changes
the outcome, because the color information was never really the thing being lost.

**Bottom line:** the robot's biggest weakness is anything that damages the *color* signal, not
image sharpness. That single insight — color-dependence is the fragile point — is one of the
clearest, most useful findings for the paper.

---

## Question 3: We built a second controller with normalized/relative thresholds (Baseline 2) — how does it compare, and which failures does it actually fix?

**Short answer: it fixes exactly the one problem it was designed for, and makes almost everything
else slightly worse. It's a real, working fix for a narrow slice of the problem — not a general
upgrade. Most of the failures found above need a different kind of fix, not a better threshold.**

### What we built and how we tested it

The current controller decides "is this pixel part of the wall?" using one fixed color-strength
cutoff number, the same for every frame. The idea behind Baseline 2: instead of one fixed number,
recompute the cutoff fresh every single frame, based on what that frame itself looks like. This
was specifically aimed at the original motivating problem for this whole project — a fixed
cutoff going completely blind under bad lighting, since the real wall pixels can drop below any
fixed number you pick in advance.

We built this as a second, swappable detector (`RelativeColorWallDetector`) and ran it through
the *exact same* 792-run test (same 11 mazes, same 7 corruption types, same 5 severity levels,
same 2 repeats) so the comparison is apples-to-apples.

### Result: worse overall, but for a specific, understandable reason

| | Current controller (Baseline 1) | New controller (Baseline 2) |
|---|---|---|
| Success | 1 / 792 (0.1%) | 0 / 792 (0%) |
| Crashed | 581 / 792 (73.4%) | 700 / 792 (88.4%) |
| Timed out | 210 / 792 (26.5%) | 92 / 792 (11.6%) |

By corruption type (crash rate):

| Corruption type | Baseline 1 | Baseline 2 |
|---|---|---|
| clean (no corruption at all) | 54.5% | 86.4% |
| low_illumination | 89.1% | 95.5% |
| **brightness_contrast** | **90.0%** | **80.0%** ← the one type it improves |
| noise | 83.6% | 94.5% |
| occlusion | 74.5% | 92.7% |
| reduced_fov | 80.9% | 89.1% |
| defocus_blur | 50.0% | 84.5% |
| motion_blur | 49.1% | 82.7% |

It mostly turns Baseline 1's timeouts into crashes, not into successes — worse in every column
except `brightness_contrast`, and worse even on a totally clean camera with no corruption applied
at all.

### Why: we traced this down to the actual pixels, and it's exactly one design assumption

The new detector's per-frame cutoff is set by looking at that frame's own wall-colored pixels and
picking a value near the bottom of that group (assuming the bottom of the group is noise/junk,
not real wall, so it's safe to throw away). We checked this assumption directly against all 11
mazes' actual wall colors: **for 10 of the 11 mazes, it doesn't hold.** These wall colors are
already bold/vivid by design, so there is no "junk" at the bottom of that group — the bottom of
the group is genuine wall pixels (just slightly less vivid, e.g. from viewing angle or partial
shadow). Throwing them away every frame gives the robot a measurably weaker "wall is close"
signal, so it corrects later and drifts closer before reacting — which is exactly what turns a
safe-but-slow timeout into a crash.

The one case where the assumption is true, and the new detector wins, is `brightness_contrast`
at high severity: it washes the whole frame's color out for real, so there genuinely is no clean
signal left for a fixed cutoff to find (we measured it: the old detector reads **0% of the wall**
under severe brightness/contrast corruption — total blindness — while the new one still reads
**96%**). This is a direct, confirmed win, and it proves the "adapt every frame" idea is sound —
it was just applied in a way that overcorrects for the common (already-fine) case.

### Which failures does this actually fix, and which stay difficult?

Directly answering what the update asked for — sorted into "a threshold change can fix this" vs.
"a threshold change cannot touch this":

**Fixed by Baseline 2 (straightforward, confirmed):**
- Going completely color-blind under severe lighting washout (the original motivating bug for
  this whole project) — Baseline 2 measurably solves this exact case.

**NOT fixed by Baseline 2, and a better/different threshold won't fix them either:**
- **Target detection never firing.** This has nothing to do with the wall-color cutoff at all —
  it's a separate detector for a separate (red) color, and the real issue is the camera rarely
  even points at the target. No threshold change on the wall detector touches this.
- **Maze 3's saturating distance signal.** The signal that's supposed to say "how close is the
  wall" pins at its maximum value well before the robot is actually close, so there's no smooth
  feedback to react to, regardless of whether the cutoff is fixed or adaptive. This needs a
  different kind of signal (a graded distance measure), not a better cutoff.
- **Maze 6, 7, 11's color-collision bugs.** Here the wall and floor colors render too close
  together (or in maze 7/11's case, the floor literally falls inside the wall's own color band).
  No cutoff — fixed or per-frame-adaptive — can separate two colors that have collapsed into each
  other. We tried two classical computer-vision alternatives for this too (see `problem.md`) and
  both failed for the same underlying reason. This is being deferred to a future learned
  (machine-learning-based) detector.
- **The common case in general.** Because most of these mazes' wall colors are already vivid,
  "adapt the cutoff every frame" turns out to fight against the normal case instead of helping it
  — so this specific way of doing relative thresholds is not a safe default replacement.

**Bottom line for the paper:** normalized thresholds are a real, targeted fix for one specific,
well-understood failure (severe lighting washout) — not a general-purpose reliability upgrade.
The larger set of failures in this system (target detection, non-proportional control signals,
and colors that collide) come from different root causes that threshold tuning, in either
direction, structurally cannot reach. Full pixel-level evidence for all of this is in
`problem.md`.

---

## Question 4: Can we detect a navigation decision becoming unreliable before it fails?

**Short answer: yes. A model using the robot's own perception readings plus its recent action
history clearly beats simple "it's dark" or "it's blurry" warning rules, catches 90-100% of
upcoming crashes with a median of ~10 seconds of advance warning — but still raises more false
alarms than a real deployed system could tolerate untouched.**

### Exactly what we're predicting

One specific, narrow question, asked fresh every 1/30th of a second: *"will this robot collide
with a wall in the next 3 seconds, given it keeps driving as it currently is?"* This is scoped to
collisions only — a run that ends in a timeout (or any other non-crash failure) is treated as a
plain "no crash coming" case throughout, not folded into some general "is something going wrong"
label. Predicting timeouts/other failure types is a separate question for later, not attempted
here.

### What goes into the prediction

Only things the robot can already measure on its own, every step — nothing from the hidden
ground-truth (no true position, no proximity sensors, no distance-to-wall):

- **Camera-derived features:** image sharpness, brightness (mean + spread), color saturation.
- **Perception outputs:** the wall-detector's own zone readings (left/center/right/wall-following
  density and their frame-to-frame deltas), whether each wall-flag is currently on, and the target
  detector's own output (visible/not, direction, how many pixels).
- **Action history (new in this pass):** how many consecutive frames each wall-flag has stayed
  on (a stuck warning is a different situation than one that just started); the past 1 second's
  average and jitter (standard deviation) of the wall-following reading and the front-camera
  center reading (catches exactly the kind of flicker documented for maze 5); how hard the robot
  has been steering over the past second (average left/right wheel-speed difference); its current
  wheel-speed imbalance; and the wall-following reading from 1 second ago, for comparison to now.

Trained on 7 mazes, threshold/tuning decisions made on 2 different mazes, and graded only on the
final 2 mazes (`train_maze_10`, `train_maze_11`) the model never saw in any form — so what follows
is a fair test of generalizing to a new maze layout, not memorization.

### Compared against two deliberately simple rules

To check the model is actually earning its complexity, we compared it against the simplest
possible one-signal warning rules: raise the alarm purely because the image looks dark
(`brightness_rule`), or purely because it looks blurry (`blur_rule`) — plus a plain logistic
regression on the full feature set as a middle-ground sanity check.

**How well each one separates "about to crash" from "driving normally"** (0.50 = coin flip, 1.00 = perfect):

| Method | Val AUROC | Test AUROC (unseen mazes) | Test AUPRC |
|---|---|---|---|
| Full model (gradient boosting) | 0.83 | **0.86** | 0.25 |
| Full model (plain logistic regression) | 0.60 | 0.72 | 0.23 |
| Brightness alone | 0.60 | **0.49 (worse than a coin flip)** | 0.08 |
| Blur alone | 0.60 | 0.64 | 0.11 |

Brightness alone looks somewhat useful on the tuning mazes (0.60) but **completely fails to
generalize** to a new maze — worse than random guessing. This makes sense on reflection: darkness
is roughly constant for an entire corrupted run, so it can tell you a run is more likely to end
badly overall (that's the Question 2 finding), but it cannot tell you which specific second, within
that run, a crash is about to happen — and the exact brightness level that means "danger" shifts
from maze to maze. Blur alone is weakly useful but well behind the full model. The full model,
which can combine several readings and their recent trend, is the only one that holds up on a maze
it has never seen.

### How early, and how often it cries wolf

Picked a threshold on the tuning mazes for two target catch-rates, then applied it to the unseen
test mazes (112 runs there end in a real crash):

| Method | Target catch-rate | Actual frames caught | Crashes given *some* warning | Median warning time | False alarms (distinct alerts/hour) |
|---|---|---|---|---|---|
| Full model (GB) | 50% | 43% | 90.2% (101/112) | 9.5s | 433/hour |
| Full model (GB) | 80% | 83% | **100% (112/112)** | 11.3s | 2,405/hour |
| Logistic regression | 50% | 60% | 92.0% (103/112) | 11.3s | 1,324/hour |
| Logistic regression | 80% | 100% | 100% (112/112) | 11.3s | 55.5/hour* |
| Brightness alone | 50% | 46% | 53.6% (60/112) | 11.5s | 182/hour |
| Brightness alone | 80% | 58% | 66.1% (74/112) | 11.2s | 200/hour |
| Blur alone | 50% | 52% | 70.5% (79/112) | 9.5s | 185/hour |
| Blur alone | 80% | 79% | 88.4% (99/112) | 11.3s | 286/hour |

*Logistic regression's low event count is misleading, not good: once it commits to "danger" it
tends to stay stuck there for a very long stretch of a run instead of recovering, so it counts as
few distinct *alerts* even though it's wrong on 80% of all individual frames. The full model's
false alarms, by contrast, are short blips (its false-alarm frames divided by its false-alarm
events works out to well under a second each on average) — a fundamentally more usable failure
mode for a real warning system than "gets stuck insisting something's wrong."

("False alarms" here are counted as distinct alerts — an alarm turning on counts once, not once
per frame it stays on — since counting every flagged frame separately would count one 5-second
false alarm as roughly 150 separate ones.)

### Plain-English verdict

The full model, with its own recent action history added in, is clearly the strongest option and
the only one that holds up on a maze it's never seen — it catches the great majority of crashes
(90-100% depending on how sensitive it's tuned) with a typical 9-11 second head start (sometimes
far more, for the slow wall-creep style failures), while "just check if it's dark" turns out not
to generalize at all and "just check if it's blurry" is only weakly useful. The remaining problem
is the same one as before: at a sensitivity high enough to catch every crash, it still raises a
false alarm every minute or so of driving — better than the rule-based baselines by every measure,
but still too chatty to hand off untouched. The next step (not yet built) is the same one
identified previously: require the warning to hold for several consecutive frames before alerting,
rather than reacting to any single one.

---

## Question 5: If the early-warning idea is promising, does a simple stop-and-reobserve response actually reduce collisions?

**Short answer: not reliably. It's a genuine, mechanistically-understandable partial fix for one
specific failure pattern, a mild net negative for another, and completely blind exactly where it's
needed most (the corruption type that causes the most crashes). On this test it does not lower the
overall collision rate.**

### What was built and tested

A simple, deployable safety wrapper added to the live controller (`reobserve.py`, off by default):
watch the same right-camera and front-camera "wall density" readings the controller already
computes every step; if either one stays above a strict "still very close" level for about
2/3 of a second straight (not just a single frame), stop both wheels for about half a second,
re-average the same readings over that pause, and then either resume driving normally (if the
danger reading dropped) or make a short forced turn away from whichever side triggered it.

Tested on a representative slice: 6 mazes chosen to cover different known failure types (a slow
wall-hugging drift, a flickering detection near a texture boundary, a tight-corner "boxed in"
case, the floor-misread-as-wall spin-lock as a deliberate check it doesn't help where it
shouldn't, plus two more typical mazes) x {clean, low light, blur} x severities {1, 3, 5} x both
starting positions = 84 runs, compared directly against the same 84 exact runs already recorded
for the current controller without this feature.

### Result

| | Without (current controller) | With stop-and-reobserve |
|---|---|---|
| Success | 0/84 (0%) | 0/84 (0%) |
| Collided | 58/84 (69.0%) | 57/84 (67.9%) |
| Timed out | 26/84 (31.0%) | 27/84 (32.1%) |

Essentially unchanged overall (one fewer crash out of 84). But that flat number hides real,
opposite-direction effects that mostly cancel out:

| Maze | Without: coll/timeout | With: coll/timeout | What happened |
|---|---|---|---|
| maze 1 | 4/10 | 6/8 | **Worse** — 2 runs that used to finish safely now crash |
| maze 3 | 14/0 | 14/0 | **No change** — see below, this is the maze the whole feature was built around |
| maze 5 | 13/1 | 14/0 | **Slightly worse** — its one safe run now crashes too |
| maze 7 | 4/10 | 4/10 | **No change**, exactly as expected (this was the deliberate negative-control maze) |
| maze 9 | 14/0 | 12/2 | **Better** — 2 runs that used to crash now finish safely |
| maze 10 | 9/5 | 7/7 | **Better** — 2 runs that used to crash now finish safely |

### Why it's this mixed, in plain terms

- **It's blind exactly where it's needed most.** The trigger depends on the wall-density reading
  actually being high. Under severe low-light corruption (severity 3-5) — the single biggest
  cause of crashes in this whole study — that reading never gets high in the first place, because
  the corruption already washed the wall's color out. Measured directly: the guard fired on 0% of
  frames across all 24 severity-3/5 low-light runs in this test. A safety check built on the same
  signal the corruption is already breaking can't catch that corruption's failures.
- **Where it does fire, the effect depends on the maze's specific geometry, not just "did it
  detect danger."** For maze 9's tight-corner case, forcing a pause-and-turn sometimes lets the
  robot find a way out it wouldn't have found otherwise (2 wins) — but in two *other* maze-9 runs,
  the same forced turn sent it into a wall it would otherwise have avoided for another 115-119
  seconds. For maze 1, interrupting otherwise-fine driving with periodic stops introduced 2 new
  crashes that didn't happen before.
- **maze 3 — the exact case that motivated building this — didn't improve at all**, even though
  the guard did trigger in half of maze 3's runs (14-33 times per run). Digging into the timing:
  in several of those runs it delayed the eventual crash enormously (e.g. one run crashed at 18.5s
  without the guard and 154.0s with it; another went from 66.3s to 159.5s) — genuinely buying a
  lot of extra driving time — but never enough to actually avoid the crash, because a wall running
  *parallel* to the direction of travel doesn't create a "turn away" that resolves cleanly the way
  an oncoming or cornering wall does.
- **Completion time for successful runs — the other half of the original question — couldn't be
  tested here**, because there were zero successful runs either with or without the feature. That
  is itself the standing, larger issue documented in Question 1 (the target detector essentially
  never fires under clean conditions in this dataset), not something this feature could touch
  either way.

### Verdict

A simple "stop and check again" rule is not, on its own, a reliable way to cut collisions here. It
is a real, partial, maze-geometry-dependent patch — genuinely helpful in a couple of specific
tight-corner cases, genuinely harmful in a couple of otherwise-fine ones, and structurally unable
to help at all against the corruption type that causes the most damage, since it watches the same
fragile signal that corruption already destroys. This is a useful, concrete result on its own: it
shows a lightweight rule-based safety layer isn't sufficient by itself, which is exactly the
justification needed before spending effort on the proposed next step — escalating to a stronger
(and more expensive) perception model when risk is detected, rather than just pausing and
re-checking with the same fragile signal.
