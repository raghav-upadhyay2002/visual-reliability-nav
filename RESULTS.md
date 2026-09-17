# Results

Plain-language answers to three questions about the robot's vision-only maze navigation.
Everything below is measured, not guessed — from a full test sweep of 792 runs per detector
(11 mazes x [clean + 7 kinds of camera corruption] x 5 strength levels x 2 repeats) plus a
machine-learning model trained on the same runs.

The "current controller" below means the main wall-detector (`ColorWallDetector`, fixed
color-brightness cutoff). A second detector design (`RelativeColorWallDetector`, adaptive
cutoff) was also built and tested — it's covered at the end of Question 2.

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
- **Never crashes, but never finishes either:** maze 1, maze 4, maze 7. The robot just drives
  around forever without a crash. Maze 7 is the single safest maze — the robot never even gets
  close to a wall during the whole run.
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

### What about a "smarter" detector that adapts to lighting? (Baseline 2)

We also built and fully tested a second wall-detector that adjusts its color-brightness cutoff
per-frame instead of using one fixed number, specifically to survive the kind of lighting problem
described above. Across the same 792 runs, it actually crashed *more* overall (700/792 vs.
581/792 for the current controller). It does work better in exactly one case it was built for —
badly washed-out/overexposed frames, where the fixed-cutoff detector goes completely blind (0%
wall pixels seen) and the adaptive one still sees the wall correctly (96% seen). But in every
other condition, including a totally clean camera, its "adaptive" cutoff ends up too strict and
throws away real wall pixels, giving the robot a weaker, later warning before it hits something.
Full pixel-level explanation of why is in `problem.md`.

---

## Question 3: Can we detect a navigation decision becoming unreliable before it fails?

**Short answer: yes, there is a real, measurable early-warning signal — but it currently raises
false alarms far too often to trust on its own.**

### What we tested

Using only signals the robot itself can already measure every step (no cheating with hidden
"true" position or distance sensors) — things like how much of the camera view looks like wall
color, how sharp/bright/colorful the image is, and how fast the wheels are turning — we trained a
model to answer one question every 1/30th of a second: *"is this robot going to crash in the next
3 seconds?"*

To keep the test fair, the model was trained on 7 mazes, tuned on 2 different mazes, and only
graded on the final 2 mazes it had never seen in any form before (train_maze_10 and
train_maze_11). This matters — it proves any signal found isn't just the model memorizing one
maze's layout.

### What we found

- The model can tell "about to crash" apart from "driving normally" clearly better than random
  guessing. On a scale where 0.50 = pure guessing and 1.00 = perfect, it scored 0.72-0.87
  depending on the exact test (0.87 on the tuning mazes, 0.72 on the completely unseen mazes). A
  simpler model (plain logistic regression) also cleared 0.5 comfortably (0.73-0.78), confirming
  this isn't a fluke of one particular model.
- **The signals that matter most**, in order: how much of the right-camera view reads as "wall"
  color, how much of the front-camera center reads as "wall" color, how sharp the image is, and
  how saturated (colorful) the image is. This makes intuitive sense — these are exactly the
  readings that degrade right before a corruption-caused failure.
- **The catch:** when we tune the model to catch most upcoming crashes (about 80% of them), it
  also falsely "cries wolf" a lot — roughly 23,000 false alarms per hour of driving in the
  unseen-maze test. A warning system that fires that often is not usable as-is; the robot (or a
  human watching it) would learn to ignore it.

### Plain-English verdict

The core idea works: the robot's own everyday perception readings do carry an early warning sign
before things go wrong, even on mazes the model has never seen. But this first, simplest version
of the idea is too jumpy — it reacts to single noisy frames instead of a real, sustained trend. The
natural next step (not yet built) is to only sound the alarm when the warning signal holds steady
for several frames in a row, rather than acting on any single frame — that should cut the false
alarms down a lot while keeping the real warnings, and is the direction to try next.
