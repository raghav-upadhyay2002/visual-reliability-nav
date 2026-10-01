from controller import Supervisor
import numpy as np
import random
import os
import cv2
import torch 
import torch.nn as nn
from torchvision.models.segmentation import lraspp_mobilenet_v3_large
from torchvision.models import MobileNet_V3_Large_Weights
from torchvision.models.segmentation import lraspp_mobilenet_v3_large
import time
from camera_scan import camera_scan, draw_scan

robot = Supervisor()
TIME_STEP = 64

camera = robot.getDevice('camera')
camera.enable(TIME_STEP)
width = camera.getWidth()
height = camera.getHeight()
print('camera width:', width, ' height:', height)



depth_sensor = robot.getDevice('depth_front')
HAS_DEPTH = depth_sensor is not None
if HAS_DEPTH:
    depth_sensor.enable(TIME_STEP)
    max_range = depth_sensor.getMaxRange()
    print('depth size:', depth_sensor.getWidth(), 'x', depth_sensor.getHeight(),
          ' max range:', max_range, 'm')
else:
    print('no depth sensor in this world: camera only')

MAX_SPEED= 6.0
left_motor= robot.getDevice('left wheel motor')
right_motor= robot.getDevice("right wheel motor")
left_motor.setPosition(float('inf'))
right_motor.setPosition(float('inf'))

CAM_HEIGHT= 0.0279
CAM_PITCH= 0.3
FLOOR, WALL, IGNORE= 0,1, 255


f= (width/2)/np.tan(camera.getFov()/2)
rows= np.arange(height)+0.5 - height/2
down= np.sin(CAM_PITCH) + np.cos(CAM_PITCH)*rows/f
floor_depth= np.where(down>0, CAM_HEIGHT/down, np.inf)


FORWARD_SPEED = 0.5 * MAX_SPEED
TURN_SPEED = 0.3 * MAX_SPEED
WALL_TOO_CLOSE = 0.08
VISION_TOO_CLOSE = 0.09
turn_steps_left = 0
turn_direction = 1



SAVE_EVERY = 8
# Batch runs set these from outside (defaults keep the interactive behaviour):
#   LEARN_MAX_PAIRS  how many pairs to save (0 = save none)
#   LEARN_BATCH      '1' hides the OpenCV windows and quits Webots once MAX_PAIRS are saved
MAX_PAIRS = int(os.environ.get('LEARN_MAX_PAIRS', '0'))
BATCH = os.environ.get('LEARN_BATCH') == '1'
#   LEARN_STEER      'depth' steers by the depth sensor instead of the camera, for collecting pairs in
#                    worlds where the network can't be trusted yet (ignored if the world has no depth sensor)
STEER_WITH_DEPTH = os.environ.get('LEARN_STEER') == 'depth' and HAS_DEPTH
if STEER_WITH_DEPTH:
    print('steering by the depth sensor (LEARN_STEER=depth)')


def show(name, image):
    if not BATCH:
        cv2.imshow(name, image)


world_name = os.path.splitext(os.path.basename(robot.getWorldPath()))[0]
data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'learn_data', world_name)
if HAS_DEPTH:
    os.makedirs(os.path.join(data_dir, 'rgb'), exist_ok=True)
    os.makedirs(os.path.join(data_dir, 'label'), exist_ok=True)
    print('saving pairs to:', os.path.abspath(data_dir))
step = 0
pairs_saved = 0
nearest_wall = float('inf')   # depth distance of the previous step; only read when STEER_WITH_DEPTH

model = lraspp_mobilenet_v3_large(weights=None, weights_backbone=None, num_classes=2)
model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'learn_data', 'floor_wall_mobilenet.pt')
model.load_state_dict(torch.load(model_path))
model.eval()
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
NET_SIZE = (128, 96)
print('network loaded from', os.path.abspath(model_path))



while robot.step(TIME_STEP) != -1:
    step += 1

    # 1. camera picture
    raw = camera.getImage()
    img = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 4))
    img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    show('camera', img_bgr)

    # 2. network guess: floor or wall for every pixel (camera only)
    small = cv2.resize(img_bgr, NET_SIZE, interpolation=cv2.INTER_AREA)
    small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    x = torch.tensor(small, dtype=torch.float32).permute(2, 0, 1)[None] / 255.0
    t0 = time.perf_counter()
    with torch.no_grad():
        guess_small = model((x - MEAN) / STD)['out'].argmax(dim=1)[0].numpy().astype(np.uint8)
    net_ms = 1000 * (time.perf_counter() - t0)
    guess = cv2.resize(guess_small, (width, height), interpolation=cv2.INTER_NEAREST)

    net_colors = np.zeros((height, width, 3), dtype=np.uint8)
    net_colors[guess == FLOOR] = (0, 200, 0)
    net_colors[guess == WALL] = (0, 0, 220)
    show('network guess', cv2.addWeighted(img_bgr, 0.5, net_colors, 0.5, 0))

    # 3. how far is the wall straight ahead (camera only)
    middle_guess = guess[:, width // 3 : 2 * width // 3]
    row_numbers = np.arange(height)[:, None]
    wall_rows = np.where(middle_guess == WALL, row_numbers, -1)
    lowest_wall_row = wall_rows.max(axis=0)
    has_wall = lowest_wall_row >= 0
    column_dist = np.full(lowest_wall_row.shape, np.inf)
    column_dist[has_wall] = floor_depth[lowest_wall_row[has_wall]]
    vision_wall = np.percentile(column_dist, 10, method='lower')

    scan_angle, scan_dist, scan_hit = camera_scan(guess, CAM_HEIGHT, CAM_PITCH, camera.getFov())
    show('camera scan', draw_scan(scan_angle, scan_dist, scan_hit))

    # 4. steering (camera only, unless LEARN_STEER=depth)
    too_close = nearest_wall < WALL_TOO_CLOSE if STEER_WITH_DEPTH else vision_wall < VISION_TOO_CLOSE
    if turn_steps_left == 0 and (too_close or random.random() < 0.02):
        turn_direction = random.choice([1, -1])
        turn_steps_left = random.randint(5, 25)

    if turn_steps_left > 0:
        left_motor.setVelocity(-turn_direction * TURN_SPEED)
        right_motor.setVelocity(turn_direction * TURN_SPEED)
        turn_steps_left -= 1
    else:
        left_motor.setVelocity(FORWARD_SPEED)
        right_motor.setVelocity(FORWARD_SPEED)

    # 5. checking against depth (only in worlds that have the depth sensor)
    if HAS_DEPTH:
        depth = np.array(depth_sensor.getRangeImage(data_type="list"), dtype=np.float32).reshape((height, width))
        depth_view = np.clip(depth / 1.0, 0, 1)
        depth_view = (255 * (1 - depth_view)).astype(np.uint8)
        show('depth', depth_view)

        valid = np.isfinite(depth) & (depth < 0.999 * max_range)
        is_wall = depth < 0.98 * floor_depth[:, None]
        labels = np.full((height, width), IGNORE, dtype=np.uint8)
        labels[valid & ~is_wall] = FLOOR
        labels[valid & is_wall] = WALL
        bottom_ratio = np.median(depth[175:, :] / floor_depth[175:, None])
        robot_level = 0.995 < bottom_ratio < 1.005
        teacher_angle, teacher_dist, teacher_hit = camera_scan(labels, CAM_HEIGHT, CAM_PITCH, camera.getFov())
        both = scan_hit & teacher_hit
        if step % 16 == 0 and robot_level and both.any():
            err = np.abs(scan_dist[both] - teacher_dist[both])
            print(f'scan vs depth: median error {100 * np.median(err):.1f} cm over {both.sum()} directions')

        known = labels != IGNORE
        agree = (guess[known] == labels[known]).mean()

        middle = labels[:, width // 3 : 2 * width // 3]
        middle_depth = depth[:, width // 3 : 2 * width // 3]
        wall_pixels = middle == WALL
        if wall_pixels.any():
            nearest_wall = middle_depth[wall_pixels].min()
        else:
            nearest_wall = float('inf')

        if step % 16 == 0:
            if robot_level:
                print(f'network agrees with depth answer: {100 * agree:.1f}%   ({net_ms:.0f} ms per guess)')
            else:
                print('robot tipped: depth answer not trustworthy, skipping this check')
            print(f'wall distance   depth: {nearest_wall:.3f} m   vision: {vision_wall:.3f} m')

        colors = np.zeros((height, width, 3), dtype=np.uint8)
        colors[labels == FLOOR] = (0, 200, 0)
        colors[labels == WALL] = (0, 0, 220)
        colors[labels == IGNORE] = (128, 128, 128)
        show('floor/wall', cv2.addWeighted(img_bgr, 0.5, colors, 0.5, 0))

        if step > 20 and robot_level and step % SAVE_EVERY == 0 and pairs_saved < MAX_PAIRS:
            name = f"{pairs_saved:06d}.png"
            cv2.imwrite(os.path.join(data_dir, 'rgb', name), img_bgr)
            cv2.imwrite(os.path.join(data_dir, 'label', name), labels)
            pairs_saved += 1
            if pairs_saved == MAX_PAIRS:
                print('done: saved', MAX_PAIRS, 'pairs')
                if BATCH:
                    robot.simulationQuit(0)
                    break

    elif step % 16 == 0:
        print(f'wall ahead (vision only): {vision_wall:.3f} m   ({net_ms:.0f} ms per guess)')

    if not BATCH:
        cv2.waitKey(1)
