#!/usr/bin/env bash
# Baseline 1 (absolute thresholds) vs Baseline 2 (per-frame relative
# saturation floor, see controllers/maze_nav/vision_color_relative.py)
# under the full clean + corruption-type x severity matrix.
#
# 11 training mazes x (1 clean + 7 corruptions x 5 severities) x 2 seeds
# = 792 trials per detector, 1584 total. Run sequentially (not
# concurrently with each other) at --jobs 8 -- validated as the largest
# stable concurrency on this 16-core machine; --jobs 16 caused real
# failures (processes that never started, and processes that stalled
# with zero simulated steps).
set -euo pipefail
cd "$(dirname "$0")/.."

COMMON_ARGS="--world-set train --num-seeds 2 --timeout 300 --sim-timeout 240 --jobs 8"

echo "=== Baseline 1 (absolute thresholds) full corruption sweep ==="
MAZE_NAV_DETECTOR=absolute python eval/run_eval.py $COMMON_ARGS --run-name baseline1_full_corruption_sweep

echo "=== Baseline 2 (relative saturation floor) full corruption sweep ==="
MAZE_NAV_DETECTOR=relative python eval/run_eval.py $COMMON_ARGS --run-name baseline2_full_corruption_sweep

echo "=== Both sweeps complete ==="
