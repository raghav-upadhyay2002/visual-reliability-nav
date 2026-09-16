#!/usr/bin/env bash
# One-time repair: corruption.py's noise-parameter dict used key 'std' but
# the column-name lookup only knew 'noise_std', so every noise-condition
# trial crashed at startup (KeyError) before logging a single row. Fixed
# in corruption.py; this re-runs ONLY the noise trials (110 per detector)
# with --force so they land in the same summary/run-name as the rest of
# the already-valid 682 trials per sweep.
set -euo pipefail
cd "$(dirname "$0")/.."

COMMON_ARGS="--world-set train --corruptions noise --severities 1 2 3 4 5 --num-seeds 2 --timeout 300 --sim-timeout 240 --jobs 8 --force"

echo "=== Re-running Baseline 1 (absolute) noise trials ==="
MAZE_NAV_DETECTOR=absolute python eval/run_eval.py $COMMON_ARGS --run-name baseline1_full_corruption_sweep

echo "=== Re-running Baseline 2 (relative) noise trials ==="
MAZE_NAV_DETECTOR=relative python eval/run_eval.py $COMMON_ARGS --run-name baseline2_full_corruption_sweep

echo "=== Noise trial repair complete ==="
