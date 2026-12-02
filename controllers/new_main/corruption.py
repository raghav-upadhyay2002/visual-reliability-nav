"""The camera picture effects used by the reliability experiments (5 severity levels each).

camera_corruption.py decides which one is applied in a run. reduced_fov is not here: it changes the
width of the picture, so it lives in camera_corruption.py.
"""

import random

import cv2
import numpy as np


def _low_illumination_params(severity):
    return {
        1: {'v_factor': 0.8, 's_factor': 0.95, 'noise_std': 3},
        2: {'v_factor': 0.6, 's_factor': 0.85, 'noise_std': 6},
        3: {'v_factor': 0.45, 's_factor': 0.7, 'noise_std': 10},
        4: {'v_factor': 0.3, 's_factor': 0.55, 'noise_std': 16},
        5: {'v_factor': 0.15, 's_factor': 0.4, 'noise_std': 24},
    }[severity]


def _low_illumination(img_bgr, severity):
    """Darken + desaturate + add sensor noise."""
    p = _low_illumination_params(severity)

    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= p['s_factor']
    hsv[:, :, 2] *= p['v_factor']
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR).astype(np.float32)

    noise = np.random.normal(0, p['noise_std'], out.shape)
    return np.clip(out + noise, 0, 255).astype(np.uint8)


def _defocus_blur_params(severity):
    return {1: {'ksize': 3}, 2: {'ksize': 5}, 3: {'ksize': 9}, 4: {'ksize': 13}, 5: {'ksize': 17}}[severity]


def _defocus_blur(img_bgr, severity):
    """Isotropic Gaussian blur -- simulates out-of-focus optics."""
    ksize = _defocus_blur_params(severity)['ksize']
    return cv2.GaussianBlur(img_bgr, (ksize, ksize), 0)


def _motion_blur_params(severity):
    return {1: {'ksize': 3}, 2: {'ksize': 5}, 3: {'ksize': 9}, 4: {'ksize': 13}, 5: {'ksize': 17}}[severity]


def _motion_blur(img_bgr, severity):
    """Diagonal directional blur -- a horizontal kernel can't blur this
    camera's dominant horizontal wall/floor edge."""
    ksize = _motion_blur_params(severity)['ksize']
    kernel = np.eye(ksize, dtype=np.float32) / ksize
    return cv2.filter2D(img_bgr, -1, kernel)


def random_occlusion_origin(seed):
    """(x_frac, y_frac) for the occlusion patch's top-left corner, fixed
    per trial from the spawn seed."""
    rng = random.Random(f"{seed}_occlusion_origin")
    return rng.random(), rng.random()


def _occlusion_params(severity):
    return {1: {'frac': 0.1}, 2: {'frac': 0.2}, 3: {'frac': 0.35}, 4: {'frac': 0.5}, 5: {'frac': 0.65}}[severity]


def _occlusion(img_bgr, severity, origin=(0.0, 0.0)):
    """Black out a patch -- simulates a lens smudge or dead sensor region."""
    frac = _occlusion_params(severity)['frac']
    height, width = img_bgr.shape[:2]
    patch_h, patch_w = int(height * frac), int(width * frac)
    max_y0, max_x0 = height - patch_h, width - patch_w
    y0 = int(origin[1] * max_y0) if max_y0 > 0 else 0
    x0 = int(origin[0] * max_x0) if max_x0 > 0 else 0
    out = img_bgr.copy()
    out[y0:y0 + patch_h, x0:x0 + patch_w] = 0
    return out


def _noise_params(severity):
    return {1: {'noise_std': 0.06}, 2: {'noise_std': 0.12}, 3: {'noise_std': 0.2},
            4: {'noise_std': 0.3}, 5: {'noise_std': 0.45}}[severity]


def _noise(img_bgr, severity):
    """Multiplicative speckle noise (proportional to pixel intensity),
    matching ImageNet-C's speckle-noise convention."""
    std = _noise_params(severity)['noise_std']
    noise = np.random.normal(0, std, img_bgr.shape)
    out = img_bgr.astype(np.float32) * (1 + noise)
    return np.clip(out, 0, 255).astype(np.uint8)


def _brightness_contrast_params(severity):
    return {
        1: {'s_factor': 0.40, 'v_factor': 1.15},
        2: {'s_factor': 0.34, 'v_factor': 1.25},
        3: {'s_factor': 0.22, 'v_factor': 1.35},
        4: {'s_factor': 0.195, 'v_factor': 1.45},
        5: {'s_factor': 0.15, 'v_factor': 1.55},
    }[severity]


def _brightness_contrast(img_bgr, severity):
    """Overexposed/washed-out look -- scales saturation down, value up."""
    p = _brightness_contrast_params(severity)
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= p['s_factor']
    hsv[:, :, 2] *= p['v_factor']
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


_CORRUPTIONS = {
    'low_illumination': _low_illumination,
    'motion_blur': _motion_blur,
    'defocus_blur': _defocus_blur,
    'occlusion': _occlusion,
    'noise': _noise,
    'brightness_contrast': _brightness_contrast,
}


def apply_corruption(img_bgr, corruption_type, severity, occlusion_origin=(0.0, 0.0)):
    """Apply one named corruption at one severity level (1-5)."""
    if corruption_type not in _CORRUPTIONS:
        raise ValueError(f"unknown corruption type: {corruption_type!r} (expected one of {list(_CORRUPTIONS)})")
    if not 1 <= severity <= 5:
        raise ValueError(f"severity must be 1-5, got {severity}")
    if corruption_type == 'occlusion':
        return _occlusion(img_bgr, severity, occlusion_origin)
    return _CORRUPTIONS[corruption_type](img_bgr, severity)
