"""Visual corruption conditions for reliability evaluation.

Applied identically to all three camera frames right after capture in
maze_nav.py, before any detector sees them. Controlled by env vars:

  MAZE_NAV_CORRUPTION           -- one of CORRUPTION_TYPES, default 'clean'
  MAZE_NAV_CORRUPTION_SEVERITY  -- int 1-5, default 1 (ignored for 'clean')

Severity follows the ImageNet-C convention (5 discrete levels).
"""

import os
import random

import cv2
import numpy as np

CORRUPTION_TYPES = [
    'clean',
    'low_illumination',
    'motion_blur',
    'defocus_blur',
    'occlusion',
    'noise',
    'brightness_contrast',
    'reduced_fov',
]

MIN_SEVERITY = 1
MAX_SEVERITY = 5


def _low_illumination(img_bgr, severity):
    """Darken + desaturate + add sensor noise (V-only scaling was a no-op
    against the hue/saturation-based wall detector)."""
    v_factor = [0.8, 0.6, 0.45, 0.3, 0.15][severity - 1]
    s_factor = [0.95, 0.85, 0.7, 0.55, 0.4][severity - 1]
    noise_std = [3, 6, 10, 16, 24][severity - 1]

    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= s_factor
    hsv[:, :, 2] *= v_factor
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR).astype(np.float32)

    noise = np.random.normal(0, noise_std, out.shape)
    return np.clip(out + noise, 0, 255).astype(np.uint8)


def _defocus_blur(img_bgr, severity):
    """Isotropic Gaussian blur -- simulates out-of-focus optics."""
    ksize = [3, 5, 9, 13, 17][severity - 1]
    return cv2.GaussianBlur(img_bgr, (ksize, ksize), 0)


def _motion_blur(img_bgr, severity):
    """Diagonal directional blur -- a horizontal kernel can't blur this
    camera's dominant horizontal wall/floor edge."""
    ksize = [3, 5, 9, 13, 17][severity - 1]
    kernel = np.eye(ksize, dtype=np.float32) / ksize
    return cv2.filter2D(img_bgr, -1, kernel)


def random_occlusion_origin(seed):
    """(x_frac, y_frac) for the occlusion patch's top-left corner, fixed
    per trial from the spawn seed."""
    rng = random.Random(f"{seed}_occlusion_origin")
    return rng.random(), rng.random()


def _occlusion(img_bgr, severity, origin=(0.0, 0.0)):
    """Black out a patch -- simulates a lens smudge or dead sensor region."""
    frac = [0.1, 0.2, 0.35, 0.5, 0.65][severity - 1]
    height, width = img_bgr.shape[:2]
    patch_h, patch_w = int(height * frac), int(width * frac)
    max_y0, max_x0 = height - patch_h, width - patch_w
    y0 = int(origin[1] * max_y0) if max_y0 > 0 else 0
    x0 = int(origin[0] * max_x0) if max_x0 > 0 else 0
    out = img_bgr.copy()
    out[y0:y0 + patch_h, x0:x0 + patch_w] = 0
    return out


def _noise(img_bgr, severity):
    """Multiplicative speckle noise (proportional to pixel intensity),
    matching ImageNet-C's speckle-noise convention."""
    std = [0.06, 0.12, 0.2, 0.3, 0.45][severity - 1]
    noise = np.random.normal(0, std, img_bgr.shape)
    out = img_bgr.astype(np.float32) * (1 + noise)
    return np.clip(out, 0, 255).astype(np.uint8)


def _brightness_contrast(img_bgr, severity):
    """Overexposed/washed-out look -- scales saturation down, value up."""
    s_factor = [0.40, 0.34, 0.22, 0.195, 0.15][severity - 1]
    v_factor = [1.15, 1.25, 1.35, 1.45, 1.55][severity - 1]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= s_factor
    hsv[:, :, 2] *= v_factor
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def _reduced_fov(img_bgr, severity):
    """Center-crop then resize back up -- digital-zoom proxy for a narrower FOV."""
    keep = [0.85, 0.7, 0.55, 0.4, 0.25][severity - 1]
    height, width = img_bgr.shape[:2]
    crop_h, crop_w = int(height * keep), int(width * keep)
    y0, x0 = (height - crop_h) // 2, (width - crop_w) // 2
    cropped = img_bgr[y0:y0 + crop_h, x0:x0 + crop_w]
    return cv2.resize(cropped, (width, height), interpolation=cv2.INTER_LINEAR)


_CORRUPTIONS = {
    'low_illumination': _low_illumination,
    'motion_blur': _motion_blur,
    'defocus_blur': _defocus_blur,
    'occlusion': _occlusion,
    'noise': _noise,
    'brightness_contrast': _brightness_contrast,
    'reduced_fov': _reduced_fov,
}


def apply_corruption(img_bgr, corruption_type, severity, occlusion_origin=(0.0, 0.0)):
    """Apply one named corruption at one severity level (1-5). 'clean' (or
    None) returns the frame unchanged."""
    if corruption_type is None or corruption_type == 'clean':
        return img_bgr
    if corruption_type not in _CORRUPTIONS:
        raise ValueError(f"unknown corruption type: {corruption_type!r} (expected one of {CORRUPTION_TYPES})")
    if not (MIN_SEVERITY <= severity <= MAX_SEVERITY):
        raise ValueError(f"severity must be {MIN_SEVERITY}-{MAX_SEVERITY}, got {severity}")
    if corruption_type == 'occlusion':
        return _occlusion(img_bgr, severity, occlusion_origin)
    return _CORRUPTIONS[corruption_type](img_bgr, severity)


def read_corruption_config():
    """Read MAZE_NAV_CORRUPTION / MAZE_NAV_CORRUPTION_SEVERITY from the
    environment. Defaults to ('clean', 1) when unset."""
    corruption_type = os.environ.get('MAZE_NAV_CORRUPTION', 'clean')
    severity = int(os.environ.get('MAZE_NAV_CORRUPTION_SEVERITY', '1'))
    return corruption_type, severity
