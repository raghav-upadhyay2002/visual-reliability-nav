"""Per-trial CSV logging.

Log location is configurable via env vars so batch runs (e.g. sweeping
corruption severities) can redirect output without editing this file.
"""

import csv
import datetime
import os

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
    'front_image_path', 'right_image_path',
]


class TrialLogger:
    def __init__(self):
        log_dir = os.environ.get('MAZE_NAV_LOG_DIR', os.path.dirname(os.path.abspath(__file__)))
        log_name = os.environ.get(
            'MAZE_NAV_LOG_NAME',
            'run_log_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '.csv',
        )
        self.path = os.path.join(log_dir, log_name)

        # Sampled camera frames live in a subfolder named after this trial's
        # CSV, e.g. <log_dir>/images/run_log_20260905_120000/ -- keeps images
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
        frame. Filenames are millisecond-timestamp based -- sortable and
        unique for any IMAGE_SAMPLE_INTERVAL_S that doesn't sub-step the
        control loop."""
        filename = f"t{round(sim_time_s * 1000):08d}_{camera_name}.png"
        return os.path.join(self.image_dir, filename), os.path.join(self._image_dir_rel, filename)

    def log_row(self, row):
        self._writer.writerow(row)
        self._file.flush()

    def close(self):
        self._file.close()
