"""Per-trial CSV logging.

Log location is configurable via env vars so batch runs can redirect
output without editing this file.
"""

import csv
import datetime
import os

_CONTROLLER_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_MANUAL_LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(_CONTROLLER_DIR)), 'manual_runs')

LOG_HEADER = [
    'sim_time_s',
    'wall_ahead', 'wall_left', 'wall_front_right', 'wall_right',
    'left_density', 'center_density', 'right_density', 'mean_right',  # meaning depends on active detector
    'target_visible', 'target_direction',
    'left_velocity', 'right_velocity',
    # eval-only ground truth (supervisor/proximity sensors), never fed into navigation
    'dist_to_target', 'collided', 'outcome',
    'start_x', 'start_y', 'target_x', 'target_y',
    'corruption_type', 'corruption_severity',
    'robot_x', 'robot_y', 'robot_heading',
    'ps0', 'ps1', 'ps2', 'ps3', 'ps4', 'ps5', 'ps6', 'ps7',
    'path_length_m',
    'front_image_path', 'right_image_path', 'front_edge_image_path', 'right_edge_image_path',
    # same detectors run on the pre-corruption frame, for reliability labeling
    'wall_ahead_clean', 'wall_left_clean', 'wall_front_right_clean', 'wall_right_clean',
    'left_density_clean', 'center_density_clean', 'right_density_clean', 'mean_right_clean',
    'target_visible_clean', 'target_direction_clean',
    'left_velocity_clean', 'right_velocity_clean',
    'decision_latency_ms',
]


class TrialLogger:
    def __init__(self):
        log_dir = os.environ.get('MAZE_NAV_LOG_DIR', _DEFAULT_MANUAL_LOG_DIR)
        log_name = os.environ.get(
            'MAZE_NAV_LOG_NAME',
            'manual-' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '.csv',
        )
        os.makedirs(log_dir, exist_ok=True)
        self.path = os.path.join(log_dir, log_name)

        # Sampled frames live alongside the CSV, in images/<same-stem>/
        trial_stem = os.path.splitext(log_name)[0]
        self.image_dir = os.path.join(log_dir, 'images', trial_stem)
        os.makedirs(self.image_dir, exist_ok=True)
        self._image_dir_rel = os.path.join('images', trial_stem)

        self._file = open(self.path, 'w', newline='')
        self._writer = csv.writer(self._file)
        self._writer.writerow(LOG_HEADER)

    def image_path_for(self, camera_name, sim_time_s):
        """(absolute_path, path_relative_to_csv) for a sampled frame."""
        filename = f"t{sim_time_s:08.3f}s_{camera_name}.png"
        return os.path.join(self.image_dir, filename), os.path.join(self._image_dir_rel, filename)

    def log_row(self, row):
        self._writer.writerow(row)
        self._file.flush()

    def close(self):
        self._file.close()
