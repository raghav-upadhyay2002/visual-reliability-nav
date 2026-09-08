# Proposal: Detecting Unreliable Visual Decisions

Addresses the open item from the advisor's plan ([[project-ral-reliability-paper]]):
can the robot tell, per-decision, when its own visual input is not trustworthy
enough to act on -- rather than just measuring how often corruption makes it
fail (which `RESULTS.md` already answers for the baseline).

## 1. Why the outcome label alone won't work here

The obvious ground truth -- "did this trial end in collision?" -- is
contaminated for this codebase specifically. `RESULTS.md` already shows the
baseline controller collides/times out almost independent of corruption:
**0% success on `clean`**, and successes cluster on 2-3 mazes regardless of
which corruption ran. That's a structural right-hand-wall-following loop-trap,
not a perception failure. A predictor trained to fire on "will this trial end
badly" would mostly learn to recognize *that* bug, not visual unreliability.

So the label needs to be defined at the **decision** level, isolated from
navigation logic, not at the **trial-outcome** level.

## 2. Definition: a decision is "unreliable" when corruption changes it

The codebase already computes this for free. `trial_logger.LOG_HEADER`
(`controllers/maze_nav/trial_logger.py:68-79`) logs two parallel detector
outputs every single frame:

- `wall_ahead/left/front_right/right`, `target_visible`, `target_direction` --
  from the **corrupted** frame (what actually drove the robot)
- `wall_ahead_clean/left_clean/front_right_clean/right_clean`,
  `target_visible_clean`, `target_direction_clean` -- the **same detectors**
  run on the **pre-corruption** frame, via a separate detector instance that
  never influences steering

Define, per logged row:

```
y_unreliable(t) = 1 if any of the corrupted flags/direction at t
                       differ from their _clean counterpart at t
                  else 0
```

This is a direct, causal measure of "corruption flipped what perception
concluded" -- decoupled from whether that flip happened to matter for the
trial's outcome. It requires **no new simulation runs**: it's computable today
from the 792 trials already sitting in `eval/results/*/summary.jsonl` and
their per-step CSVs.

**Secondary, weaker label (for analysis, not primary training target):**
"consequential divergence" -- a `y_unreliable(t)=1` row where a collision
occurs within some short horizon (e.g. 2s) afterward. Useful for reporting
*which* divergences actually mattered (ties back to outcome), but not as the
main target, for the reason in §1.

## 3. Features: what the robot can compute about itself, at test time

No privileged simulator info (pose, ground-truth distance) -- only signals
derivable from the camera pipeline itself, so this generalizes to a real
robot. Candidates, all cheap, all already adjacent to existing detector code:

**Margin-to-threshold (introspection on the detector's own decision boundary)**
- `|center_frac - WALL_FRAC_THRESHOLD|`, same for left/right zones
  (`vision_color.py:40`, threshold 0.45) -- a reading sitting right at 0.45 is
  one corrupted pixel away from flipping; a reading at 0.05 or 0.95 is not.
- `|red_pixel_count - 50|` for the target detector (`vision.py:44`)
- Right-camera wall-fraction margin (`vision_color.detect_walls_status_right_color`)

**Temporal instability** (rolling window over the last 5-10 frames, already
logged every row)
- Frame-to-frame variance of `center_density`/`left_density`/`right_density`/`mean_right`
- Flip-rate of the boolean wall flags over the window (a flag chattering
  true/false/true is a low-confidence signal even before the debounce logic
  smooths it)

**Generic image-quality descriptors** (corruption-agnostic domain-shift
signal -- matters for generalizing to corruption types not seen in training)
- Global brightness mean/std, HSV saturation mean, Laplacian variance (blur
  proxy), overall edge count -- computed directly on the frame already passed
  to the detectors, no extra camera reads needed

**Cross-signal consistency**
- Physically implausible combinations (e.g. `wall_left` and `wall_front_right`
  both true, which the maze's 0.5m cell width makes rare) as a sanity-check feature

`decision_latency_ms` is already logged too; include it but expect it to be
uninformative (compute time, not perception quality) -- a cheap ablation to
report rather than a hypothesis.

## 4. Modeling plan, staged from data that already exists

**Stage A -- interpretable baseline (buildable immediately, no new sim runs).**
Build `eval/reliability_dataset.py`: join the existing per-step CSVs, compute
the features in §3, emit `y_unreliable` from §2. Train logistic regression /
gradient-boosted trees (matches the classic-CV baseline's complexity level --
appropriate as the paper's first reliability result, not a leap straight to
deep learning). This directly extends the "3-baseline" comparison already in
[[project-ral-reliability-paper]]: rule-based CV → normalized-threshold CV →
learned action model; here it's rule-based introspection → learned introspection.

**Stage B -- evaluation as selective prediction.** Report AUROC/AUPRC for
`y_unreliable`, plus a risk-coverage curve: sweep the predicted-unreliable
threshold and plot (fraction of frames the robot would still act on) vs.
(divergence rate among the frames it acts on). This is the natural metric for
the eventual ACT/RE-OBSERVE/ESCALATE controller the advisor described, without
building that controller yet -- per [[project-ral-reliability-paper]], the
first goal is detecting predicted failure, not the full 3-way system. Split
results two ways using splits that already exist:
- by held-out corruption type (train on 6 of 7, test on the 7th) -- tests
  whether the predictor learns "corruption in general" or memorizes one type
- by held-out maze (`testing_worlds/` vs `training_worlds/`) -- tests it
  isn't keying off maze-specific geometry

**Stage C -- CNN on raw frames (stretch, only if Stage A underperforms).**
Sampled frames already exist at 0.5s intervals, 128x96 PNG
(`config.IMAGE_SAMPLE_INTERVAL_S`/`IMAGE_SAVE_SIZE`). A small CNN predicting
the same `y_unreliable` label from raw pixels would mainly help where a scalar
feature can't localize the problem -- occlusion is the clear candidate, since
"45% of the frame is blacked out in one corner" isn't captured by any global
brightness/margin feature. Worth trying specifically on `occlusion`, not
necessarily across all corruption types.

**Stage D -- closed-loop controller (explicitly out of scope for now).**
Wiring the predictor into an actual ACT/RE-OBSERVE-RECOVER/ESCALATE loop and
re-running the eval sweep to see if success rate improves. Deferred per
[[project-ral-reliability-paper]] and [[feedback-maze-complexity]] -- get the
detector working and measured first.

## 5. Related work this leans on

(Previously written up in more detail in a now-deleted `RELATED_WORK.md` --
condensed here so this proposal doesn't depend on that file.)

- **RobustNav** (Chattopadhyay et al., ICCV 2021) -- benchmarks *how much*
  corruption hurts a policy. Already used to shape `corruption.py`'s taxonomy
  and severity scheme; doesn't address per-decision reliability itself.
- **Competence-Aware Path Planning via Introspective Perception** (Rabiee &
  Biswas, arXiv:2109.13974) -- closest blueprint: a competence predictor
  estimates failure probability from perception-pipeline internals (not raw
  pixels), feeding a normal/recovery/escalation decision. §3's
  margin-to-threshold and temporal-instability features are directly in this
  spirit -- they're introspection on the wall/target detectors' own internal
  state, not new sensing.
- **Failure Prediction with Statistical Guarantees for Vision-Based Robot
  Control** (Farid & Majumdar et al., arXiv:2202.05894) -- trains a failure
  predictor as a safety layer on raw sensor observations only, with
  statistical (conformal-style) guarantees on the false-negative rate. Relevant
  to Stage C, and to how Stage B's risk-coverage evaluation should eventually
  be tightened from "AUROC is good" to "the escalation rate needed for a
  target miss-rate guarantee."

## 6. Concrete next steps

1. `eval/reliability_dataset.py` -- build the labeled feature table from
   existing `eval/results/*/`. No new Webots runs needed for Stage A.
2. `eval/reliability_model.py` (or a notebook, matching `results_visualization.ipynb`'s
   pattern) -- train Stage A's classifier, produce AUROC/AUPRC + risk-coverage
   plots, held out by corruption type and by maze.
3. Add a `RELIABILITY_RESULTS.md` (parallel to `RESULTS.md`) reporting Stage A/B
   findings once run.
4. Decide, from Stage A/B results, whether Stage C (CNN on raw occlusion
   frames) is worth the added complexity before writing it.
