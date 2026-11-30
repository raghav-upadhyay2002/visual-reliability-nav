"""Round 5 helpers: re-uses rounds 1-4 (frozen setup, FROZEN_SETUP.md)."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'round4'))
import r4_common as r4                       # noqa: E402  (puts rounds 1-3 on the path)

r2 = r4.r2
pv = r4.pv
CACHE5 = os.path.join(HERE, 'cache')
SCORES5 = os.path.join(CACHE5, 'scores')
MODELS5 = os.path.join(HERE, 'models')       # weights of the main-setting models (small); the closed loop and the fresh test load them
SEEDS = r4.SEEDS
MAIN_NAMES = ['pic_cc_H3', 'sig_cc_H3', 'ood_vib', 'ood_ae']
TOPUP = os.path.join(r4.pv.PROJECT, 'eval', 'results', 'nav_topup_2026-11-29')
