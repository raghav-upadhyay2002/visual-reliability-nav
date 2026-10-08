from controller import Supervisor
import os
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

if COLLECT:
    from collector import collect
    collect(Robot, timeStep, test=os.environ.get('NAV_COLLECT') == 'test')   # never returns: collects, quits Webots

if VIEW:
    from viewer import view
    view(Robot, timeStep)       # never returns: you drive with the arrow keys until you stop Webots

# Normal run: drive through the maze and find the ball (navigator.py, settings explained there).
log = SensorLogger(Robot, timeStep, LOGGER)
from navigator import drive
drive(Robot, timeStep, every_step=log.step)
log.close()
