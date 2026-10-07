"""Live wall view: drive the robot with the arrow keys and watch what the wall network sees.

new_main.py runs view() when the environment variable NAV_VIEW is "1".
Click the Webots 3D view first, then:
    up / down arrow      drive forward / backward
    left / right arrow   turn on the spot
    no key               stop

One window, four pictures side by side:
    camera | true walls (from Webots) | predicted walls (network) | camera with predicted walls painted red
The top line shows the wall IoU of the current picture and how long the network took.
"""

import os
import sys
import time

import cv2
import numpy as np
import torch
from controller import Keyboard

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PROJECT, 'network'))
from network import WallNet, to_tensor   # noqa: E402  (needs the line above to be found)

MODEL = os.path.join(PROJECT, 'network', 'wall_net_full.pt')
DRIVE_SPEED = 4.0     # wheel speed (rad/s) for forward/backward; the e-puck maximum is 6.28
TURN_SPEED = 2.0      # wheel speed (rad/s) for turning on the spot


def pressed_keys(keyboard):
    """All keys held down right now."""
    keys = set()
    key = keyboard.getKey()
    while key != -1:
        keys.add(key)
        key = keyboard.getKey()
    return keys


def label(picture, text):
    """Write a short white text with a black outline in the top-left corner."""
    cv2.putText(picture, text, (5, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
    cv2.putText(picture, text, (5, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)


def view(robot, time_step):
    camera = robot.getDevice('camera')
    camera.enable(time_step)
    camera.recognitionEnable(time_step)
    camera.enableRecognitionSegmentation()
    width, height = camera.getWidth(), camera.getHeight()
    keyboard = robot.getKeyboard()
    keyboard.enable(time_step)
    left_motor = robot.getDevice('left wheel motor')
    right_motor = robot.getDevice('right wheel motor')
    for motor in (left_motor, right_motor):
        motor.setPosition(float('inf'))
        motor.setVelocity(0.0)

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = WallNet(pretrained=False).to(device)          # the weights come from our own file, no download
    net.load_state_dict(torch.load(MODEL, map_location=device))
    net.eval()
    print(f'viewer: loaded {MODEL} on {device}. Click the 3D view and drive with the arrow keys.')

    while robot.step(time_step) != -1:
        # 1. drive with the arrow keys
        keys = pressed_keys(keyboard)
        left = right = 0.0
        if Keyboard.UP in keys:
            left, right = left + DRIVE_SPEED, right + DRIVE_SPEED
        if Keyboard.DOWN in keys:
            left, right = left - DRIVE_SPEED, right - DRIVE_SPEED
        if Keyboard.LEFT in keys:
            left, right = left - TURN_SPEED, right + TURN_SPEED
        if Keyboard.RIGHT in keys:
            left, right = left + TURN_SPEED, right - TURN_SPEED
        left_motor.setVelocity(max(-6.28, min(6.28, left)))
        right_motor.setVelocity(max(-6.28, min(6.28, right)))

        # 2. camera picture and the true walls (pure red in the segmentation picture, like the collector)
        picture = np.frombuffer(camera.getImage(), np.uint8).reshape(height, width, 4)[:, :, :3].copy()
        segmentation = np.frombuffer(camera.getRecognitionSegmentationImage(), np.uint8).reshape(height, width, 4)
        b, g, r = segmentation[:, :, 0], segmentation[:, :, 1], segmentation[:, :, 2]
        true_wall = (r == 255) & (g == 0) & (b == 0)

        # 3. the network's walls
        start = time.time()
        with torch.no_grad():
            scores = net(to_tensor(picture[None]).to(device))
        predicted_wall = (scores[0, 0] > 0).cpu().numpy()
        ms = (time.time() - start) * 1000

        # 4. score of this one picture (1.0 when neither sees any wall)
        either = np.logical_or(true_wall, predicted_wall).sum()
        iou = np.logical_and(true_wall, predicted_wall).sum() / either if either else 1.0

        # 5. four pictures side by side
        true_map = cv2.cvtColor(true_wall.astype(np.uint8) * 255, cv2.COLOR_GRAY2BGR)
        predicted_map = cv2.cvtColor(predicted_wall.astype(np.uint8) * 255, cv2.COLOR_GRAY2BGR)
        painted = picture.copy()
        painted[predicted_wall] = (0.5 * picture[predicted_wall] + 0.5 * np.array([0, 0, 255])).astype(np.uint8)
        label(picture, 'camera')
        label(true_map, 'true walls')
        label(predicted_map, f'predicted  IoU {iou:.2f}')
        label(painted, f'walls painted  {ms:.0f} ms')
        cv2.imshow('wall view', np.hstack([picture, true_map, predicted_map, painted]))
        cv2.waitKey(1)

    sys.exit(0)
