from controller import Supervisor
import math
import numpy as np
import cv2
import csv
from sensor_logger import SensorLogger

LOGGER = True   # True = record sensors and pictures, False = record nothing

Robot = Supervisor()
timeStep = int(Robot.getBasicTimeStep())

Camera = Robot.getDevice("camera")
Camera.enable(timeStep)
width = Camera.getWidth()
height = Camera.getHeight()

for i in range(8):
    sensor_name= f"ps{i}"
    sensor = Robot.getDevice(sensor_name)
    sensor.enable(timeStep)

log = SensorLogger(Robot, timeStep, LOGGER)

collsion_threshold = 180

left_motor = Robot.getDevice("left wheel motor")
right_motor = Robot.getDevice("right wheel motor")

left_motor.setPosition(float('inf'))
right_motor.setPosition(float('inf'))

left_motor.setVelocity(3.0)
right_motor.setVelocity(3.0)




while Robot.step(timeStep) != -1:
    log.step()

    image = Camera.getImage()
    img_bgra= np.frombuffer(image, np.uint8).reshape((height, width, 4))
    img_bgr= cv2.cvtColor( img_bgra, cv2.COLOR_BGRA2BGR)

    print("Sensor values:")
    for i in range(8):
        print(f"ps{i}: {Robot.getDevice(f'ps{i}').getValue()}")
        if Robot.getDevice(f'ps{i}').getValue() > collsion_threshold:
            print(f"Collision detected on sensor ps{i}!")
            


    cv2.imshow("Camera", img_bgr)
    cv2.waitKey(1)

log.close()



