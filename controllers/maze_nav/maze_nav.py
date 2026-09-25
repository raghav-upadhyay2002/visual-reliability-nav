"""Webots controller: vision-based maze navigation with eval logging.

Reads the front/left/right cameras each step, derives wall/target
detections (vision.py), turns those into wheel velocities (navigation.py),
and logs a CSV row per step (trial_logger.py). Trial termination is
supervisor/sensor-driven and never feeds back into navigation.
"""

import math
import os
import time

from controller import Supervisor
import cv2

from config import (
    TARGET_RADIUS, COLLISION_THRESHOLD, COLLISION_CLEARANCE_M, RIGHT_CAMERA_SPLIT_RATIO,
    WALL_AHEAD_CELL_FRACTION, RIGHT_WALL_CELL_FRACTION, FRONT_RIGHT_CELL_FRACTION,
    IMAGE_SAMPLE_INTERVAL_S, IMAGE_SAVE_SIZE,
)
from camera_utils import get_camera_bgr, frame_quality_metrics
from vision import detect_target, detect_walls_status_right, WallDetector
from vision_color import ColorWallDetector, detect_walls_status_right_color
from vision_color_relative import RelativeColorWallDetector, detect_walls_status_right_relative
from navigation import decide_velocities, new_nav_state
from reobserve import ReobserveGuard
from trial_logger import TrialLogger
from spawn import randomize_spawn
from world_meta import read_world_meta
from wall_geometry import collect_wall_boxes, nearest_wall_distance_m
from corruption import (
    apply_corruption, read_corruption_config, random_occlusion_origin, get_corruption_params,
    CORRUPTION_PARAM_COLUMNS,
)


def main():
    robot = Supervisor()
    timestep = int(robot.getBasicTimeStep())

    camera_front = robot.getDevice('camera')
    camera_front.enable(timestep)

    camera_left = robot.getDevice('camera_left')
    camera_left.enable(timestep)

    camera_right = robot.getDevice('camera_right')
    camera_right.enable(timestep)

    left_motor = robot.getDevice("left wheel motor")
    left_motor.setPosition(float("inf"))
    left_motor.setVelocity(0.0)

    right_motor = robot.getDevice("right wheel motor")
    right_motor.setPosition(float('inf'))
    right_motor.setVelocity(0.0)

    print('Camera resolution front:', camera_front.getWidth(), 'x', camera_front.getHeight())
    print('Camera resolution left:', camera_left.getWidth(), 'x', camera_left.getHeight())
    print('Camera resolution right:', camera_right.getWidth(), 'x', camera_right.getHeight())

    logger = TrialLogger()

    corruption_type, corruption_severity = read_corruption_config()
    print('Corruption condition:', corruption_type, 'severity:', corruption_severity)

    # Baseline 1 (fixed absolute thresholds) vs Baseline 2 (per-frame relative
    # saturation floor, see vision_color_relative.py) -- only meaningful when
    # color detection is active; worlds without a wall_color always fall back
    # to the edge-density detector regardless of this setting.
    detector_variant = os.environ.get('MAZE_NAV_DETECTOR', 'absolute')
    print('Detector variant:', detector_variant)

    reobserve_enabled = os.environ.get('MAZE_NAV_REOBSERVE') == '1'
    reobserve_guard = ReobserveGuard() if reobserve_enabled else None
    print('Stop-and-reobserve:', 'enabled' if reobserve_enabled else 'disabled')

    target_node = robot.getFromDef("TARGET_BALL")
    self_node = robot.getSelf()

    seed = os.environ.get('MAZE_NAV_SPAWN_SEED')
    occlusion_origin = random_occlusion_origin(seed)
    corruption_params = get_corruption_params(corruption_type, corruption_severity, occlusion_origin)
    spawned = randomize_spawn(self_node, target_node, seed=seed)
    if spawned is not None:
        start_xy, target_xy = spawned
    else:
        start_xy = tuple(self_node.getPosition()[:2])
        target_xy = tuple(target_node.getPosition()[:2])
    target_pos = target_xy

    ps_sensors = [robot.getDevice(f"ps{i}") for i in range(8)]
    for sensor in ps_sensors:
        sensor.enable(timestep)

    # Color detection needs the maze's wall_color from customData; worlds
    # without it fall back to the edge-density/brightness detectors.
    world_meta = read_world_meta(self_node)
    use_color_detection = 'wall_color' in world_meta

    def make_wall_detector():
        if not use_color_detection:
            return WallDetector()
        if detector_variant == 'relative':
            return RelativeColorWallDetector(world_meta['wall_color'])
        cell = world_meta.get('cell_size')
        return ColorWallDetector(
            world_meta['wall_color'],
            ahead_distance_m=WALL_AHEAD_CELL_FRACTION * cell if cell else None,
            front_right_distance_m=FRONT_RIGHT_CELL_FRACTION * cell if cell else None,
        )

    wall_detector = make_wall_detector()
    right_wall_hue = wall_detector.wall_hue if use_color_detection else None

    # Separate instance for the clean-frame reliability labels -- must not
    # share state with wall_detector, or its debounce would leak in.
    wall_detector_clean = make_wall_detector()

    def detect_right_walls(img_bgr_right):
        if not use_color_detection:
            return detect_walls_status_right(img_bgr_right, split_ratio=RIGHT_CAMERA_SPLIT_RATIO)
        if detector_variant == 'relative':
            return detect_walls_status_right_relative(
                img_bgr_right, right_wall_hue, split_ratio=RIGHT_CAMERA_SPLIT_RATIO
            )
        cell = world_meta.get('cell_size')
        return detect_walls_status_right_color(
            img_bgr_right, right_wall_hue, split_ratio=RIGHT_CAMERA_SPLIT_RATIO,
            right_distance_m=RIGHT_WALL_CELL_FRACTION * cell if cell else None,
        )

    # Ground-truth (eval-only) wall geometry for a calibrated distance signal,
    # independent of the proximity sensors' uncalibrated raw units.
    wall_boxes = collect_wall_boxes(robot)
    has_grid_meta = 'grid_size' in world_meta and 'cell_size' in world_meta

    nav_state = new_nav_state()
    path_length_m = 0.0
    prev_xy = start_xy
    next_image_time = 0.0
    prev_left_density = prev_center_density = prev_right_density = prev_mean_right = None

    # Optional exact simulated-time cap, independent of the eval driver's
    # external wall-clock kill (whose real-time ratio to sim time varies run
    # to run under --mode=fast). Unset by default -- existing behavior
    # (run until success/collision/external kill) is unchanged.
    sim_timeout_s = float(os.environ.get('MAZE_NAV_SIM_TIMEOUT_S', '0')) or None

    while robot.step(timestep) != -1:
        robot_xy = self_node.getPosition()[:2]
        robot_orientation = self_node.getOrientation()
        robot_heading = math.atan2(robot_orientation[3], robot_orientation[0])

        dist_to_target = math.dist(robot_xy, target_pos[:2])
        ps_values = [s.getValue() for s in ps_sensors]
        dist_to_nearest_wall_m = (
            nearest_wall_distance_m(robot_xy, wall_boxes, world_meta['grid_size'], world_meta['cell_size'])
            if has_grid_meta else ''
        )
        # Collision = ground-truth wall clearance, not the infrared sensors
        # (those stay in the log, but decorative props and wall color moved
        # them). Worlds without grid metadata fall back to the sensors.
        if has_grid_meta:
            collided = dist_to_nearest_wall_m < COLLISION_CLEARANCE_M
        else:
            collided = any(v > COLLISION_THRESHOLD for v in ps_values)

        path_length_m += math.dist(prev_xy, robot_xy)
        prev_xy = robot_xy

        print("ps values:", [round(v, 1) for v in ps_values], "collided:", collided)

        # Success = target reached WITHOUT a collision, within the time cap; a
        # collision on the same step as reaching the target is a collision.
        outcome = "collided" if collided else \
                  "success" if dist_to_target < TARGET_RADIUS else \
                  "timeout" if sim_timeout_s is not None and robot.getTime() >= sim_timeout_s else None

        # Captured before corruption, so '*_clean' logging compares against
        # the exact frame the real pipeline saw.
        img_bgr_front_clean = get_camera_bgr(camera_front)
        img_bgr_right_clean = get_camera_bgr(camera_right)

        # Timed block = the real deployed pipeline only, excluding the
        # research-only '*_clean' computation below.
        _decision_start = time.perf_counter()

        img_bgr_front = apply_corruption(img_bgr_front_clean, corruption_type, corruption_severity, occlusion_origin)
        img_bgr_left = apply_corruption(get_camera_bgr(camera_left), corruption_type, corruption_severity, occlusion_origin)
        img_bgr_right = apply_corruption(img_bgr_right_clean, corruption_type, corruption_severity, occlusion_origin)

        wall_status = wall_detector.update(img_bgr_front)
        wall_status_right = detect_right_walls(img_bgr_right)

        print("vision-> wall_ahead:", wall_status['wall_ahead'],
              "wall_left:", wall_status['wall_left'],
              "wall_front_right:", wall_status['wall_front_right'],
              "| densities L/C/R:", round(wall_status['left_density'], 4),
              round(wall_status['center_density'], 4),
              round(wall_status['right_density'], 4))

        target_visible, target_direction, target_pixel_count, mask = detect_target(img_bgr_front)

        left_velocity, right_velocity = decide_velocities(
            wall_status, wall_status_right, target_visible, target_direction, nav_state
        )
        if reobserve_guard is not None:
            left_velocity, right_velocity, reobserve_active = reobserve_guard.step(
                wall_status_right['mean_right'], wall_status['center_density'],
                left_velocity, right_velocity,
            )
        else:
            reobserve_active = False
        decision_latency_ms = (time.perf_counter() - _decision_start) * 1000.0

        left_motor.setVelocity(left_velocity)
        right_motor.setVelocity(right_velocity)

        # Temporal instability of the actuated signal -- '' on the very
        # first step, when there's no prior frame to compare against.
        left_density_delta = '' if prev_left_density is None else wall_status['left_density'] - prev_left_density
        center_density_delta = '' if prev_center_density is None else wall_status['center_density'] - prev_center_density
        right_density_delta = '' if prev_right_density is None else wall_status['right_density'] - prev_right_density
        mean_right_delta = '' if prev_mean_right is None else wall_status_right['mean_right'] - prev_mean_right
        prev_left_density = wall_status['left_density']
        prev_center_density = wall_status['center_density']
        prev_right_density = wall_status['right_density']
        prev_mean_right = wall_status_right['mean_right']

        # Generic, detector-independent image-quality signals -- eval/research
        # only, kept outside the timed decision block above like the other
        # '*_clean' computations below.
        frame_sharpness, frame_brightness_mean, frame_brightness_std, frame_saturation_mean = \
            frame_quality_metrics(img_bgr_front)

        # Same detectors on the pre-corruption frame, never actuated --
        # labels how much corruption changed the decision at this frame.
        wall_status_clean = wall_detector_clean.update(img_bgr_front_clean)
        wall_status_right_clean = detect_right_walls(img_bgr_right_clean)
        target_visible_clean, target_direction_clean, target_pixel_count_clean, _ = detect_target(img_bgr_front_clean)
        left_velocity_clean, right_velocity_clean = decide_velocities(
            wall_status_clean, wall_status_right_clean, target_visible_clean, target_direction_clean
        )
        frame_sharpness_clean, frame_brightness_mean_clean, frame_brightness_std_clean, frame_saturation_mean_clean = \
            frame_quality_metrics(img_bgr_front_clean)

        # Periodically save the frames perception actually saw (post-corruption).
        sim_time_now = robot.getTime()
        front_image_path = ''
        right_image_path = ''
        front_edge_image_path = ''
        right_edge_image_path = ''
        if sim_time_now >= next_image_time:
            next_image_time = sim_time_now + IMAGE_SAMPLE_INTERVAL_S
            front_abs, front_image_path = logger.image_path_for('front', sim_time_now)
            right_abs, right_image_path = logger.image_path_for('right', sim_time_now)
            front_edge_abs, front_edge_image_path = logger.image_path_for('front_edge', sim_time_now)
            right_edge_abs, right_edge_image_path = logger.image_path_for('right_edge', sim_time_now)
            cv2.imwrite(front_abs, cv2.resize(img_bgr_front, IMAGE_SAVE_SIZE))
            cv2.imwrite(right_abs, cv2.resize(img_bgr_right, IMAGE_SAVE_SIZE))
            cv2.imwrite(front_edge_abs, cv2.resize(wall_status['edges'], IMAGE_SAVE_SIZE))
            cv2.imwrite(right_edge_abs, cv2.resize(wall_status_right['edges'], IMAGE_SAVE_SIZE))

        def r(x, ndigits):
            """round() that passes '' (missing-value marker) straight through."""
            return x if x == '' else round(x, ndigits)

        logger.log_row([
            round(robot.getTime(), 3),
            wall_status['wall_ahead'], wall_status['wall_left'], wall_status['wall_front_right'],
            wall_status_right['wall_right'],
            round(wall_status['left_density'], 5), round(wall_status['center_density'], 5),
            round(wall_status['right_density'], 5), round(wall_status_right['mean_right'], 3),
            r(left_density_delta, 5), r(center_density_delta, 5), r(right_density_delta, 5), r(mean_right_delta, 3),
            target_visible, target_direction, target_pixel_count,
            left_velocity, right_velocity,
            round(frame_sharpness, 2), round(frame_brightness_mean, 2),
            round(frame_brightness_std, 2), round(frame_saturation_mean, 2),
            round(dist_to_target, 4), collided, outcome or '',
            round(start_xy[0], 4), round(start_xy[1], 4),
            round(target_xy[0], 4), round(target_xy[1], 4),
            corruption_type, corruption_severity,
            *[corruption_params[col] for col in CORRUPTION_PARAM_COLUMNS],
            round(robot_xy[0], 4), round(robot_xy[1], 4), round(robot_heading, 4),
            *[round(v, 1) for v in ps_values],
            r(dist_to_nearest_wall_m, 4),
            round(path_length_m, 4),
            front_image_path, right_image_path, front_edge_image_path, right_edge_image_path,
            wall_status_clean['wall_ahead'], wall_status_clean['wall_left'], wall_status_clean['wall_front_right'],
            wall_status_right_clean['wall_right'],
            round(wall_status_clean['left_density'], 5), round(wall_status_clean['center_density'], 5),
            round(wall_status_clean['right_density'], 5), round(wall_status_right_clean['mean_right'], 3),
            target_visible_clean, target_direction_clean, target_pixel_count_clean,
            left_velocity_clean, right_velocity_clean,
            round(frame_sharpness_clean, 2), round(frame_brightness_mean_clean, 2),
            round(frame_brightness_std_clean, 2), round(frame_saturation_mean_clean, 2),
            round(decision_latency_ms, 4),
            reobserve_active,
            r(wall_status_right.get('contact_row_right', ''), 4), r(wall_status_right.get('coverage_right', ''), 3),
            r(wall_status.get('contact_row', ''), 4),
        ])

        cv2.imshow("Edges", wall_status['edges'])
        cv2.imshow("Right Edges", wall_status_right['edges'])

        if target_visible:
            print('Target detected! Direction:', target_direction)
            cv2.imshow("Target Mask", mask)

        cv2.imshow("Robot Camera Feed", cv2.resize(img_bgr_front, (300, 300)))
        cv2.imshow("Right Camera", cv2.resize(wall_status_right['img_bottom_right'], (300, 300)))

        cv2.waitKey(1)

        print("vision-right-> wall_right:", wall_status_right['wall_right'],
              "mean:", round(wall_status_right['mean_right'], 4))

        if outcome:
            print(f"Trial ended: {outcome} (t={round(robot.getTime(), 3)}s)")
            left_motor.setVelocity(0.0)
            right_motor.setVelocity(0.0)
            # Only quit Webots when the eval driver asks for it -- during
            # interactive debugging, leave the scene open to inspect.
            if os.environ.get('MAZE_NAV_AUTO_QUIT') == '1':
                robot.simulationQuit(0)
            break

    cv2.destroyAllWindows()
    logger.close()


if __name__ == '__main__':
    main()
