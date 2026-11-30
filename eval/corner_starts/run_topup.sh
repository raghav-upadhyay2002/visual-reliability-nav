#!/bin/bash
# The top-up sweep (option 2 of TOPUP_PLAN.md, approved 2026-11-29): 1,040 runs, 60 s limit, 5 Webots at a time.
# Run from the repository root:   bash eval/corner_starts/run_topup.sh      (can be stopped and restarted: --resume)
# Results: eval/results/nav_topup_2026-11-29/   (not committed: eval/results is git-ignored)
# NO defocus_blur. All 20 mazes, severities 4 and 5.
OUT=eval/results/nav_topup_2026-11-29
# reduced_fov: 3 corner starts per maze and severity = 120 runs
python eval/nav_eval.py --resume $OUT --walls network --corruptions reduced_fov --severities 4 5 \
    --starts corner --corner-count 3 --max-time 60 --jobs 5
# motion_blur: 10 old-style (random) starts per maze and severity = 400 runs
python eval/nav_eval.py --resume $OUT --walls network --corruptions motion_blur --severities 4 5 \
    --starts 1001 1002 1003 1004 1005 1006 1007 1008 1009 1010 --max-time 60 --jobs 5
# occlusion: 13 old-style (random) starts per maze and severity = 520 runs (the first 10 are the same starts as in motion_blur)
python eval/nav_eval.py --resume $OUT --walls network --corruptions occlusion --severities 4 5 \
    --starts 1001 1002 1003 1004 1005 1006 1007 1008 1009 1010 1011 1012 1013 --max-time 60 --jobs 5
