"""Visual corruption conditions for reliability evaluation.

Applied identically to all three camera frames right after capture in
maze_nav.py, before any detector sees them.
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


def _low_illumination_params(severity):
    return {
        1: {'v_factor': 0.8, 's_factor': 0.95, 'noise_std': 3},
        2: {'v_factor': 0.6, 's_factor': 0.85, 'noise_std': 6},
        3: {'v_factor': 0.45, 's_factor': 0.7, 'noise_std': 10},
        4: {'v_factor': 0.3, 's_factor': 0.55, 'noise_std': 16},
        5: {'v_factor': 0.15, 's_factor': 0.4, 'noise_std': 24},
    }[severity]


def _low_illumination(img_bgr, severity):
    """Darken + desaturate + add sensor noise (V-only scaling was a no-op
    against the hue/saturation-based wall detector)."""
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


def _reduced_fov_params(severity):
    return {1: {'keep': 0.85}, 2: {'keep': 0.7}, 3: {'keep': 0.55}, 4: {'keep': 0.4}, 5: {'keep': 0.25}}[severity]


def _reduced_fov(img_bgr, severity):
    """Center-crop then resize back up -- digital-zoom proxy for a narrower FOV."""
    keep = _reduced_fov_params(severity)['keep']
    height, width = img_bgr.shape[:2]
    crop_h, crop_w = int(height * keep), int(width * keep)
    y0, x0 = (height - crop_h) // 2, (width - crop_w) // 2
    cropped = img_bgr[y0:y0 + crop_h, x0:x0 + crop_w]
    return cv2.resize(cropped, (width, height), interpolation=cv2.INTER_LINEAR)


_PARAM_GETTERS = {
    'low_illumination': _low_illumination_params,
    'motion_blur': _motion_blur_params,
    'defocus_blur': _defocus_blur_params,
    'occlusion': _occlusion_params,
    'noise': _noise_params,
    'brightness_contrast': _brightness_contrast_params,
    'reduced_fov': _reduced_fov_params,
}

# Every corruption-parameter column that can appear in the trial CSV. Only
# the columns relevant to the trial's actual corruption_type get a value;
# the rest stay blank. Occlusion's own origin isn't part of *_params() above
# (it comes from random_occlusion_origin(), fixed per trial from the spawn
# seed, not from severity) but is included here for the same reason: it's
# an actual applied parameter worth logging, not just the severity bucket.
CORRUPTION_PARAM_COLUMNS = [
    'corruption_v_factor', 'corruption_s_factor', 'corruption_noise_std',
    'corruption_blur_ksize', 'corruption_occlusion_frac',
    'corruption_occlusion_origin_x_frac', 'corruption_occlusion_origin_y_frac',
    'corruption_fov_keep',
]

_PARAM_NAME_TO_COLUMN = {
    'v_factor': 'corruption_v_factor',
    's_factor': 'corruption_s_factor',
    'noise_std': 'corruption_noise_std',
    'ksize': 'corruption_blur_ksize',
    'frac': 'corruption_occlusion_frac',
    'keep': 'corruption_fov_keep',
}


def get_corruption_params(corruption_type, severity, occlusion_origin=(0.0, 0.0)):
    """The actual numeric parameter values this (type, severity) resolves
    to, as a flat {column_name: value} dict covering every column in
    CORRUPTION_PARAM_COLUMNS (blank for columns this corruption doesn't
    use) -- e.g. so occlusion's non-monotonic severity effect (a fixed
    random patch position per seed, not a smoothly growing patch) can be
    correlated against the real applied patch size/position instead of
    just the severity bucket."""
    row = {col: '' for col in CORRUPTION_PARAM_COLUMNS}
    if corruption_type is None or corruption_type == 'clean':
        return row
    params = _PARAM_GETTERS[corruption_type](severity)
    for name, value in params.items():
        row[_PARAM_NAME_TO_COLUMN[name]] = value
    if corruption_type == 'occlusion':
        row['corruption_occlusion_origin_x_frac'] = round(occlusion_origin[0], 6)
        row['corruption_occlusion_origin_y_frac'] = round(occlusion_origin[1], 6)
    return row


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
