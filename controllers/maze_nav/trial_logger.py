"""Per-trial CSV logging.

Log location is configurable via env vars so batch runs (e.g. sweeping
corruption severities) can redirect output without editing this file.
"""

import csv
import datetime
import os

# repo_root/manual_runs -- default destination for a standalone/interactive
# Webots run (no MAZE_NAV_LOG_DIR, i.e. not launched by eval/run_eval.py,
# which always sets its own). Keeps manual debug output out of the
# controller's own source folder, parallel to eval/results/ for sweep output.
_CONTROLLER_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_MANUAL_LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(_CONTROLLER_DIR)), 'manual_runs')

LOG_HEADER = [
    'sim_time_s',
    'wall_ahead', 'wall_left', 'wall_front_right', 'wall_right',
    # *_density/mean_right hold different quantities depending on which
    # detector ran (vision.WallDetector -- edge density / mean brightness --
    # vs vision_color.ColorWallDetector -- wall-color pixel fraction, same
    # column names kept for schema stability; check whether the source world
    # had a wall_color in customData to know which detector was active).
    'left_density', 'center_density', 'right_density', 'mean_right',
    'target_visible', 'target_direction',
    'left_velocity', 'right_velocity',
    # eval-only, from the supervisor/proximity sensors -- never fed back into
    # the navigation decisions above
    'dist_to_target', 'collided', 'outcome',
    # eval-only, constant across a trial -- where spawn.randomize_spawn() put
    # the robot/target this run (or the world's baked-in positions, if the
    # world has no grid_size/cell_size customData for randomization)
    'start_x', 'start_y', 'target_x', 'target_y',
    # eval-only, constant across a trial -- see corruption.py. 'clean' / 1 when
    # MAZE_NAV_CORRUPTION isn't set (i.e. every trial before this existed).
    'corruption_type', 'corruption_severity',
    # debugging-only, from the supervisor -- ground-truth position/heading,
    # never fed into navigation (same rule as dist_to_target/collided above).
    # Added to directly see the robot's physical path (e.g. confirming a
    # suspected orbit loop) instead of inferring it indirectly from
    # dist_to_target. robot_heading is an approximate yaw extracted from
    # getOrientation() for visualization -- good enough to see turning
    # behavior, not validated against the robot's exact local forward axis.
    'robot_x', 'robot_y', 'robot_heading',
    # eval-only ground truth -- raw e-puck proximity sensors (0-8 range unused
    # here; only relative magnitude matters). Not fed into navigation (only
    # the derived 'collided' boolean above is used for trial termination) --
    # this is the "distance to nearby obstacles, if available from the
    # simulator" ground truth for the reliability dataset.
    'ps0', 'ps1', 'ps2', 'ps3', 'ps4', 'ps5', 'ps6', 'ps7',
    # eval-only -- cumulative Euclidean distance traveled since spawn, for the
    # "path length required to reach the target" metric (paired with SPL).
    'path_length_m',
    # Relative-to-this-CSV paths to the saved perception-input images (see
    # IMAGE_SAMPLE_INTERVAL_S in config.py) -- empty string on rows between
    # samples. These are the post-corruption images actually seen by the
    # vision detectors, not clean ground truth.
    # The post-corruption frames' processed wall-detection signal -- what the
    # detectors actually computed wall_ahead/wall_right from, not just the
    # raw camera pixels. Front: the HSV wall-color mask (ColorWallDetector)
    # or Canny edge map (older vision.WallDetector). Right: the color mask
    # of the cropped bottom strip (color path) or that strip's grayscale
    # (older brightness-threshold path) -- either way, the same crop
    # detect_walls_status_right actually computes mean_right/wall_right from,
    # not the full right_image_path frame above it.
    'front_image_path', 'right_image_path', 'front_edge_image_path', 'right_edge_image_path',
    # Research-only ground truth: the SAME detectors run on the pre-corruption
    # frame, via a SEPARATE detector instance (own debounce/hold state) so
    # this never influences the real, corrupted-driven detector that actually
    # steers the robot. Turns every row into a direct "how much did corruption
    # change perception/decision" label, instead of only knowing whether the
    # whole trial eventually failed. Identical to 'clean' condition when
    # corruption_type == 'clean' (both pipelines see the same frame).
    'wall_ahead_clean', 'wall_left_clean', 'wall_front_right_clean', 'wall_right_clean',
    'left_density_clean', 'center_density_clean', 'right_density_clean', 'mean_right_clean',
    'target_visible_clean', 'target_direction_clean',
    'left_velocity_clean', 'right_velocity_clean',
    # Real wall-clock compute time (milliseconds) for the actual (corrupted-
    # driven) vision+decision pipeline this step -- NOT simulated time, and
    # NOT including the *_clean research-only computation above (a deployed
    # system wouldn't run that). For the eventual Runtime/FPS metric.
    'decision_latency_ms',
]


class TrialLogger:
    def __init__(self):
        log_dir = os.environ.get('MAZE_NAV_LOG_DIR', _DEFAULT_MANUAL_LOG_DIR)
        # 'manual-<timestamp>' for a standalone/interactive Webots run (no
        # MAZE_NAV_LOG_NAME -- i.e. not launched by eval/run_eval.py), styled
        # to match the eval sweep's own hyphen-separated trial_id naming
        # (e.g. train_maze_10-occlusion-sev3-seed0) instead of the previous,
        # unrelated-looking 'run_log_<timestamp>' scheme.
        log_name = os.environ.get(
            'MAZE_NAV_LOG_NAME',
            'manual-' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '.csv',
        )
        os.makedirs(log_dir, exist_ok=True)
        self.path = os.path.join(log_dir, log_name)

        # Sampled camera frames live in a subfolder named after this trial's
        # CSV, e.g. <log_dir>/images/manual-20260905_120000/ -- keeps images
        # colocated with (and identifiable from) the CSV that references them.
        trial_stem = os.path.splitext(log_name)[0]
        self.image_dir = os.path.join(log_dir, 'images', trial_stem)
        os.makedirs(self.image_dir, exist_ok=True)
        self._image_dir_rel = os.path.join('images', trial_stem)

        self._file = open(self.path, 'w', newline='')
        self._writer = csv.writer(self._file)
        self._writer.writerow(LOG_HEADER)

    def image_path_for(self, camera_name, sim_time_s):
        """Returns (absolute_path, path_relative_to_the_csv) for a sampled
        frame. Filename shows sim-time directly in seconds (matching the
        CSV's own sim_time_s column, not an unlabeled millisecond count that
        needs converting to compare against it) -- fixed-width zero-padded
        (up to 9999.999s, well past any real trial length) so filenames still
        sort correctly as plain strings."""
        filename = f"t{sim_time_s:08.3f}s_{camera_name}.png"
        return os.path.join(self.image_dir, filename), os.path.join(self._image_dir_rel, filename)

    def log_row(self, row):
        self._writer.writerow(row)
        self._file.flush()

    def close(self):
        self._file.close()
