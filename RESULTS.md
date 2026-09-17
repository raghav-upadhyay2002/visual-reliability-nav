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

*(This section was rebuilt from scratch — the code behind the previous version of this section
was lost before it was ever committed, and could not be recovered. What follows is a from-scratch
reconstruction, independently re-run end to end on 2026-09-17, with every number below
reproducible from a saved model-free artifact: `eval/predictor/artifacts/v1/metrics.json` plus
the full per-row predictions the table is computed from. Some conclusions changed as a result —
noted inline where they do.)*

**Short answer: yes, but more modestly than we'd like. A model using the robot's own perception
readings plus its recent action history clearly beats a "just check if it's dark" rule and catches
most upcoming crashes — but a plain logistic regression on the same features does almost as well,
neither gives more than about 3 seconds of *provable* advance warning under the task as we've
defined it, and false alarms are still far too frequent for real deployment.**

### Exactly what we're predicting

One specific, narrow question, asked fresh every 1/30th of a second (every logged control step —
confirmed the controller logs at a fixed ~32ms/step, so this is now literally true rather than
aspirational): *"will this robot collide with a wall in the next 3 seconds, given it keeps driving
as it currently is?"* This is scoped to collisions only — a run that ends in a timeout (or any
other non-crash failure) is treated as a plain "no crash coming" case throughout, not folded into
some general "is something going wrong" label. Predicting timeouts/other failure types is a
separate question for later, not attempted here.

### What goes into the prediction

Only things the robot can already measure on its own, every step — nothing from the hidden
ground-truth (no true position, no proximity sensors, no distance-to-wall), and nothing that
depends on knowing what corruption (if any) is being applied or how severe it is:

- **Camera-derived features:** image sharpness, brightness (mean + spread), color saturation —
  read directly from the same per-step image-quality signals the controller already logs every
  frame, not recomputed from the occasionally-saved image files.
- **Perception outputs:** the wall-detector's own zone readings (left/center/right/wall-following
  density and their frame-to-frame deltas), whether each of the four wall-flags is currently on,
  and the target detector's own output (visible/not, direction, how many pixels).
- **Action history:** how many consecutive frames each of the four wall-flags has stayed on (a
  stuck warning is a different situation than one that just started); the past 1 second's average
  and jitter (standard deviation) of the wall-following reading and the front-camera center
  reading (catches exactly the kind of flicker documented for maze 5); how hard the robot has been
  steering over the past second (average left/right wheel-speed difference); its current
  wheel-speed imbalance; and the wall-following reading from 1 second ago, for comparison to now.

Trained on 7 mazes, threshold/tuning decisions made on 2 different mazes, and graded only on the
final 2 mazes (`train_maze_10`, `train_maze_11`) the model never saw in any form. **One honest
caveat we want on the record:** all 11 of these mazes come from the same procedurally-generated
`training_worlds` pool — this is a fair test of generalizing to an unseen *layout*, not a
guaranteed test of generalizing to a genuinely different *environment distribution* (that would
mean sweeping the project's separate, still-unused `testing_worlds` mazes too).

### Compared against two deliberately simple rules

To check the models are actually earning their complexity, we compared them against the simplest
possible one-signal warning rules: raise the alarm purely because the image looks dark
(`brightness_rule`), or purely because it looks blurry (`blur_rule`) — plus a plain logistic
regression on the full feature set as a middle-ground sanity check.

**How well each one separates "about to crash" from "driving normally"** (0.50 = coin flip, 1.00 = perfect):

| Method | Val AUROC | Test AUROC (unseen layout) | Test AUPRC |
|---|---|---|---|
| Full model (gradient boosting) | 0.86 | 0.78 | 0.28 |
| Full model (plain logistic regression) | 0.79 | **0.79** | 0.22 |
| Brightness alone | 0.60 | 0.49 (worse than a coin flip) | 0.08 |
| Blur alone | 0.40 (worse than a coin flip) | 0.36 (worse than a coin flip) | 0.03 |

**Revised finding:** plain logistic regression is *not* a weak middle ground here — it generalizes
to the unseen layout essentially as well as gradient boosting (0.79 vs 0.78 test AUROC), even
though gradient boosting fits the tuning mazes noticeably better (0.86 vs 0.79 val AUROC) and keeps
a real edge in AUPRC (0.28 vs 0.22, i.e. better-ranked confidence specifically among its positive
predictions). Brightness alone again **completely fails to generalize** to a new layout — worse
than random guessing, for the same reason as before: darkness is roughly constant for an entire
corrupted run, so it predicts "this run is more dangerous overall" (the Question 2 finding) but not
"which second, within the run, danger is highest," and the brightness level that means "danger"
shifts from maze to maze. Blur alone is now clearly **actively counterproductive** on the unseen
layout (0.36 — worse than brightness, worse than chance), not merely "weakly useful."

### How early, and how often it cries wolf

Picked a threshold on the tuning mazes for two target catch-rates, then applied it unchanged to
the held-out mazes (112 runs there end in a real crash):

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

*The two rule baselines' low false-alarm-per-hour numbers are misleading, not good — the opposite
of what a low number should mean. At the threshold needed to catch even half the crashes, both
rules are wrong on 88-100% of every individual negative frame in the dataset: they're not raising
occasional alerts, they're on almost permanently, so there are very few *transitions* to count as
distinct alert events even though the alarm is essentially never off. This is the same pathology
this section previously (and incorrectly) attributed to logistic regression — re-checked directly
against the frame-level false-positive rate this time, it's actually the two single-signal rules
that get stuck "on," while both ML models keep frame-level false-positive rates under 40% even at
their more sensitive threshold.

("False alarms" here are counted as distinct alerts — an alarm turning on counts once, not once
per frame it stays on. This methodology is unchanged from before, but is now actually implemented
this way; see the artifact note at the top of this section.)

**On "how early":** we no longer report a median-warning-time column, and we want to explain why,
since a previous version of this section reported one (9-11 seconds, depending on method). Once a
model's alert is required to land inside the true 3-second window to count as a real catch (the
only mathematically sound way to measure it, given the task is literally defined as "within 3
seconds"), the lead time for *any* method that catches a case at all is mechanically capped at
~3.0 seconds — it cannot exceed the horizon that defines the prediction target in the first place.
We checked what happens if you instead measure from a model's *first* alarm, regardless of whether
that alarm happened to land inside the formal 3-second window (which is what we believe the
previous version of this section actually measured): every method, including blur_rule — whose
test AUROC is *worse than chance* — comes back with a near-identical median around 11 seconds.
That number isn't tracking anything about a method's actual skill; it's dominated by unrelated
structure in how these trials happen to unfold, which is exactly why we're not using it as a
comparison point anymore.

### Plain-English verdict

The full model and a plain logistic regression are both clearly better than either single-signal
rule at separating "about to crash" from "driving normally" on a maze layout neither has seen, and
land within a few points of each other doing it — gradient boosting fits the tuning data better and
ranks its positive predictions more precisely (higher AUPRC), but logistic regression isn't the
weak sanity-check baseline this section previously suggested. "Just check if it's dark" still fails
to generalize at all, and "just check if it's blurry" is now actively harmful rather than merely
weak. Whatever "how early" claim we make going forward has to survive the check above: under the
task as defined (3-second horizon), a provable catch buys at most ~3 seconds of warning, not the
9-11 seconds previously reported — a real, if more modest, result. False alarms remain the
dominant open problem exactly as before: even the better of the two ML models is wrong on roughly
a quarter of all negative frames at the sensitivity needed to catch nearly every crash. The next
step identified previously still stands and is now more clearly motivated: require the warning to
hold for several consecutive frames before alerting, rather than reacting to any single one.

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
