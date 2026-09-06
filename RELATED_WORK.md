# Related Work: RobustNav (ICCV 2021)

**Chattopadhyay, Hoffman, Mottaghi, Kembhavi. "RobustNav: Towards Benchmarking
Robustness in Embodied Navigation." ICCV 2021.**
arXiv: https://arxiv.org/abs/2106.04531 · Code: https://github.com/allenai/robustnav

Reviewed to organize this project's benchmark design per the advisor's plan.
We do not reproduce RobustNav's system -- this is a comparison to check our
corruption taxonomy, evaluation methodology, and train/test structure are
reasonable, and to identify where this work's scope deliberately diverges.

## Their experimental design

**Visual corruptions** (7, affecting RGB observations, most at 5 severity
levels, ImageNet-C style):
- Spatter -- occlusion from dirt/water droplets on the lens
- Motion Blur -- camera jitter during movement
- Defocus Blur -- out-of-focus optics (kept separate from motion blur)
- Speckle Noise -- **multiplicative** noise proportional to pixel intensity
- Low-lighting -- reduced illumination
- Lower-FOV -- fixed 79 deg -> 39.5 deg field-of-view reduction (no severity levels)
- Camera-crack -- randomized lens fracture pattern, fixed seed (no severity levels)

**Dynamics corruptions** (affecting transition dynamics, not vision -- out of
scope for this project): Motion Bias, Motion Drift, Motor Failure (44 total
configurations).

**Evaluation metrics**: Success Rate (SR) and SPL (Success weighted by Path
Length, `success * l / max(l, p)`) as primary metrics; plus collision counts,
minimum and terminal distance-to-target, and "stop-failure" (agent halts too
early or too late).

**Agents**: end-to-end RL policies (frozen ResNet-18 encoder -> compressor ->
GRU actor-critic), RGB and RGB-D variants, on PointNav (GPS+Compass) and
ObjectNav (12 categories, no GPS) tasks.

**Train/test structure**: 60 training scenes, 15 held-out test scenes;
corruptions applied only at test time, never during training.

## Comparison to this project

| Axis | RobustNav | This project | Notes |
|---|---|---|---|
| Low-lighting | 5 levels | `low_illumination`, 5 levels (V+S scaling + noise, `corruption.py:42-67`) | **Real bug found and fixed during the baseline-1 sweep**: the original version only scaled HSV Value, on the theory that keeping hue/saturation intact reads as "darker" not "differently colored" -- but `ColorWallDetector` reads ONLY hue+saturation and never touches V. Measured on a real sweep trial: wall-density differed by <0.0006 between severity 1 and 5 (rounding noise, not a real effect), with bit-identical `wall_ahead/left/front_right/right` flags every frame -- i.e. every `low_illumination` severity was behaving exactly like `clean`. Fixed by also scaling saturation down and adding noise proportional to severity (mimicking a real camera's dropping SNR in low light); re-verified on a real clean-condition frame: wall-color-fraction density now drops ~40% from severity 1 to 5 (0.29 -> 0.17), and severity 5 looks like a genuinely noisy, desaturated low-light photo, not just a dimmed clean one. **10 trials (all on `train_maze_01`) completed before this fix and need a `--force` re-run** once the full sweep finishes. |
| Blur | Motion Blur + Defocus Blur (separate, 5 levels each) | `motion_blur` (directional, diagonal kernel) + `defocus_blur` (isotropic Gaussian), 5 levels each | Matches, after fixing a real bug found during pre-sweep verification: the original horizontal kernel could not blur this camera's dominant feature (a horizontal wall/floor boundary line, from the pitched-down mount) at all -- a horizontal kernel only mixes pixels within the same row, and that boundary is already uniform along each row. Measured effect on wall-density readings across severities 1-5 was ~0.0006 (noise-level) with the horizontal kernel vs. ~35x larger and clearly monotonic for `defocus_blur` at the same severities. Switched to a diagonal kernel (`corruption.py:62-79`); re-verified effect is now real and visible (confirmed both in density numbers and saved images). |
| Occlusion | Spatter (dirt/droplets), 5 levels | `occlusion` (black patch, size=severity, position randomized per trial/seed), 5 levels -- `corruption.py:83-107`, verified visually distinct positions across seeds | Conceptually aligned; theirs is more organic/textured, ours keeps position as a controlled per-trial nuisance variable rather than a fixed confound |
| Noise | Speckle (**multiplicative**, proportional to pixel intensity), 5 levels | `noise` -- switched to **multiplicative/speckle** (`out = pixel * (1 + N(0, std))`), 5 levels, `corruption.py:110-124`. Verified: on a two-band test image, noise std scales ~5-7x higher on the bright band than the dark band at every severity. | Matches. Also surfaced a real finding: severity 5 causes the color-based target detector to false-positive (target_visible True for the whole trial vs. 0 times at severity 1) while wall detection reads all-False, compounding into fast (~2-3s) full-speed collisions -- a genuine, well-calibrated "unreliable visual decision" case for the failure-analysis section, not a bug. |
| Reduced FOV | Fixed single reduction (no severity levels) | `reduced_fov`, 5 levels (digital center-crop+upscale proxy, `corruption.py:96-111`) | We're more thorough here; ours is a digital proxy, not a true optical FOV change (documented limitation already in code) |
| Camera-crack | Fixed lens-fracture pattern | Not implemented | Gap vs. RobustNav, but not requested by advisor's corruption list |
| Brightness/contrast | Not a separate category | `brightness_contrast`, 5 levels | Our own addition, per advisor's explicit list -- no RobustNav equivalent |
| Dynamics corruptions | 3 classes, 44 configs | None | Deliberately out of scope -- advisor's brief is vision-only reliability |
| Metrics | SR, SPL, collisions, min/terminal distance, stop-failure | outcome (success/collided/timeout), `dist_to_target`, `path_length_m`, `sim_time_s`, collision flag, and now **`spl`** (`eval/maze_graph.py` + `eval/summary.py`) | SR/collision-rate/timeout-rate directly available from `summary.jsonl`. SPL implemented via BFS over the maze's actual wall graph (parsed from each world's `Wall` node names, not straight-line distance -- verified the wall count matches a perfect maze exactly, 49 closed walls for an 8x8 grid); `spl` forced to 0 on any non-success outcome, `None` when the world lacks grid metadata. |
| Agents/baselines | Learned RL policies only (no classic-CV comparison) | Planned: rule-based CV (current) -> improved normalized-threshold CV -> learned CNN | Point of differentiation for this paper: RobustNav studies robustness *within* learned policies; this work additionally compares *classic CV vs. learned* reliability under corruption |
| Train/test split | 60 train / 15 held-out test scenes, corruption only at test time | `training_worlds/` (11) / `testing_worlds/` (5: `mazesolving_test.wbt` legacy + `train_maze_12` + 3 new `test_maze_13/14/15`), corruption only at eval time via env vars | Same structure, smaller scale. Expanded test set 2->5: new mazes use fresh seeds (2001-2003) AND wall/floor color pairs not used by any of the 12 other worlds (the old `train_maze_12` reused `train_maze_01`'s exact colors) -- verified no duplicate wall-layout across all 15 worlds via `eval/maze_graph.py`, and confirmed the new worlds actually load/navigate correctly via a real smoke test. |

## Action items this review surfaced

1. ~~Decide on the noise model~~ -- done: `_noise()` switched to
   multiplicative/speckle noise, matching RobustNav's convention.
2. ~~Implement SPL~~ -- done: `eval/maze_graph.py` does BFS over each maze's
   actual wall graph (parsed from the world file's `Wall` node names) to get
   the true shortest-path length, paired with the logged `path_length_m` and
   `outcome` in `eval/summary.py`.
3. ~~Optionally split `blur` into separate motion-blur and defocus-blur
   variants~~ -- done: `motion_blur` (directional) and `defocus_blur`
   (isotropic) are now separate corruption types, verified visually distinct.

## Related Work: Reliability / Uncertainty-Aware Visual Navigation

Reviewed to inform the design of checklist item #4 (the ACT / RE-OBSERVE /
ESCALATE reliability component) and item #5's evaluation metrics (AUROC/AUPRC,
risk-coverage curve). RobustNav (above) benchmarks *how much* corruption hurts
a policy; this literature is about *predicting, per-decision, whether the
current observation is trustworthy* -- the actual research question in the
advisor's plan.

## Closest direct match: Competence-Aware Path Planning via Introspective Perception

Rabiee & Biswas, "Competence-Aware Path Planning via Introspective
Perception" (arXiv:2109.13974). This is close to a blueprint for our exact
reliability component:
- **Introspective perception**: instead of trusting every perception output
  equally, the robot monitors its own intermediate representations to detect
  when perception is degraded (poor lighting, ambiguous features, motion
  blur -- the same corruption families we're studying).
- **Competence predictor**: a model trained to estimate the probability of
  navigation failure *before* it happens, from perception-pipeline features.
- **Three-way decision framework**: normal operation (confidence high) ->
  recovery (confidence low: corrective action / request more information) ->
  model escalation (introspection reveals a fundamental perceptual
  limitation: invoke a stronger/specialized model). This maps almost exactly
  onto ACT / RE-OBSERVE-RECOVER / ESCALATE from the advisor's plan.

## Failure prediction with statistical guarantees (vision-only, no privileged info)

Farid, Majumdar et al., "Failure Prediction with Statistical Guarantees for
Vision-Based Robot Control" (arXiv:2202.05894). Directly relevant to how we'd
build and evaluate our own predictor:
- Trains a failure predictor as a safety layer on top of a black-box control
  policy, using **raw sensor observations only** (stacked depth images for a
  drone, RGB-D for grasping) -- no ground-truth/privileged state, matching
  our own vision-only constraint exactly.
- Provides **PAC-Bayes bounds** (not conformal prediction) on failure
  prediction error that hold with high probability over training datasets,
  specifically handling the practical problem that failures are rare events.
- Evaluates via **False-Negative Rate vs. False-Positive Rate tradeoff
  curves** -- structurally the same idea as the risk-coverage curve on our
  own evaluation list (trading missed failures against unnecessary
  stops/escalations), and a concrete precedent for why AUROC/AUPRC are the
  right metrics to report rather than a single threshold's accuracy.

## Conformal prediction / risk control for navigation safety

A family of recent methods (Conformal Risk Control, conformalized MPC with
OOD-adaptive safe fallback controllers, conformal uncertainty handling for
crowd navigation) use **conformal prediction** to calibrate uncertainty
estimates into statistical safety guarantees without assuming a parametric
error distribution, including online/adaptive versions that update as new
errors arrive. Relevant as an alternative (distribution-free) route to the
same statistical-guarantee goal the PAC-Bayes paper above pursues -- worth
keeping in mind if the eventual reliability predictor needs a calibrated
"safe to act" threshold rather than a raw uncertainty score.

## Model cascades / learning-to-defer / selective prediction

General ML framing directly matching the advisor's "lightweight model most of
the time, stronger model only when needed" design: in a **model cascade**,
easy cases are resolved by an early, cheap model and only hard/uncertain
cases escalate to a later, more expensive one. **Selective prediction**
formalizes "act confidently or abstain"; **learning-to-defer** extends this to
"abstain to what" (a human, or in our case a stronger perception model).
This is the general-ML vocabulary for exactly the ACT/ESCALATE split in the
advisor's plan, and for the "percentage of frames requiring the stronger
model" metric already on the evaluation list.

## How this shapes our reliability-component design

1. **Predictor input must stay vision-only** (per Farid et al. and our own
   constraint) -- feed it perception-pipeline features (wall densities,
   cross-camera/clean-vs-corrupted divergence -- see the `*_clean` columns
   added to `trial_logger.py` this session), never ground-truth corruption
   type/severity, which won't exist at deployment.
2. **Frame this first as failure prediction / selective prediction**, not the
   full 3-way system -- matches both the advisor's explicit instruction
   ("first determine whether we can reliably predict when the current visual
   navigation decision is likely to fail") and how the closest prior work
   (Rabiee & Biswas) actually built theirs: competence estimation first,
   3-way policy second.
3. **Report FNR/FPR tradeoff (risk-coverage curve) and AUROC/AUPRC**, not
   just point accuracy -- directly precedented by Farid et al., and already
   on the advisor's evaluation list.
4. **The `*_clean` vs. corrupted perception columns** (added this session,
   see below) are exactly the kind of dense, per-frame introspective signal
   Rabiee & Biswas's competence predictor learns from -- we get it for free
   from the corruption pipeline instead of needing a learned intermediate
   representation.

Sources: [Failure Prediction with Statistical Guarantees for Vision-Based Robot Control](https://arxiv.org/html/2202.05894.pdf) - [Competence-Aware Path Planning via Introspective Perception](https://arxiv.org/pdf/2109.13974) - [GroundControl: Anticipating Navigation Failures in Vision-Language Agents](https://arxiv.org/html/2606.20479) - [Towards Generalizable Safety in Crowd Navigation via Conformal Uncertainty Handling](https://arxiv.org/html/2508.05634) - [Safe Probabilistic Planning for Human-Robot Interaction using Conformal Risk Control](https://arxiv.org/html/2603.10392v1) - [Safe, Out-of-Distribution-Adaptive MPC with Conformalized Neural Network Ensembles](https://arxiv.org/pdf/2406.02436)
