"""Round 4 helpers: frozen setup (eval/predictor_vs_ood/FROZEN_SETUP.md). Re-uses rounds 1-3 code and caches."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROUND3 = os.path.join(os.path.dirname(HERE), 'round3')
sys.path.insert(0, ROUND3)
import r3_common as r3                       # noqa: E402  (puts round 2 and round 1 on the path)

r2 = r3.r2
pv = r3.pv
CACHE4 = os.path.join(HERE, 'cache')
SCORES4 = os.path.join(CACHE4, 'scores')
MODELS4 = os.path.join(HERE, 'models')       # model weights (small); needed for the fresh test
SEEDS = r2.SEEDS
FROZEN = {'pic': 'pic_cc_H3', 'sig': 'sig_cc_H3'}      # close call within H = 3 s; the false-alarm window stays 2 s
LABEL_HORIZON = 3
BASES = ['random', 'blocked', 'corr_only', 'ood_vib', 'ood_ae', 'pic_cc_H3', 'sig_cc_H3']
SEEDED = ['random', 'ood_vib', 'ood_ae', 'pic_cc_H3', 'sig_cc_H3']
NAME = {'pic_cc_H3': 'Ours: picture only', 'sig_cc_H3': 'Ours: picture + signals'}
