"""Camera frame capture helpers."""

import cv2
import numpy as np

from config import BLUR_ENABLED, BLUR_SIZE


def blur_cam(img_bgr):
    if not BLUR_ENABLED:
        return img_bgr
    return cv2.GaussianBlur(img_bgr, (BLUR_SIZE, BLUR_SIZE), 0)


def get_camera_bgr(camera):
    """Webots camera frame -> BGR image (drops alpha, reshapes flat buffer)."""
    image = camera.getImage()
    width = camera.getWidth()
    height = camera.getHeight()

    img_bgra = np.frombuffer(image, np.uint8).reshape((height, width, 4))
    return blur_cam(cv2.cvtColor(img_bgra, cv2.COLOR_BGRA2BGR))
