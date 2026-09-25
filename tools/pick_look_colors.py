"""Assign each maze a distinct wall color, patch the look settings into
HAND_SPECS, and check every maze against the color rules using the same
color system as the detectors (OpenCV HSV, hue 0-179).

Rules checked (per maze):
  - wall clearly colored (S >= 0.45, V >= 0.55) and >= 40 deg from red
  - floor gray (S < 0.16, below the wall detector's MIN_SATURATION of 40/255)
    or, if tinted, >= 40 deg from both the wall hue and red
  - background not a stadium; no decoys/pillar-tinted props near red
  - the wall hues are all distinct and spread evenly over train and test

Usage: python tools/pick_look_colors.py [--apply]   (default: check only)
"""

import colorsys
import random
import re
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import handspec_mazes as hm  # noqa: E402

SRC = Path(hm.__file__)
HUE_MIN, HUE_MAX = 80.0, 300.0   # degrees; keeps every wall >= 40 deg from red
WALL_S, WALL_V = 0.75, 0.80
MIN_WALL_FLOOR_SEP = 40.0
FLOOR_GRAY_S = 0.16              # detector MIN_SATURATION 40/255
SAFE_BACKGROUNDS = {"empty_office", "entrance_hall", "mountains",
                    "noon_building_overcast", "noon_cloudy_countryside", "noon_park_empty"}

# Non-hue look changes, applied with --apply. wall_material for textures that
# either have no colorOverride (red bricks) or a grain that trips the target
# detector (painted wood); floors that were tan/terracotta/wood become blue-gray.
OVERRIDES = {
    "train_maze_01": dict(wall_material="porcelain_chevron_tiles"),
    "train_maze_13": dict(wall_material="rough_concrete"),
    "train_maze_14": dict(wall_material="rough_concrete", background="noon_park_empty"),
    "train_maze_20": dict(wall_material="porcelain_chevron_tiles"),
    "test_maze_01": dict(wall_material="porcelain_chevron_tiles"),
    "test_maze_02": dict(wall_material="rough_concrete"),
    "train_maze_11": dict(floor_color=(0.58, 0.62, 0.70), luminosity=0.8),
    "test_maze_04": dict(floor_material="cement_tiles", floor_color=(0.58, 0.62, 0.70)),
    "train_maze_02": dict(background="entrance_hall"),
    "train_maze_08": dict(background="noon_cloudy_countryside"),
    "test_maze_03": dict(background="noon_cloudy_countryside"),
    "test_maze_05": dict(wall_material="flat"),
    "train_maze_05": dict(luminosity=0.8),
    "train_maze_09": dict(luminosity=0.8, background="empty_office"),
    "train_maze_16": dict(luminosity=0.8),
    "train_maze_18": dict(luminosity=0.8),
}


def cv_hsv(rgb):
    """(H deg 0-360, S 0-1, V 0-1) via OpenCV, as the detector sees it."""
    bgr = np.uint8([[[round(rgb[2] * 255), round(rgb[1] * 255), round(rgb[0] * 255)]]])
    h, s, v = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)[0][0]
    return h * 2.0, s / 255.0, v / 255.0


def hue_dist(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def effective_spec(name):
    spec = dict(hm.HAND_SPECS[name])
    spec.update(OVERRIDES.get(name, {}))
    return spec


def floor_hue(spec):
    h, s, _v = cv_hsv(spec["floor_color"])
    return None if s < FLOOR_GRAY_S else h


def assign():
    names = list(hm.HAND_SPECS)
    hues = [HUE_MIN + i * (HUE_MAX - HUE_MIN) / (len(names) - 1) for i in range(len(names))]
    allowed = {}
    for nm in names:
        fh = floor_hue(effective_spec(nm))
        allowed[nm] = [h for h in hues if fh is None or hue_dist(h, fh) >= MIN_WALL_FLOOR_SEP]
    is_test = {nm: nm.startswith("test_") for nm in names}
    for seed in range(20000):
        rng = random.Random(seed)
        order = names[:]
        rng.shuffle(order)
        free, out = set(hues), {}
        ok = True
        for nm in order:
            opts = [h for h in allowed[nm] if h in free]
            if not opts:
                ok = False
                break
            out[nm] = rng.choice(opts)
            free.discard(out[nm])
        if not ok:
            continue
        tr = sorted(out[n] for n in names if not is_test[n])
        te = sorted(out[n] for n in names if is_test[n])
        if abs(np.mean(tr) - np.mean(te)) < 12 and te[0] - hues[0] < 45 and hues[-1] - te[-1] < 45:
            return out
    raise RuntimeError("no balanced assignment found")


def hsv_to_rgb(h_deg):
    r, g, b = colorsys.hsv_to_rgb(h_deg / 360.0, WALL_S, WALL_V)
    return (round(r, 2), round(g, 2), round(b, 2))


def check(colors):
    problems, seen = [], {}
    for nm in hm.HAND_SPECS:
        spec = effective_spec(nm)
        wall = colors.get(nm, spec["wall_color"])
        wh, ws, wv = cv_hsv(wall)
        if ws < 0.45 or wv < 0.55:
            problems.append(f"{nm}: wall not clearly colored (S={ws:.2f} V={wv:.2f})")
        if hue_dist(wh, 0) < 40:
            problems.append(f"{nm}: wall hue {wh:.0f} within 40 deg of red")
        fh = floor_hue(spec)
        if fh is not None:
            if hue_dist(fh, 0) < 40:
                problems.append(f"{nm}: floor hue {fh:.0f} near red")
            if hue_dist(fh, wh) < MIN_WALL_FLOOR_SEP:
                problems.append(f"{nm}: wall {wh:.0f} / floor {fh:.0f} < 40 deg apart")
        if spec["background"] not in SAFE_BACKGROUNDS:
            problems.append(f"{nm}: background {spec['background']}")
        if spec["wall_material"] in ("red_bricks", "painted_wood"):
            problems.append(f"{nm}: wall material {spec['wall_material']}")
        if spec.get("clutter", 0) or spec.get("decoys"):
            problems.append(f"{nm}: clutter/decoys present")
        seen.setdefault(round(wh), []).append(nm)
    for h, ns in seen.items():
        if len(ns) > 1:
            problems.append(f"duplicate wall hue {h}: {ns}")
    return problems


def patch_source(colors):
    text = SRC.read_bytes().decode("utf-8")
    for nm in hm.HAND_SPECS:
        m = re.search(rf'    "{nm}": dict\(', text)
        nxt = re.search(r'\r?\n    (?:"(?:train|test)_maze_\d+": dict\(|# Held out)', text[m.end():])
        end = m.end() + nxt.start() if nxt else len(text)
        blk = text[m.start():end]
        edits = {"wall_color": colors[nm]}
        edits.update(OVERRIDES.get(nm, {}))
        for key, val in edits.items():
            pat = re.compile(rf'(        {key}=)(?:\([^)]*\)|"[^"]*"|[\d.]+)(,)')
            assert pat.search(blk), (nm, key)
            blk = pat.sub(lambda mm: f"{mm.group(1)}{val!r}{mm.group(2)}" if not isinstance(val, str)
                          else f'{mm.group(1)}"{val}"{mm.group(2)}', blk, count=1)
        text = text[:m.start()] + blk + text[end:]
    SRC.write_bytes(text.encode("utf-8"))


def main():
    apply = "--apply" in sys.argv
    if apply:
        colors = {nm: hsv_to_rgb(h) for nm, h in assign().items()}
        patch_source(colors)
        print("patched HAND_SPECS; re-run without --apply to check")
        return
    colors = {}
    problems = check(colors)
    for nm in hm.HAND_SPECS:
        s = hm.HAND_SPECS[nm]
        wh, ws, wv = cv_hsv(s["wall_color"])
        fh = floor_hue(s)
        print(f"{nm:14s} wall H={wh:5.0f} S={ws:.2f} V={wv:.2f} {s['wall_material']:24s} "
              f"floor {'gray' if fh is None else f'H={fh:.0f}'} {s['floor_material']:14s} "
              f"{s['background']:24s} lum={s['luminosity']}")
    print("\nOK" if not problems else "\nPROBLEMS:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    main()
