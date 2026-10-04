"""Records what the robot senses: a CSV of the proximity sensors plus every front-camera picture as a PNG,
in one folder per run:  controllers/new_main/logs/<world>_<date>_<time>/
    sensors.csv     one row per step: sim_time_s, step, ps0 ... ps7, image
    images/         the pictures, 000000.png, 000001.png, ... (the image column names the one saved for that row)
    run_info.json   world, time step, picture size

Use in new_main.py:
    from sensor_logger import SensorLogger
    LOGGER = True                                    # True = record, False = record nothing at all
    log = SensorLogger(Robot, timeStep, LOGGER)
    while Robot.step(timeStep) != -1:
        log.step()
    log.close()

With LOGGER = False nothing happens: no folder, no files, no sensors enabled by the logger.
It only reads sensors and writes files; it never changes how the robot drives.
"""

import csv
import json
import os
import time

import cv2
import numpy as np

IMAGE_EVERY = 1      # save a picture every N steps (1 = every step)
LOG_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
SENSORS = [f'ps{i}' for i in range(8)]


class SensorLogger:
    def __init__(self, robot, time_step, enabled=True):
        self.enabled = bool(enabled)
        self.index = 0
        if not self.enabled:
            return
        self.robot = robot
        self.sensors = [robot.getDevice(name) for name in SENSORS]
        for sensor in self.sensors:
            sensor.enable(time_step)
        self.camera = robot.getDevice('camera')
        self.camera.enable(time_step)
        self.width, self.height = self.camera.getWidth(), self.camera.getHeight()

        world = os.path.splitext(os.path.basename(robot.getWorldPath()))[0]
        self.folder = os.path.join(LOG_ROOT, f'{world}_{time.strftime("%Y%m%d_%H%M%S")}')
        os.makedirs(os.path.join(self.folder, 'images'), exist_ok=True)
        with open(os.path.join(self.folder, 'run_info.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(world=world, started=time.strftime('%Y-%m-%d %H:%M:%S'), time_step_ms=time_step,
                           image_every=IMAGE_EVERY, picture=dict(width=self.width, height=self.height)), f, indent=1)
        self.file = open(os.path.join(self.folder, 'sensors.csv'), 'w', newline='', encoding='utf-8')
        self.writer = csv.writer(self.file)
        self.writer.writerow(['sim_time_s', 'step'] + SENSORS + ['image'])
        print('SensorLogger: logging to', self.folder)

    def step(self):
        """Record the current sensor values and picture. Call once per step, after robot.step()."""
        if not self.enabled:
            return
        image = ''
        if self.index % IMAGE_EVERY == 0:
            raw = self.camera.getImage()
            if raw:
                picture = np.frombuffer(raw, np.uint8).reshape((self.height, self.width, 4))[:, :, :3]
                image = f'images/{self.index:06d}.png'
                cv2.imwrite(os.path.join(self.folder, image), np.ascontiguousarray(picture),
                            [cv2.IMWRITE_PNG_COMPRESSION, 1])
        self.writer.writerow([round(self.robot.getTime(), 4), self.index]
                             + [round(sensor.getValue(), 3) for sensor in self.sensors] + [image])
        self.index += 1
        self.file.flush()                # every row is saved at once, so stopping Webots never loses data

    def close(self):
        if self.enabled and not self.file.closed:
            self.file.close()
