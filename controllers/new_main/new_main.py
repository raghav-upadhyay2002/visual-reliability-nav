from controller import Supervisor
import math


Robot = Supervisor()
timeStep = int(Robot.getBasicTimeStep())

Camera = Robot.getDevice("camera")
Camera.enable(timeStep)
width = Camera.getWidth()
height = Camera.getHeight()


distance_sensor= []
for i in range(8):
    sensor_name = f'ps{i}'
    sensor = Robot.getDevice(sensor_name)
    sensor.enable(timeStep)
    distance_sensor.append(sensor)





while Robot.step(timeStep) != -1:



