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
