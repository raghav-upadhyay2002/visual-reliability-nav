"""Simple warning-rule baselines: brightness-only and blur-only.

Both score directly off columns already in the sample table (no separate
feature computation), scored through the exact same train/val/held-out
pipeline and metrics as the ML models in train.py. Scores are oriented so
higher = more likely a collision is imminent, matching sklearn's
roc_curve/average_precision_score convention for every candidate.
"""


def brightness_rule_score(df):
    """Lower front-camera brightness -> higher predicted risk."""
    return -df["frame_brightness_mean"]


def blur_rule_score(df):
    """Lower front-camera sharpness (Laplacian variance) -> more degraded
    image -> higher predicted risk."""
    return -df["frame_sharpness"]


RULE_BASELINES = {
    "brightness_rule": brightness_rule_score,
    "blur_rule": blur_rule_score,
}
