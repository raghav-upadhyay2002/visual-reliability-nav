from controller import Robot
import numpy as np
import os
import cv2

robot = Robot()
TIME_STEP = 64

camera = robot.getDevice('camera')
camera.enable(TIME_STEP)
width = camera.getWidth()
height = camera.getHeight()
print('camera width:', width, ' height:', height)



depth_sensor= robot.getDevice('depth_front')
depth_sensor.enable(TIME_STEP)
print('depth size:', depth_sensor.getWidth(), 'x', depth_sensor.getHeight(),
      ' max range:', depth_sensor.getMaxRange(), 'm')   
CAM_HEIGHT= 0.028
CAM_PITCH= 0.3
FLOOR, WALL, IGNORE= 0,1, 255


f= (width/2)/np.tan(depth_sensor.getFov()/2)
rows= np.arange(height)+0.5 - height/2
down= np.sin(CAM_PITCH) + np.cos(CAM_PITCH)*rows/f
floor_depth= np.where(down>0, CAM_HEIGHT/down, np.inf)
max_range= depth_sensor.getMaxRange()

while robot.step(TIME_STEP) != -1:
    raw= camera.getImage()
    img= np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 4))
    img_bgr= cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    cv2.imshow('camera', img_bgr)

    depth= np.array(depth_sensor.getRangeImage(data_type= "list"), dtype=np.float32).reshape((height, width))
    depth_view= np.clip(depth/ 1.0, 0, 1)
    depth_view= (255*(1- depth_view)).astype(np.uint8)
    cv2.imshow('depth', depth_view)

    ratio = depth[150:, :] / floor_depth[150:, None]
    print("floor check (should be about 1.00):", round(float(np.median(ratio)), 3))

    valid = np.isfinite(depth) & (depth < 0.999 * max_range)
    is_wall = depth < 0.98 * floor_depth[:, None]
    labels = np.full((height, width), IGNORE, dtype=np.uint8)
    labels[valid & ~is_wall] = FLOOR
    labels[valid & is_wall] = WALL

    colors = np.zeros((height, width, 3), dtype=np.uint8)
    colors[labels == FLOOR] = (0, 200, 0)
    colors[labels == WALL] = (0, 0, 220)
    colors[labels == IGNORE] = (128, 128, 128)
    cv2.imshow('floor/wall', cv2.addWeighted(img_bgr, 0.5, colors, 0.5, 0))

    cv2.waitKey(1)



