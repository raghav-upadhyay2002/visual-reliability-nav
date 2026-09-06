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
    """Scale down HSV value AND saturation, plus add sensor-noise-like
    Gaussian noise that grows with severity -- simulates a real camera's
    degraded output in low light, not just "everything gets darker".

    The original version only scaled the V channel, on the reasoning that
    keeping hue/saturation intact makes this read as "darker" rather than
    "differently colored". That turned out to make it a no-op against this
    project's wall detector (vision_color.ColorWallDetector), which reads
    ONLY hue+saturation and never touches V at all -- measured on a real
    sweep trial, severity 1 vs. severity 5 produced wall-density readings
    differing by <0.0006 (rounding noise from the BGR<->HSV round-trip, not a
    real effect) and bit-identical wall_ahead/left/front_right/right flags
    every frame (see RELATED_WORK.md). A real camera's signal-to-noise ratio
    drops as available light drops, which desaturates colors and raises the
    visible noise floor -- both of which a hue+saturation detector actually
    responds to, unlike pure brightness. Noise is added in BGR space (after
    converting back from HSV) so it isn't itself confined to V.
    """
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
    """Overexposed/washed-out/hazy imaging -- the complementary failure
    direction to _low_illumination's darkening. Scales HSV saturation down
    and value up, same technique as _low_illumination (which scales both
    down), rather than the original version's `alpha*pixel + (1-alpha)*235`
    blend toward a fixed near-white BGR target.

    That original version was measured (on a real sweep of train_maze_01,
    wall_hue 110) to be a severity CLIFF, not a scale: severities 1-3 caused
    literally zero change to wall_ahead/wall_left/velocities vs. the clean
    pipeline (0.000 divergence across ~4000 logged rows each), while
    severities 4-5 caused total divergence (1.000) and near-instant collision
    (~115 rows). Root cause: blending toward a fixed BGR target degrades a
    given wall color's HSV saturation at a rate that depends on that color's
    hue/value (verified: this maze's wall color didn't cross
    vision_color.MIN_SATURATION=40 until alpha dropped from 0.55 to 0.4, all
    at once across the whole frame -- unlike occlusion/noise, this corruption
    is spatially uniform, so there's no gradual "some pixels flip before
    others" transition zone). Directly scaling saturation by a fixed
    multiplicative factor instead degrades every wall color by the same
    RELATIVE amount regardless of its hue -- e.g. severity 5 always leaves
    ~10% of original saturation, rather than always moving every color
    exactly (1-alpha)*235 closer to one fixed absolute target. Re-verified
    against the same real train_maze_01 images with this fix: still not
    perfectly linear (an inherent property of a hard-threshold classifier
    over a finite pixel population -- some clustering of crossings remains),
    but every severity now produces a distinct, monotonically increasing
    effect (~10%/17%/28%/60%/100% reduction in wall-mask pixel fraction)
    instead of 3 no-op levels followed by a 0-to-100% cliff.
    """
    s_factor = [0.40, 0.34, 0.22, 0.195, 0.15][severity - 1]
    v_factor = [1.15, 1.25, 1.35, 1.45, 1.55][severity - 1]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= s_factor
    hsv[:, :, 2] *= v_factor
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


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
