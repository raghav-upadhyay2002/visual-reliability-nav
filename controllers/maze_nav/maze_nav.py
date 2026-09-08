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
    TARGET_RADIUS, COLLISION_THRESHOLD, RIGHT_CAMERA_SPLIT_RATIO,
    IMAGE_SAMPLE_INTERVAL_S, IMAGE_SAVE_SIZE,
)
from camera_utils import get_camera_bgr
from vision import detect_target, detect_walls_status_right, WallDetector
from vision_color import ColorWallDetector, detect_walls_status_right_color
from navigation import decide_velocities
from trial_logger import TrialLogger
from spawn import randomize_spawn
from world_meta import read_world_meta
from corruption import apply_corruption, read_corruption_config, random_occlusion_origin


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

    target_node = robot.getFromDef("TARGET_BALL")
    self_node = robot.getSelf()

    seed = os.environ.get('MAZE_NAV_SPAWN_SEED')
    occlusion_origin = random_occlusion_origin(seed)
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
    if use_color_detection:
        wall_detector = ColorWallDetector(world_meta['wall_color'])
        right_wall_hue = wall_detector.wall_hue
    else:
        wall_detector = WallDetector()

    # Separate instance for the clean-frame reliability labels -- must not
    # share state with wall_detector, or its debounce would leak in.
    wall_detector_clean = ColorWallDetector(world_meta['wall_color']) if use_color_detection else WallDetector()

    path_length_m = 0.0
    prev_xy = start_xy
    next_image_time = 0.0

    while robot.step(timestep) != -1:
        robot_xy = self_node.getPosition()[:2]
        robot_orientation = self_node.getOrientation()
        robot_heading = math.atan2(robot_orientation[3], robot_orientation[0])

        dist_to_target = math.dist(robot_xy, target_pos[:2])
        ps_values = [s.getValue() for s in ps_sensors]
        collided = any(v > COLLISION_THRESHOLD for v in ps_values)

        path_length_m += math.dist(prev_xy, robot_xy)
        prev_xy = robot_xy

        print("ps values:", [round(v, 1) for v in ps_values], "collided:", collided)

        outcome = "success" if dist_to_target < TARGET_RADIUS else \
                  "collided" if collided else None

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
        if use_color_detection:
            wall_status_right = detect_walls_status_right_color(
                img_bgr_right, right_wall_hue, split_ratio=RIGHT_CAMERA_SPLIT_RATIO
            )
        else:
            wall_status_right = detect_walls_status_right(img_bgr_right, split_ratio=RIGHT_CAMERA_SPLIT_RATIO)

        print("vision-> wall_ahead:", wall_status['wall_ahead'],
              "wall_left:", wall_status['wall_left'],
              "wall_front_right:", wall_status['wall_front_right'],
              "| densities L/C/R:", round(wall_status['left_density'], 4),
              round(wall_status['center_density'], 4),
              round(wall_status['right_density'], 4))

        target_visible, target_direction, mask = detect_target(img_bgr_front)

        left_velocity, right_velocity = decide_velocities(
            wall_status, wall_status_right, target_visible, target_direction
        )
        decision_latency_ms = (time.perf_counter() - _decision_start) * 1000.0

        left_motor.setVelocity(left_velocity)
        right_motor.setVelocity(right_velocity)

        # Same detectors on the pre-corruption frame, never actuated --
        # labels how much corruption changed the decision at this frame.
        wall_status_clean = wall_detector_clean.update(img_bgr_front_clean)
        if use_color_detection:
            wall_status_right_clean = detect_walls_status_right_color(
                img_bgr_right_clean, right_wall_hue, split_ratio=RIGHT_CAMERA_SPLIT_RATIO
            )
        else:
            wall_status_right_clean = detect_walls_status_right(img_bgr_right_clean, split_ratio=RIGHT_CAMERA_SPLIT_RATIO)
        target_visible_clean, target_direction_clean, _ = detect_target(img_bgr_front_clean)
        left_velocity_clean, right_velocity_clean = decide_velocities(
            wall_status_clean, wall_status_right_clean, target_visible_clean, target_direction_clean
        )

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

        logger.log_row([
            round(robot.getTime(), 3),
            wall_status['wall_ahead'], wall_status['wall_left'], wall_status['wall_front_right'],
            wall_status_right['wall_right'],
            round(wall_status['left_density'], 5), round(wall_status['center_density'], 5),
            round(wall_status['right_density'], 5), round(wall_status_right['mean_right'], 3),
            target_visible, target_direction,
            left_velocity, right_velocity,
            round(dist_to_target, 4), collided, outcome or '',
            round(start_xy[0], 4), round(start_xy[1], 4),
            round(target_xy[0], 4), round(target_xy[1], 4),
            corruption_type, corruption_severity,
            round(robot_xy[0], 4), round(robot_xy[1], 4), round(robot_heading, 4),
            *[round(v, 1) for v in ps_values],
            round(path_length_m, 4),
            front_image_path, right_image_path, front_edge_image_path, right_edge_image_path,
            wall_status_clean['wall_ahead'], wall_status_clean['wall_left'], wall_status_clean['wall_front_right'],
            wall_status_right_clean['wall_right'],
            round(wall_status_clean['left_density'], 5), round(wall_status_clean['center_density'], 5),
            round(wall_status_clean['right_density'], 5), round(wall_status_right_clean['mean_right'], 3),
            target_visible_clean, target_direction_clean,
            left_velocity_clean, right_velocity_clean,
            round(decision_latency_ms, 4),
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
