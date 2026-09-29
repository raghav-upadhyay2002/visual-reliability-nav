import cv2
import numpy as np
from controller import Supervisor

robot = Supervisor()
TIME_STEP = 64  # Time step in milliseconds
MAX_SPEED = 6.28  # Maximum speed for the motors

# setup motors (velocity control, stopped)
left_motor = robot.getDevice('left wheel motor')
right_motor = robot.getDevice('right wheel motor')
left_motor.setPosition(float('inf'))
right_motor.setPosition(float('inf'))
left_motor.setVelocity(0.0)
right_motor.setVelocity(0.0)

# front camera
camera = robot.getDevice('camera')
camera.enable(TIME_STEP)
width = camera.getWidth()
height = camera.getHeight()

# Optional depth sensor: only present in worlds where a RangeFinder named 'depth_front' was added
depth_sensor = robot.getDevice('depth_front')

# Floor/wall rule: a depth pixel is floor if its 3D point sits on the floor plane, otherwise it is
# wall (anything standing up: walls, props, the ball). Same convention as collect_labels/depth_labels.py.
FLOOR_Z_M = 0.0       # world floor height (collect_labels calibrated it to ~6e-8 m)
FLOOR_TOL_M = 0.0003  # within 0.3 mm of the floor plane = floor; camera is only ~5 cm up, so keep it tight
MIN_VALID_M = 0.012   # closer than this is the robot's own shell
FLOOR, WALL, IGNORE = 0, 1, 255
LABEL_COLORS = np.zeros((256, 3), dtype=np.uint8)  # BGR
LABEL_COLORS[FLOOR] = (60, 180, 60)
LABEL_COLORS[WALL] = (40, 40, 220)
LABEL_COLORS[IGNORE] = (128, 128, 128)  # no return / beyond max range / own body


def pixel_rays(w, h, fov):
    """(h, w, 3) rays in the sensor frame (x forward, y left, z up), scaled so x = 1;
    times the planar depth this is the 3D point. fov is horizontal, pixels are square."""
    f = (w / 2.0) / np.tan(fov / 2.0)
    u = np.arange(w) + 0.5 - w / 2.0
    v = np.arange(h) + 0.5 - h / 2.0
    uu, vv = np.meshgrid(u, v)
    return np.stack([np.ones_like(uu), -uu / f, -vv / f], axis=-1)


if depth_sensor is not None:
    depth_sensor.enable(TIME_STEP)
    depth_max_range = depth_sensor.getMaxRange()
    # Supervisor gives the sensor's true world pose each frame, so robot tilt cannot leak into heights.
    # getFromDevice() wants the integer tag; this build's Python API has no public getTag().
    depth_node = robot.getFromDevice(depth_sensor._tag)
    depth_rays = pixel_rays(depth_sensor.getWidth(), depth_sensor.getHeight(), depth_sensor.getFov())
    depth_ray_len = np.linalg.norm(depth_rays, axis=-1)
else:
    print("[new_main] no 'depth_front' RangeFinder in this world; showing camera only")

DEPTH_DISPLAY_MAX_M = 2.0  # preview range only; maxRange (5 m) would leave a maze-scale scene nearly black
PREVIEW_SCALE = 2  # 256x192 is small on screen


def read_bgr():
    img = np.frombuffer(camera.getImage(), dtype=np.uint8).reshape((height, width, 4))
    return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)


def read_depth():
    # RangeFinder has no working 'buffer' mode in this API build; 'list' is the only reliable one
    w, h = depth_sensor.getWidth(), depth_sensor.getHeight()
    return np.array(depth_sensor.getRangeImage(data_type='list'), dtype=np.float32).reshape(h, w)


def depth_preview(depth):
    """Colormapped depth (red = near, blue = far, over 0..DEPTH_DISPLAY_MAX_M);
    no return / beyond max range = black."""
    valid = np.isfinite(depth) & (depth > 0.0) & (depth < 0.999 * depth_max_range)
    scaled = np.clip(depth / DEPTH_DISPLAY_MAX_M, 0.0, 1.0)
    gray = np.where(valid, (1.0 - scaled) * 255.0, 0.0).astype(np.uint8)
    color = cv2.applyColorMap(gray, cv2.COLORMAP_JET)
    color[~valid] = 0
    return cv2.resize(color, None, fx=PREVIEW_SCALE, fy=PREVIEW_SCALE, interpolation=cv2.INTER_NEAREST)


def floor_wall_labels(depth):
    """(h, w) uint8 map: FLOOR, WALL or IGNORE per depth pixel.
    Rule: world height of the pixel's 3D point above the floor < FLOOR_TOL_M -> floor, else wall."""
    R = np.array(depth_node.getOrientation(), dtype=np.float64).reshape(3, 3)
    sensor_z = depth_node.getPosition()[2]
    valid = np.isfinite(depth) & (depth > MIN_VALID_M) & (depth < 0.999 * depth_max_range)
    # world z of (ray * depth) = depth * (ray . R[2]) + sensor z
    height = np.where(valid, depth, 0.0) * (depth_rays @ R[2]) + sensor_z - FLOOR_Z_M
    labels = np.full(depth.shape, IGNORE, dtype=np.uint8)
    labels[valid & (height < FLOOR_TOL_M)] = FLOOR
    labels[valid & (height >= FLOOR_TOL_M)] = WALL
    return labels


def label_preview(labels, depth):
    """Floor green, wall red, no return gray, with the floor/wall split and the nearest wall on it."""
    color = cv2.resize(LABEL_COLORS[labels], None, fx=PREVIEW_SCALE, fy=PREVIEW_SCALE,
                       interpolation=cv2.INTER_NEAREST)
    wall = labels == WALL
    text = f"floor {100 * np.mean(labels == FLOOR):.0f}%  wall {100 * np.mean(wall):.0f}%"
    if wall.any():
        text += f"  nearest wall {(depth * depth_ray_len)[wall].min():.2f} m"  # ray length from the sensor
    cv2.putText(color, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
    return color


# Main control loop
while robot.step(TIME_STEP) != -1:
    img_bgr = read_bgr()
    cv2.imshow('Camera View', cv2.resize(img_bgr, None, fx=PREVIEW_SCALE, fy=PREVIEW_SCALE,
                                         interpolation=cv2.INTER_NEAREST))

    if depth_sensor is not None:
        depth = read_depth()
        cv2.imshow('Depth View', depth_preview(depth))
        cv2.imshow('Floor/Wall Map', label_preview(floor_wall_labels(depth), depth))

    cv2.waitKey(1)  # refreshes the windows

    # control logic goes here; motors are stopped for now
