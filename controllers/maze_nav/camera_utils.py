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


def frame_quality_metrics(img_bgr):
    """Generic, detector-independent image-quality signals for the front
    frame -- unlike the wall/target detectors, these aren't keyed to any
    particular maze's wall color, so they stay meaningful even for
    corruptions (motion/defocus blur) that don't fool the color-based
    detectors but do visibly degrade the image."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_mean = float(np.mean(gray))
    brightness_std = float(np.std(gray))
    saturation_mean = float(np.mean(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)[:, :, 1]))
    return sharpness, brightness_mean, brightness_std, saturation_mean
