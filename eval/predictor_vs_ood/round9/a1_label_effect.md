# A1: labels at the end of runs that hit the time limit

- Old recordings: 700535 pictures, 446019 of them in 951 runs that ended by the time limit (all 240 s).
- Pictures in the last 3 s of those runs with no event seen: **5706** (0.81% of all pictures; 1440 in the three danger corruptions at severity 4-5, 0.97% of them). They were labelled "no close call", and 5688 of them were used as negatives. Fixed: they are now unusable (like pictures inside a close call).
- Events with a collision / close call in those last 3 s were seen, so their positive labels stay.

| models | evaluation | pictures | AUROC old mask | AUROC fixed mask | AUPRC old mask | AUPRC fixed mask |
|---|---|---|---|---|---|---|
| picture + signals, frozen (old labels) | all corruptions | 699534 / 693846 | 0.750 (0.717-0.776) | 0.749 (0.716-0.776) | 0.0144 (0.0099-0.0212) | 0.0145 (0.0099-0.0213) |
| picture + signals, frozen (old labels) | 3 danger corruptions, severity 4-5 | 147600 / 146166 | 0.778 (0.749-0.804) | 0.777 (0.748-0.803) | 0.0261 (0.0188-0.0330) | 0.0262 (0.0188-0.0330) |
| picture + signals, re-trained (fixed labels) | all corruptions | 699534 / 693846 | 0.758 (0.751-0.768) | 0.758 (0.750-0.767) | 0.0224 (0.0095-0.0424) | 0.0224 (0.0095-0.0424) |
| picture + signals, re-trained (fixed labels) | 3 danger corruptions, severity 4-5 | 147600 / 146166 | 0.793 (0.785-0.799) | 0.793 (0.784-0.798) | 0.0371 (0.0227-0.0614) | 0.0371 (0.0228-0.0614) |
| picture only, frozen (old labels) | all corruptions | 699534 / 693846 | 0.700 (0.663-0.718) | 0.700 (0.663-0.718) | 0.0150 (0.0071-0.0238) | 0.0150 (0.0071-0.0239) |
| picture only, frozen (old labels) | 3 danger corruptions, severity 4-5 | 147600 / 146166 | 0.732 (0.713-0.742) | 0.732 (0.712-0.742) | 0.0247 (0.0166-0.0340) | 0.0248 (0.0167-0.0341) |
| picture only, re-trained (fixed labels) | all corruptions | 699534 / 693846 | 0.667 (0.584-0.711) | 0.667 (0.584-0.711) | 0.0107 (0.0054-0.0192) | 0.0107 (0.0054-0.0192) |
| picture only, re-trained (fixed labels) | 3 danger corruptions, severity 4-5 | 147600 / 146166 | 0.716 (0.664-0.742) | 0.715 (0.663-0.741) | 0.0178 (0.0113-0.0274) | 0.0178 (0.0114-0.0275) |

AUROC / AUPRC: mean over the 5 test folds, then mean (min-max) over 5 seeds; picture score = 4-picture moving average, label = close call or collision within 3 s.
