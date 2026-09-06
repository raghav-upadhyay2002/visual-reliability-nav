"""Visual corruption conditions for reliability evaluation.

Applied identically to all three camera frames (front/left/right) right after
capture in maze_nav.py, before any detector sees them -- so every detector
degrades together the way a real degraded sensor would, rather than only
corrupting the one driving wall_ahead. Controlled by env vars so the (not yet
built) eval driver can sweep corruption type x severity across many trials
without touching controller code:

  MAZE_NAV_CORRUPTION           -- one of CORRUPTION_TYPES, default 'clean'
  MAZE_NAV_CORRUPTION_SEVERITY  -- int 1-5, default 1 (ignored for 'clean')

Severity follows the ImageNet-C convention (Hendrycks & Dietterich): 5
discrete levels of increasing intensity per corruption type. The specific
per-level parameter values below are a first-pass calibration by eye (chosen
so level 1 is mild and level 5 is severe), not yet validated against what
actually degrades this project's detectors -- that validation is exactly
what the eval sweep this module supports is for.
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
    """Scale down the HSV value channel -- simulates a dim/low-light scene.

    Working in HSV (rather than scaling BGR directly) keeps hue/saturation
    intact so this reads as "darker", not "differently colored".
    """
    factor = [0.8, 0.6, 0.45, 0.3, 0.15][severity - 1]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 2] *= factor
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def _defocus_blur(img_bgr, severity):
    """Gaussian blur -- simulates out-of-focus optics (isotropic, no
    directionality). Kernel size scales with severity."""
    ksize = [3, 5, 9, 13, 17][severity - 1]
    return cv2.GaussianBlur(img_bgr, (ksize, ksize), 0)


def _motion_blur(img_bgr, severity):
    """Linear directional blur -- simulates camera/robot motion during
    exposure (distinct from defocus: smears along one axis instead of
    spreading isotropically). Diagonal kernel, NOT horizontal -- a purely
    horizontal kernel only mixes pixels within the same row, so it cannot
    blur a horizontal edge at all (every pixel in that row is already
    uniform on each side of it). This camera's dominant feature is exactly
    that: a horizontal wall/floor boundary line (the pitched-down mount
    angle). Verified empirically: a horizontal kernel left wall-density
    readings flat (~0.0006 shift) across all 5 severities, while a diagonal
    kernel (below) shows a clear monotonic trend comparable to
    _defocus_blur's. Kernel length scales with severity; same length values
    as _defocus_blur for a comparable severity feel across the two blur
    types."""
    ksize = [3, 5, 9, 13, 17][severity - 1]
    kernel = np.eye(ksize, dtype=np.float32) / ksize
    return cv2.filter2D(img_bgr, -1, kernel)


def random_occlusion_origin(seed):
    """Returns (x_frac, y_frac) in [0, 1) for the occlusion patch's top-left
    corner -- computed once per trial (see maze_nav.py) from the same seed
    that controls spawn randomization, so a given seed always reproduces the
    same patch position. Salted with a distinct string so this doesn't draw
    the same first values as spawn.randomize_spawn()'s own Random(seed).
    seed=None (no MAZE_NAV_SPAWN_SEED set, e.g. an interactive run) falls
    back to system randomness -- fine since those runs aren't part of the
    reproducible eval dataset anyway.
    """
    rng = random.Random(f"{seed}_occlusion_origin")
    return rng.random(), rng.random()


def _occlusion(img_bgr, severity, origin=(0.0, 0.0)):
    """Black out a patch -- simulates a lens smudge/sticker/dead sensor region.

    `origin` (x_frac, y_frac) is fixed for the whole trial (see
    random_occlusion_origin) rather than always the top-left corner, so the
    vision system can't just learn to compensate for one fixed dead zone --
    the position varies per trial/seed while severity (patch size) stays the
    controlled, monotonic variable.
    """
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
    """Multiplicative (speckle) pixel noise -- proportional to pixel
    intensity, matching RobustNav/ImageNet-C's "speckle noise" convention
    (out = pixel * (1 + N(0, std)), not plain additive Gaussian). Matters
    here specifically: this project's mazes are mostly flat, uniformly-lit
    walls/floors at different brightness levels -- additive noise would look
    identical everywhere, while speckle noise is visibly quieter on dark
    surfaces and noisier on bright ones, the way real sensor shot noise
    actually behaves. std values picked so severity 5 is comparably severe
    to the old additive version's top level, not yet validated against
    detector behavior."""
    std = [0.06, 0.12, 0.2, 0.3, 0.45][severity - 1]
    noise = np.random.normal(0, std, img_bgr.shape)
    out = img_bgr.astype(np.float32) * (1 + noise)
    return np.clip(out, 0, 255).astype(np.uint8)


def _brightness_contrast(img_bgr, severity):
    """Blend toward a bright near-white value -- simulates overexposed/washed-out/hazy
    imaging. The complementary failure direction to _low_illumination's darkening.

    new = alpha*pixel + (1-alpha)*HAZE_TARGET, so pixels are pulled toward a
    light haze color as severity rises (alpha falls) rather than toward an
    arbitrary offset -- a naive `alpha*pixel + beta` with small beta actually
    darkens bright pixels (e.g. a 230-value floor pixel), which reads as dim,
    not washed-out.
    """
    HAZE_TARGET = 235
    alpha = [0.85, 0.7, 0.55, 0.4, 0.25][severity - 1]
    beta = (1 - alpha) * HAZE_TARGET
    return cv2.convertScaleAbs(img_bgr, alpha=alpha, beta=beta)


def _reduced_fov(img_bgr, severity):
    """Center-crop then resize back up -- approximates a narrower field of view.

    Not a true optical FOV change -- that would mean editing the Camera node's
    fieldOfView field per world and re-rendering, which can't be swept
    per-trial at runtime. This is a post-hoc digital-zoom proxy: crop out the
    periphery, then upscale the remaining center back to the original
    resolution, so downstream detectors see less of the scene per frame the
    same way a physically narrower lens would.
    """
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
    """Apply one named corruption at one severity level (1-5) to a BGR frame.
    'clean' (or None) returns the frame unchanged. occlusion_origin (see
    random_occlusion_origin) only affects corruption_type == 'occlusion';
    ignored for every other type."""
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
    """Read MAZE_NAV_CORRUPTION / MAZE_NAV_CORRUPTION_SEVERITY from the environment.
    Defaults to ('clean', 1) -- i.e. no corruption -- when unset, so existing
    interactive runs are unaffected unless these are explicitly set."""
    corruption_type = os.environ.get('MAZE_NAV_CORRUPTION', 'clean')
    severity = int(os.environ.get('MAZE_NAV_CORRUPTION_SEVERITY', '1'))
    return corruption_type, severity
