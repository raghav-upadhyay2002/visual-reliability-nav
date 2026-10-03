from controller import Supervisor


Robot = Supervisor()
timeStep = int(Robot.getBasicTimeStep())

Camera = Robot.getDevice("camera")
Camera.enable(timeStep)





while Robot.step(timeStep) != -1:

    pass


