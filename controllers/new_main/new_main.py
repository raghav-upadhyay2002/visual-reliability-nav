import cv2
import numpy as np
from controller import Supervisor
import csv
import os
import datetime
import math


def read_world_meta(self_node):
    """Parse the E-puck's customData ("key=value;key=value;...") into a dict."""
    custom_data = self_node.getField('customData')
    raw = custom_data.getSFString() if custom_data else ''
    meta = {}
    for kv in raw.split(';'):
        if '=' not in kv:
            continue
        key, value = kv.split('=', 1)
        if ',' in value:
            meta[key] = tuple(float(x) for x in value.split(','))
        else:
            try:
                meta[key] = int(value)
            except ValueError:
                try:
                    meta[key] = float(value)
                except ValueError:
                    meta[key] = value
    return meta


def collect_wall_boxes(robot):
    """(x, y, half_size_x, half_size_y, angle) for every interior Wall node."""
    boxes = []
    root_children = robot.getRoot().getField('children')
    for i in range(root_children.getCount()):
        node = root_children.getMFNode(i)
        if node.getTypeName() != 'Solid':
            continue
        inner = node.getField('children')
        if inner is None:
            continue
        for j in range(inner.getCount()):
            child = inner.getMFNode(j)
            if child.getTypeName() != 'Wall':
                continue
            tx, ty, _ = child.getField('translation').getSFVec3f()
            sx, sy, _ = child.getField('size').getSFVec3f()
            _ax, _ay, az, angle = child.getField('rotation').getSFRotation()
            boxes.append((tx, ty, sx / 2, sy / 2, angle if az >= 0 else -angle))
    return boxes


def nearest_wall_distance_m(robot_xy, wall_boxes, grid_size, cell_size):
    """Distance (m) from robot_xy to the nearest wall surface or arena boundary."""
    x, y = robot_xy
    arena_size = grid_size * cell_size
    # arena spans [-arena_size, 0] on both axes
    min_dist = min(x - (-arena_size), 0 - x, y - (-arena_size), 0 - y)
    for wx, wy, hx, hy, angle in wall_boxes:
        ox, oy = x - wx, y - wy
        cos_a, sin_a = math.cos(-angle), math.sin(-angle)
        lx = ox * cos_a - oy * sin_a
        ly = ox * sin_a + oy * cos_a
        dx = max(abs(lx) - hx, 0.0)
        dy = max(abs(ly) - hy, 0.0)
        min_dist = min(min_dist, math.hypot(dx, dy))
    return max(min_dist, 0.0)


# Initialize the robot (Supervisor so it can read its own true position and the wall geometry)
robot = Supervisor()
TIME_STEP = 64  # Time step in milliseconds
MAX_SPEED = 6.28  # Maximum speed for the motors

#setup motors
left_motor = robot.getDevice('left wheel motor')
right_motor = robot.getDevice('right wheel motor')
left_motor.setPosition(float('inf'))  # Set the motors to velocity control mode
right_motor.setPosition(float('inf'))
left_motor.setVelocity(0.0)  # Initialize the motors with zero velocity
right_motor.setVelocity(0.0)


# Initialize the camera
camera = robot.getDevice('camera')
camera.enable(TIME_STEP)  # Enable the camera with the specified time step
width = camera.getWidth()  # Get the width of the camera image
height = camera.getHeight()  # Get the height of the camera image


# Ground-truth collision check from world metadata: logged only, never used to set wheel speeds
COLLISION_CLEARANCE_M = 0.04  # same as maze_nav/config.py; e-puck radius is ~0.037 m
self_node = robot.getSelf()
world_meta = read_world_meta(self_node)
wall_boxes = collect_wall_boxes(robot)
grid_size = world_meta['grid_size']
cell_size = world_meta['cell_size']
arena_size = grid_size * cell_size  # arena spans [-arena_size, 0] on both axes


# Top-down maze map (display/logging only)
MAP_PX = 400


def world_to_px(x, y):
    return (int((x + arena_size) / arena_size * MAP_PX), int(-y / arena_size * MAP_PX))


map_background = np.full((MAP_PX, MAP_PX, 3), 255, dtype=np.uint8)
cv2.rectangle(map_background, (0, 0), (MAP_PX - 1, MAP_PX - 1), (80, 80, 80), 3)
for wx, wy, hx, hy, wall_angle in wall_boxes:
    cos_a, sin_a = math.cos(wall_angle), math.sin(wall_angle)
    corners = [
        world_to_px(wx + lx * cos_a - ly * sin_a, wy + lx * sin_a + ly * cos_a)
        for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))
    ]
    cv2.fillPoly(map_background, [np.array(corners, dtype=np.int32)], (80, 80, 80))

trail_px = []
collision_px = []
map_img = map_background.copy()
path_length_m = 0.0
prev_xy = None


# Set up logging: one CSV per run, with BGR/grayscale frames saved alongside it
_CONTROLLER_DIR = os.path.dirname(os.path.abspath(__file__))
log_dir = os.path.join(_CONTROLLER_DIR, 'logs', datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
image_dir = os.path.join(log_dir, 'images')
os.makedirs(image_dir, exist_ok=True)

log_file = open(os.path.join(log_dir, 'flow_log.csv'), 'w', newline='')
log_writer = csv.writer(log_file)
log_writer.writerow([
    'sim_time_s', 'sum_left_flow', 'sum_right_flow', 'left_speed', 'right_speed',
    'dist_to_nearest_wall_m', 'collided',
    'robot_x', 'robot_y', 'robot_heading', 'grid_row', 'grid_col', 'path_length_m',
    'bgr_image_path', 'gray_image_path',
])


# Variables to store previous frame
prev_gray = None



# Main control loop
while robot.step(TIME_STEP) != -1:

    # capture current camera image
    img_data = camera.getImage()
    if not img_data:
        continue

    #convert image data to bgr format
    img = np.frombuffer(img_data, dtype=np.uint8).reshape((height, width, 4))  # Reshape the image data to (height, width, 4)
    img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    cv2.imshow('Camera View', img_bgr)  # Display the camera view in a window
    curr_gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)  # Convert the current frame to grayscale

    # save this frame's BGR and grayscale images, named by sim time
    sim_time_s = robot.getTime()
    bgr_filename = f"t{sim_time_s:08.3f}s_bgr.png"
    gray_filename = f"t{sim_time_s:08.3f}s_gray.png"
    cv2.imwrite(os.path.join(image_dir, bgr_filename), img_bgr)
    cv2.imwrite(os.path.join(image_dir, gray_filename), curr_gray)
    bgr_image_path = os.path.join('images', bgr_filename)
    gray_image_path = os.path.join('images', gray_filename)

    # collision check (logged only, does not affect the wheels)
    robot_xy = self_node.getPosition()[:2]
    dist_to_nearest_wall_m = nearest_wall_distance_m(robot_xy, wall_boxes, grid_size, cell_size)
    collided = dist_to_nearest_wall_m < COLLISION_CLEARANCE_M

    # pose tracking (logged/displayed only, does not affect the wheels)
    robot_x, robot_y = robot_xy
    orientation = self_node.getOrientation()
    robot_heading = math.atan2(orientation[3], orientation[0])
    grid_col = min(max(int(-robot_x // cell_size), 0), grid_size - 1)
    grid_row = min(max(int((robot_y + arena_size) // cell_size), 0), grid_size - 1)
    if prev_xy is not None:
        path_length_m += math.dist(prev_xy, robot_xy)
    prev_xy = robot_xy
    pose_cols = [
        f"{robot_x:.4f}", f"{robot_y:.4f}", f"{robot_heading:.4f}",
        grid_row, grid_col, f"{path_length_m:.4f}",
    ]

    # draw the live top-down map: walls, path so far, wall hits, robot + heading
    robot_px = world_to_px(robot_x, robot_y)
    trail_px.append(robot_px)
    if collided:
        collision_px.append(robot_px)
    map_img = map_background.copy()
    if len(trail_px) > 1:
        cv2.polylines(map_img, [np.array(trail_px, dtype=np.int32)], False, (255, 0, 0), 2)
    for p in collision_px:
        cv2.circle(map_img, p, 3, (0, 0, 255), -1)
    cv2.circle(map_img, robot_px, 7, (0, 0, 255) if collided else (0, 170, 0), -1)
    heading_tip = (int(robot_px[0] + 14 * math.cos(robot_heading)),
                   int(robot_px[1] - 14 * math.sin(robot_heading)))
    cv2.line(map_img, robot_px, heading_tip, (0, 0, 0), 2)
    cv2.imshow('Maze Map', map_img)
    cv2.waitKey(1)  # refreshes both the camera and map windows


    #intialize the first frame and move forward
    if prev_gray is None:
        prev_gray = curr_gray
        left_motor.setVelocity(MAX_SPEED*0.5)  # Move forward at maximum speed
        right_motor.setVelocity(MAX_SPEED*0.5)
        log_writer.writerow([
            f"{sim_time_s:.3f}", '', '', f"{MAX_SPEED*0.5:.4f}", f"{MAX_SPEED*0.5:.4f}",
            f"{dist_to_nearest_wall_m:.4f}", collided,
            *pose_cols,
            bgr_image_path, gray_image_path,
        ])
        log_file.flush()
        continue


    # compute dense optical flow using Farneback method
    flow = cv2.calcOpticalFlowFarneback(
        prev_gray, curr_gray, 
        None, pyr_scale=0.5,
          levels=3,winsize=15,
            iterations=3, poly_n=5, 
            poly_sigma=1.2, flags=0
    )


    #calculate the magnitude and angle of the flow vectors
    magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])

    mid_x= width // 2  # Calculate the middle x-coordinate of the image
    left_flow = magnitude[:, :mid_x]  # Get the flow vectors for the left
    right_flow = magnitude[:, mid_x:]  # Get the flow vectors for the right


    #sum up the total motion detected on each side
    sum_left_flow = np.sum(left_flow)  # Sum of flow magnitudes on the left side
    sum_right_flow = np.sum(right_flow)  # Sum of flow magnitudes on the right

    #print the flow values for debugging
    print(f"Left Flow: {sum_left_flow}, Right Flow: {sum_right_flow}, Collided: {collided}")

    #obstacela voidance decision logic (flow balancing)
    FLOW_THRESHOLD = 1000  # Threshold for flow magnitude to consider as an obstacle


    #default : drive straight
    left_speed = MAX_SPEED * 0.6
    right_speed = MAX_SPEED * 0.6

    #check if an obstacel is close on either side

    if sum_left_flow > FLOW_THRESHOLD and sum_right_flow > FLOW_THRESHOLD:
        if sum_left_flow > sum_right_flow:
            # Obstacle on the left, turn right
            left_speed = MAX_SPEED * 0.6
            right_speed = - MAX_SPEED * 0.3
        else:
            # Obstacle on the right, turn left
            left_speed = MAX_SPEED * 0.3
            right_speed = - MAX_SPEED * 0.6

    # apply speeds to e-puck motors
    left_motor.setVelocity(left_speed)
    right_motor.setVelocity(right_speed)

    # log this step's flow signals, motor speeds, and saved frame paths
    log_writer.writerow([
        f"{sim_time_s:.3f}", f"{sum_left_flow:.4f}", f"{sum_right_flow:.4f}",
        f"{left_speed:.4f}", f"{right_speed:.4f}",
        f"{dist_to_nearest_wall_m:.4f}", collided,
        *pose_cols,
        bgr_image_path, gray_image_path,
    ])
    log_file.flush()


    #update previous frame for enxt loop iteration
    prev_gray = curr_gray

log_file.close()
cv2.imwrite(os.path.join(log_dir, 'trajectory.png'), map_img)
