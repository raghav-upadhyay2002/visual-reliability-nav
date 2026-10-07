from controller import Supervisor
import math
import os
import numpy as np
import cv2
import csv
from sensor_logger import SensorLogger

LOGGER = False   # True = record sensors and pictures, False = record nothing
# Collect random-colour / random-pose image + mask samples instead of driving (collector.py), then quit Webots.
# Off by default. Switch it on with the environment variable NAV_COLLECT=1, so this file (and the git tree) stays unchanged.
# NAV_COLLECT=1 collects a training/val maze into data/, NAV_COLLECT=test collects a test maze into test_data/.
COLLECT = os.environ.get('NAV_COLLECT') in ('1', 'test')
# Live wall view (viewer.py): drive with the arrow keys and watch what the wall network sees.
# Off by default. Switch it on with the environment variable NAV_VIEW=1.
VIEW = os.environ.get('NAV_VIEW') == '1'

Robot = Supervisor()
timeStep = int(Robot.getBasicTimeStep())

Camera = Robot.getDevice("camera")
Camera.enable(timeStep)
Camera.recognitionEnable(timeStep)
Camera.enableRecognitionSegmentation()
width = Camera.getWidth()
height = Camera.getHeight()



lidar = Robot.getDevice("lidar")
lidar.enable(timeStep)


log = SensorLogger(Robot, timeStep, LOGGER)



left_motor = Robot.getDevice("left wheel motor")
right_motor = Robot.getDevice("right wheel motor")

left_motor.setPosition(float('inf'))
right_motor.setPosition(float('inf'))

if COLLECT:
    from collector import collect
    collect(Robot, timeStep, test=os.environ.get('NAV_COLLECT') == 'test')   # never returns: collects, quits Webots

if VIEW:
    from viewer import view
    view(Robot, timeStep)       # never returns: you drive with the arrow keys until you stop Webots

left_motor.setVelocity(3.0)
right_motor.setVelocity(3.0)

# TEMPORARY CODE (temp_run_logs): read-only ground-truth run logger, never drives the robot.
# Remove this block, the two "TEMPORARY" lines below, and delete the temp_run_logs folder when done.
try:
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'temp_run_logs'))
    from temp_run_logger import TempRunLogger
    temp_log = TempRunLogger(Robot, timeStep, settings=globals())
except Exception as e:      # folder deleted or logger failed: new_main runs exactly as before
    print('TEMP run logger is off:', repr(e))
    temp_log = None


while Robot.step(timeStep) != -1:
    log.step()
    if temp_log: temp_log.step()    # TEMPORARY CODE (temp_run_logs)

    image = Camera.getImage()
    img_bgra= np.frombuffer(image, np.uint8).reshape((height, width, 4))
    img_bgr= cv2.cvtColor( img_bgra, cv2.COLOR_BGRA2BGR)


            


    cv2.imshow("Camera", img_bgr)
    cv2.waitKey(1)

log.close()
if temp_log: temp_log.close()       # TEMPORARY CODE (temp_run_logs)



