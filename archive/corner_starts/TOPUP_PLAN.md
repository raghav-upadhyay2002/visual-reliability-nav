# Top-up sweep plan (2026-11-28): NOT launched, estimate above 12 hours

Rule (set by you): at least 40 close-call events per danger corruption over all 20 mazes, old + new sweeps, severities 4-5; per corruption the start type with more close calls per simulated hour in the existing data; time limit 120 s for defocus_blur, 60 s otherwise; runs equal over the 20 mazes (and severities 4 and 5). Numbers: `python eval/corner_starts/topup_plan.py` (writes `topup_plan.csv`). Margin 1.25 on the run count; speed 2.4 simulated hours per wall-clock hour (the pilot, 5 Webots at a time; the old sweeps ran at 1.9 and 3.8).

| corruption | old events (sev 4-5) | new needed | start type (events per simulated hour: old-style / corner) | events per run | runs | simulated hours | wall-clock hours |
|---|---|---|---|---|---|---|---|
| reduced_fov | 44 | 0 | corner (17.1 / 22.7) | 0.204 | 0 | 0 | 0 |
| occlusion | 16 | 24 | old-style random starts (3.9 / no corner data) | 0.06 | 520 (13 per maze and severity) | 8.0 | 3.3 |
| motion_blur | 19 | 21 | old-style (5.3 / 1.5) | 0.07 | 400 (10) | 5.3 | 2.2 |
| defocus_blur | 7 | 33 | old-style (0.55 / no corner data) | 0.015 | 2,760 (69) | 74.7 | 31.1 |
| **total** | | | | | **3,680** | **88.0** | **36.7 (23-46)** |

**36.7 hours is above the 12-hour limit, so nothing was launched.** Almost all of it is defocus_blur: only 3 old events at severity 4-5 happen within 120 s, so one run in about 67 gives a close call. That rate rests on 3 events (80% interval 0.008-0.032 per run, i.e. 1,235 to 7,486 runs).

Things to know about the rule:
- reduced_fov already has 44 old events, so it gets **no new runs and the fresh test would have no reduced_fov**, the corruption with half of all close calls and 14 of 31 collisions.
- "Old-style" starts means random start cells (`NAV_START=<number>`; the 5 fixed starts at severity 4-5 are already in the old data and would repeat). Their rate is assumed to equal that of the 5 fixed starts.
- motion_blur: counted over all mazes the old starts give 5.3 per hour, the corner pilot 1.5 per hour. On the pilot's 7 mazes alone the old starts gave 0 events, so this choice is uncertain.
- Existing-data rates at severity 4-5; the pilot used severity 5 only.

Options (your decision):
1. **Rule without defocus_blur** (occlusion + motion_blur): 920 runs, 13.3 simulated hours, about 5.5 wall-clock hours (3.5-7). defocus_blur stays at 7 events.
2. Option 1 plus **a floor of about 20 new reduced_fov events** (corner starts, 3 per maze and severity = 120 runs, 1.1 simulated hours, about 0.5 wall-clock hours), so the fresh test contains reduced_fov: 1,040 runs, 14.4 simulated hours, about 6 wall-clock hours.
3. defocus_blur inside the 12-hour budget: with options 1-2 about 6 wall-clock hours remain, which buys roughly 150 runs and about 2 events: not worth it.
4. Run the full plan (37 wall-clock hours, 23-46).
