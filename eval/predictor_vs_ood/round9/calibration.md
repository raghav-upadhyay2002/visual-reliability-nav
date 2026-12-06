| model (fold) | mazes | relative threshold | starts per driving min, relative | alarm on | round-8 fixed threshold | starts per driving min, fixed | alarm on |
|---|---|---|---|---|---|---|---|
| 0 | 01, 08, 18 | 0.2014 | 1.52 | 5% | 0.2847 | 1.48 | 11% |
| 1 | 02, 04, 09 | 0.1753 | 1.54 | 6% | 0.8815 | 1.50 | 4% |
| 2 | 05, 06, 10 | 0.0067 | 1.48 | 6% | 0.0075 | 1.48 | 8% |
| 3 | 11, 12, 16 | 0.2497 | 1.52 | 3% | 0.9911 | 1.52 | 2% |
| 4 | 13, 14, 20 | 0.1730 | 1.51 | 4% | 0.2291 | 1.51 | 6% |
| all | 15 mazes | - | 1.51 | 5% | - | 1.50 | 6% |

Warnings started per driving minute on each of the 15 train/val mazes (5 runs x 3 corruptions each); spread = max / min over the mazes:

| rule | 01 | 08 | 18 | 02 | 04 | 09 | 05 | 06 | 10 | 11 | 12 | 16 | 13 | 14 | 20 | max / min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| relative | 2.2 | 0.5 | 1.2 | 4.4 | 3.4 | 0.1 | 0.2 | 1.2 | 3.3 | 0.2 | 2.6 | 2.7 | 1.4 | 1.1 | 2.2 | 32.6 |
| fixed | 2.2 | 0.4 | 1.3 | 6.0 | 2.5 | 0.0 | 0.2 | 1.1 | 3.4 | 3.3 | 0.0 | 0.0 | 1.0 | 1.5 | 2.0 | inf |
