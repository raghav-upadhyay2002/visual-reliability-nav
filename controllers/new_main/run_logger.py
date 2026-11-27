"""Run logger: records what happened at every step of a run, as data for the failure predictor.
RECORDING ONLY: it never changes what the robot does.

Switched on by the environment variable NAV_LOG_DIR (eval/nav_eval.py sets one folder per run).
It writes into that folder:
    steps.csv.gz   one row per control step (64 ms):
                     what the robot did:   state, wheel commands, odometry pose
                     what it saw:          wall share of the picture, 16-sector camera-lidar distances,
                                           wall straight ahead, ball seen / bearing / distance estimate
                     the truth (labels):   true pose, true distance to the nearest wall, true ball distance
                                           and bearing, and every 0.5 s the wall IoU of the network
    images/        every 0.5 s (step number in the name):
                     NNNNNN_seen.jpg    the (corrupted) picture the robot saw, 128 x 96
                     NNNNNN_clean.jpg   the same picture before the corruption (only in corrupted runs)
                     NNNNNN_walls.png   the network's wall mask, 64 x 48
                     NNNNNN_true.png    the true wall mask from the simulator, 64 x 48 (label only)
The truth columns and the true masks come from the simulator. They are labels for training and
evaluating the predictor, never inputs to the robot.
"""

import csv
import gzip
import math
import os

import cv2
import numpy as np

SAVE_EVERY_S = 0.25     # pictures (and the wall IoU) this often (was 0.5; one step is 64 ms, so every 4th step = 0.256 s)
SECTORS = 16            # the camera-lidar beams are summarised into this many direction sectors


class RunLogger:
    def __init__(self, robot, camera, step_ms, judge, walls_source):
        self.folder = os.environ['NAV_LOG_DIR']
        os.makedirs(os.path.join(self.folder, 'images'), exist_ok=True)
        self.judge = judge
        self.camera = camera
        self.save_every = max(1, round(SAVE_EVERY_S * 1000 / step_ms))
        if walls_source != 'true':       # the true wall mask is only needed every 0.5 s (labels)
            camera.recognitionEnable(self.save_every * step_ms)
            camera.enableRecognitionSegmentation()
        self.file = gzip.open(os.path.join(self.folder, 'steps.csv.gz'), 'wt', newline='')
        self.writer = None
        self.step_number = 0

    def true_wall_mask(self):
        w, h = self.camera.getWidth(), self.camera.getHeight()
        seg = np.frombuffer(self.camera.getRecognitionSegmentationImage(), np.uint8).reshape(h, w, 4)
        return self.nav.corruption.visible_part((seg[:, :, 2] == 255) & (seg[:, :, 1] == 0) & (seg[:, :, 0] == 0))

    def step(self, nav, clean_picture, picture, walls, scan, ball):
        """Call once per step, after the run judge's check (it reads the judge's true position)."""
        self.nav = nav
        angle, dist, hit = scan
        x, y, heading = nav.odometry.pose()
        tx, ty = self.judge.last_xy
        o = self.judge.node.getOrientation()
        theading = math.atan2(o[3], o[0])
        bx, by = self.judge.ball_xy
        row = dict(step=self.step_number, sim_time_s=round(nav.robot.getTime(), 3), state=nav.state,
                   left_cmd=round(nav.left, 3), right_cmd=round(nav.right, 3), tight_path=int(nav.tight),
                   odo_x=round(x, 4), odo_y=round(y, 4), odo_heading=round(heading, 4),
                   wall_share=round(float(walls.mean()), 4), scan_hits=int(hit.sum()),
                   wall_ahead_m=round(nav.wall_ahead, 3) if math.isfinite(nav.wall_ahead) else '',
                   ball_seen=int(ball is not None),
                   ball_bearing_est=round(ball['bearing'], 3) if ball else '',
                   ball_dist_est_m=round(ball['dist'], 3) if ball else '',
                   true_x=round(tx, 4), true_y=round(ty, 4), true_heading=round(theading, 4),
                   true_clearance_m=round(self.judge.clearance, 4),
                   true_ball_dist_m=round(math.dist((tx, ty), (bx, by)), 4),
                   true_ball_bearing=round(math.atan2(math.sin(math.atan2(by - ty, bx - tx) - theading),
                                                      math.cos(math.atan2(by - ty, bx - tx) - theading)), 3),
                   wall_iou='')
        # camera-lidar summary: nearest wall in each of 16 direction sectors (left to right)
        per_sector = len(dist) // SECTORS
        for k in range(SECTORS):
            part = slice(k * per_sector, (k + 1) * per_sector)
            seen = dist[part][hit[part]]
            row[f'scan_{k:02d}_m'] = round(float(seen.min()), 3) if len(seen) else ''

        if self.step_number % self.save_every == 0:
            true_walls = self.true_wall_mask()
            either = (walls | true_walls).sum()
            row['wall_iou'] = round(float((walls & true_walls).sum() / either), 4) if either else 1.0
            name = os.path.join(self.folder, 'images', f'{self.step_number:06d}')
            half = dict(fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)       # (a narrower picture stays narrower)
            cv2.imwrite(name + '_seen.jpg', cv2.resize(picture, None, **half), [cv2.IMWRITE_JPEG_QUALITY, 90])
            if clean_picture is not picture:
                cv2.imwrite(name + '_clean.jpg', cv2.resize(clean_picture, None, **half), [cv2.IMWRITE_JPEG_QUALITY, 90])
            for suffix, mask in (('_walls.png', walls), ('_true.png', true_walls)):
                cv2.imwrite(name + suffix, cv2.resize(mask.astype(np.uint8) * 255, None, fx=0.25, fy=0.25,
                                                      interpolation=cv2.INTER_NEAREST))

        if self.writer is None:
            self.writer = csv.DictWriter(self.file, fieldnames=list(row))
            self.writer.writeheader()
        self.writer.writerow(row)
        self.step_number += 1

    def close(self):
        self.file.close()
