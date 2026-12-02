"""Entry point of the robot's controller (every maze world starts it). Picks what to do:

    normal run            drive through the maze and find the ball (navigator.py, settings explained there)
    NAV_MONITOR=...       the same, with the warning monitor on top (monitor.py)
    NAV_COLLECT=1 | test  collect training pictures for the wall network instead of driving (collector.py)
    NAV_VIEW=1            live view of the wall network; drive with the arrow keys (viewer.py)
"""

import os

from controller import Supervisor

COLLECT = os.environ.get('NAV_COLLECT') in ('1', 'test')
VIEW = os.environ.get('NAV_VIEW') == '1'
MONITOR = os.environ.get('NAV_MONITOR')

robot = Supervisor()
time_step = int(robot.getBasicTimeStep())

if COLLECT:
    from collector import collect
    collect(robot, time_step, test=os.environ.get('NAV_COLLECT') == 'test')   # never returns: collects, quits Webots
elif VIEW:
    from viewer import view
    view(robot, time_step)                                                    # never returns: you drive
elif MONITOR:
    from monitor import drive_with_monitor
    drive_with_monitor(robot, time_step, MONITOR)
else:
    from navigator import drive
    drive(robot, time_step)
