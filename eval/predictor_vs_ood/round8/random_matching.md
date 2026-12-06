# Random warnings: first try not matched, one rescale (decided 2026-12-06 before the rerun)

Rule fixed before step 2 (CLOSED_LOOP_THRESHOLD.md): matched if looks per run minute AND seconds under the speed cap per run (3 corruptions pooled) are both within 20% of ours; if not, both rates are scaled once and random is rerun.

First try (scale 1.0, [tables_random_first_try.md](tables_random_first_try.md)): looks per run minute 2.24 vs ours 2.44 (-8%, ok); seconds under the cap 3.70 vs 5.52 (-33%, not matched).

Rescale chosen from those two time-cost numbers only (no outcome used): the scale must lie in 1.19-1.31 for both to land within 20% (looks 2.24 x s, cap 3.70 x s). **s = 1.25** (expected looks +15%, cap -16%). Run once as `r8_run.py random 1.25`; whatever it gives is reported.
