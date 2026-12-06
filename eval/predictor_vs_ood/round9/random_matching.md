# Random warnings: first try not matched, one rescale (decided 2026-12-06, before the rerun)

Rule fixed in CHOICES.md before any test run: matched if looks per driving minute AND seconds under the speed cap per run (3 corruptions pooled) are both within 20% of ours at 1.5; if not, both rates are scaled once and random is rerun.

First try (scale 1.0, [tables_random_first_try.md](tables_random_first_try.md)), from the logs, no outcome used:

| | looks | driving min | looks per driving min | seconds under the cap per run |
|---|---|---|---|---|
| ours 1.5 | 70 | 94.2 | 0.743 | 0.214 |
| random | 81 | 99.1 | 0.817 (+10%, ok) | 0.147 (-31%, not matched) |

No single scale fixes both within 20% (looks need s <= 1.09, cap seconds need s >= 1.16). Chosen from those two time-cost numbers only: **s = 1.12**, which makes the two gaps equal in size (about +23% looks, -23% cap seconds, if both scale in proportion). Run once as `r9_run.py random 1.12`; whatever it gives is reported, no second rescale. The cap seconds are tiny for ours (0.2 s per run), so the looks match is the one that matters.
