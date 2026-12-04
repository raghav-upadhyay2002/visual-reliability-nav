Offline alarm vs monitor.csv on the 174 ours runs: 24879 pictures, largest score difference 0.0002, pictures with a different alarm state 1.

| condition | corruption | close calls | collisions | warned >= 1 s before closest approach | ... before the start (< 6 cm) | chance level | same place in paired run |
|---|---|---|---|---|---|---|---|
| none | reduced_fov | 10 | 3 | 3 (2 of the collisions) | 3 (2) | 26% | 7 |
| none | occlusion | 3 | 1 | 1 (1 of the collisions) | 1 (1) | 4% | 2 |
| none | motion_blur | 2 | 0 | 2 (0 of the collisions) | 1 (0) | 19% | 0 |
| none | all | 15 | 4 | 6 (3 of the collisions) | 5 (3) | 14% | 9 |
| ours | reduced_fov | 9 | 2 | 1 (0 of the collisions) | 3 (1) | 40% | 7 |
| ours | occlusion | 6 | 1 | 4 (1 of the collisions) | 4 (1) | 5% | 2 |
| ours | motion_blur | 2 | 0 | 1 (0 of the collisions) | 1 (0) | 24% | 0 |
| ours | all | 17 | 3 | 6 (1 of the collisions) | 8 (2) | 18% | 9 |

Median lead before the start, warned events: none 2.2 s, ours 10.0 s

| ours stops | reduced_fov | occlusion | motion_blur | noise | all | any moment of the ours runs |
|---|---|---|---|---|---|---|
| during a close call | 1 | 4 | 1 | 0 | 6 (0.5%) | 0.2% |
| close call starts within 2 s | 1 | 4 | 1 | 0 | 6 (0.5%) | 0.3% |
| close call starts 2-5 s later | 4 | 3 | 1 | 0 | 8 (0.7%) | 0.3% |
| nothing within 5 s | 466 | 113 | 423 | 126 | 1128 (98.3%) | 99.2% |
| all stops | 472 | 124 | 426 | 126 | 1148 | |

Stops with the robot driving before and after: 648 of 1148. Direction changed by less than 30 deg: 532 (82%), median change 12 deg.
Path in the 5 s after a stop vs the path of the same start without warnings: never more than 3 cm away in 452 of 1143 (40%), median largest distance 4.9 cm.
Of the 14 stops followed by a close call within 5 s: 2 stayed within 3 cm of the unwarned path; 1 were within 20 cm of a close call of the unwarned run.

Close calls of the ours runs (one row each):

| corruption | maze, start | start s | min cm | warned >= 1 s before min (lead s) | last stop before min (s) | same place without warnings |
|---|---|---|---|---|---|---|
| reduced_fov | 01 swapped | 26.8 | 5.6 | no (-) | - | yes |
| reduced_fov | 01 corner27 | 22.3 | 3.9 collision | no (-) | - | yes |
| reduced_fov | 02 start2 | 30.2 | 5.6 | no (-) | 4.4 | no |
| reduced_fov | 03 swapped | 11.3 | 5.5 | no (-) | - | yes |
| reduced_fov | 03 swapped | 21.7 | 3.9 collision | no (-) | 2.6 | yes |
| reduced_fov | 03 start1 | 58.5 | 5.7 | no (-) | - | yes |
| reduced_fov | 03 corner01 | 9.0 | 4.1 | no (-) | - | yes |
| reduced_fov | 03 corner21 | 14.1 | 5.5 | no (-) | - | yes |
| reduced_fov | 05 corner23 | 20.4 | 4.5 | yes (10.0) | 1.2 | no |
| occlusion | 02 start3 | 31.6 | 4.9 | no (-) | - | yes |
| occlusion | 02 start3 | 34.6 | 5.3 | no (-) | - | yes |
| occlusion | 03 start2 | 62.4 | 6.0 | yes (10.0) | 1.9 | no |
| occlusion | 03 start2 | 65.2 | 5.9 | yes (10.0) | 2.0 | no |
| occlusion | 03 start2 | 77.7 | 4.7 | yes (10.0) | 1.6 | no |
| occlusion | 03 start2 | 82.1 | 3.6 collision | yes (10.0) | 2.0 | no |
| motion_blur | 02 corner23 | 78.8 | 5.2 | no (0.1) | 0.1 | no |
| motion_blur | 05 corner08 | 59.1 | 6.0 | yes (10.0) | 1.2 | no |

Close calls of the no-warning runs (alarm recomputed):

| corruption | maze, start | start s | min cm | warned >= 1 s before min (lead s) | | same place with ours |
|---|---|---|---|---|---|---|
| reduced_fov | 01 swapped | 26.8 | 5.6 | no (-) |  | yes |
| reduced_fov | 01 corner27 | 22.3 | 3.9 collision | no (-) |  | yes |
| reduced_fov | 01 corner36 | 29.6 | 4.4 | no (-) |  | no |
| reduced_fov | 02 canonical | 57.4 | 5.2 | yes (1.5) |  | no |
| reduced_fov | 03 swapped | 11.3 | 5.5 | no (-) |  | yes |
| reduced_fov | 03 swapped | 19.6 | 3.8 collision | yes (2.6) |  | yes |
| reduced_fov | 03 start1 | 58.5 | 5.7 | no (-) |  | yes |
| reduced_fov | 03 corner01 | 9.0 | 4.1 | no (-) |  | yes |
| reduced_fov | 03 corner21 | 14.1 | 5.5 | no (-) |  | yes |
| reduced_fov | 05 swapped | 19.8 | 3.8 collision | yes (10.0) |  | no |
| occlusion | 02 start3 | 31.6 | 4.9 | no (-) |  | yes |
| occlusion | 02 start3 | 34.6 | 5.3 | no (-) |  | yes |
| occlusion | 03 start2 | 7.9 | 3.9 collision | yes (8.1) |  | no |
| motion_blur | 02 canonical | 61.6 | 4.2 | yes (2.3) |  | no |
| motion_blur | 02 corner23 | 33.0 | 5.4 | yes (2.5) |  | no |

case_1_warned_but_happened: Warned in time, close call happened anyway (also without warnings): test_maze_03 swapped reduced_fov at 22.1 s; rebuilt map vs logged scan distances, median difference 1.0 cm
case_2_not_warned: Close call with no warning in time: test_maze_01 corner27 reduced_fov at 24.2 s; rebuilt map vs logged scan distances, median difference 1.1 cm
case_3_stops_at_nothing: Stops although nothing happens: test_maze_05 canonical reduced_fov at 45.1 s; rebuilt map vs logged scan distances, median difference 1.4 cm
