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
| Low-lighting | 5 levels | `low_illumination`, 5 levels | Matches |
| Blur | Motion Blur + Defocus Blur (separate, 5 levels each) | Single `blur` (Gaussian, 5 levels) | We don't distinguish blur cause; acceptable simplification, worth noting as a limitation |
| Occlusion | Spatter (dirt/droplets), 5 levels | `occlusion` (fixed black corner patch), 5 levels | Conceptually aligned; theirs is more organic/textured |
| Noise | Speckle (**multiplicative**, proportional to pixel intensity), 5 levels | `noise` (**additive Gaussian**, fixed std), 5 levels -- verified in `corruption.py:73-77` | **Real discrepancy**, not cosmetic: multiplicative noise would scale with the maze's flat wall/floor brightness, additive noise doesn't. Flagged for a decision, not yet changed. |
| Reduced FOV | Fixed single reduction (no severity levels) | `reduced_fov`, 5 levels (digital center-crop+upscale proxy, `corruption.py:96-111`) | We're more thorough here; ours is a digital proxy, not a true optical FOV change (documented limitation already in code) |
| Camera-crack | Fixed lens-fracture pattern | Not implemented | Gap vs. RobustNav, but not requested by advisor's corruption list |
| Brightness/contrast | Not a separate category | `brightness_contrast`, 5 levels | Our own addition, per advisor's explicit list -- no RobustNav equivalent |
| Dynamics corruptions | 3 classes, 44 configs | None | Deliberately out of scope -- advisor's brief is vision-only reliability |
| Metrics | SR, SPL, collisions, min/terminal distance, stop-failure | outcome (success/collided/timeout), `dist_to_target`, `path_length_m`, `sim_time_s`, collision flag | SR/collision-rate/timeout-rate directly available from `summary.jsonl`; **SPL is not yet computed** -- needs each trial's shortest-path length, obtainable via BFS over each maze's grid (`grid_size`/`cell_size` already in world `customData`) |
| Agents/baselines | Learned RL policies only (no classic-CV comparison) | Planned: rule-based CV (current) -> improved normalized-threshold CV -> learned CNN | Point of differentiation for this paper: RobustNav studies robustness *within* learned policies; this work additionally compares *classic CV vs. learned* reliability under corruption |
| Train/test split | 60 train / 15 held-out test scenes, corruption only at test time | `training_worlds/` (11) / `testing_worlds/` (2), corruption only at eval time via env vars | Same structure, smaller scale (appropriate for this project's scope) |

## Action items this review surfaced

1. **Decide on the noise model**: keep additive Gaussian (simpler, already
   implemented and calibrated) or switch `_noise()` to multiplicative/speckle
   to match RobustNav's convention. Not changed yet -- pending a decision.
2. **Implement SPL**: needs a shortest-path-length calculation per
   start/target pair (BFS over the maze grid) to pair with the already-logged
   `path_length_m` and `outcome`.
3. Optionally split `blur` into separate motion-blur and defocus-blur
   variants if the paper wants that granularity -- not required by the
   advisor's original list, which just says "blur at multiple levels."
