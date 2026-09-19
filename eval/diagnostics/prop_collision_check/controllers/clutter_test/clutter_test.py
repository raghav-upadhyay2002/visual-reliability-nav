"""Diagnostic-only controller: drive straight at the controller's normal full speed and log
position + all 8 proximity sensors every step. Does NOT stop on contact, so we can see whether
the robot is physically blocked (position stalls) or passes through (position keeps going)."""
import csv
import os

from controller import Supervisor

robot = Supervisor()
dt = int(robot.getBasicTimeStep())
left = robot.getDevice("left wheel motor")
right = robot.getDevice("right wheel motor")
for m in (left, right):
    m.setPosition(float("inf"))
    m.setVelocity(5.0)          # config.WHEEL_SPEED
ps = [robot.getDevice(f"ps{i}") for i in range(8)]
for s in ps:
    s.enable(dt)
node = robot.getSelf()
run_s = float(os.environ.get("RUN_S", "30"))
rows = []
try:
    while robot.step(dt) != -1:
        t = robot.getTime()
        x, y = node.getPosition()[:2]
        rows.append([round(t, 3), round(x, 4), round(y, 4)] + [round(s.getValue(), 1) for s in ps])
        if t >= run_s:
            break
finally:
    with open(os.environ["OUT_CSV"], "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "x", "y"] + [f"ps{i}" for i in range(8)])
        w.writerows(rows)
    robot.simulationQuit(0)
