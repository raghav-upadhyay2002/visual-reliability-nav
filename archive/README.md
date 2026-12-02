# Archive

History: reports of finished analyses. Nothing here is maintained or needed to run the project. Reports are dated
snapshots: they name files, folders and commands as they were then, and some mention `.log` files that are not kept.
The code that produced them is in git history; the last commit with the old layout is `4592ea1`
(`git worktree add ../old-version 4592ea1`).

| Folder | What it found |
| --- | --- |
| [close_calls/](close_calls/REPORT.md) | Where the robot comes within 6 cm of a wall: the same few places, mostly corners |
| [corner_starts/](corner_starts/PILOT_REPORT.md) | Starting before corners gives shorter runs but not more close calls per run; [how the extra sweep was sized](corner_starts/TOPUP_PLAN.md) |
| [predictor_rounds_1_to_4/](predictor_rounds_1_to_4/RESULTS.md) | Development of the failure predictor on the old data: [round 2](predictor_rounds_1_to_4/round2/RESULTS.md), [round 3](predictor_rounds_1_to_4/round3/RESULTS.md), [round 4](predictor_rounds_1_to_4/round4/RESULTS.md) |
| [first_controller/](first_controller/RESULTS_maze_nav_baseline.md) | The first controller (colour detection and wall following) on an older maze set: why the project moved to a wall network and a map. [Collision diagnoses](first_controller/problem.md), [outcomes](first_controller/2026-09-25_outcomes_and_diagnosis.md) |
