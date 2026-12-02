"""Final, honest score: the trained network on the 5 test mazes it has never seen.

The test pictures live in test_data/<maze>/ (collected with NAV_COLLECT=test). They were never used
for training or for choosing the best epoch, so this is the number to report.

Run from the project folder:
    python network/evaluate.py

Prints the wall IoU of every test maze and their average, then saves:
    network/test_examples_full.png   rows of: camera picture | true mask | predicted mask (from all test mazes)
"""

import os

import numpy as np
import torch

import network
from network import HERE, PROJECT, WallNet, load_maze, predict, save_examples, wall_iou

MODEL = os.path.join(HERE, 'wall_net_full.pt')
network.DATA = os.path.join(PROJECT, 'test_data')     # load_maze reads from test_data/ instead of data/


def main():
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print('device:', device)
    net = WallNet(pretrained=False).to(device)          # the weights come from our own file, no download
    net.load_state_dict(torch.load(MODEL, map_location=device))

    mazes = sorted(os.listdir(network.DATA))
    all_pictures, all_walls, scores = [], [], []
    for maze in mazes:
        pictures, walls = load_maze(maze)
        score = wall_iou(predict(net, pictures, device), walls)
        print(f'{maze}: wall IoU {score:.3f}')
        scores.append(score)
        all_pictures.append(pictures)
        all_walls.append(walls)

    print(f'average over {len(mazes)} test mazes: {np.mean(scores):.3f}  (goal: 0.90 or more)')
    all_pictures, all_walls = np.concatenate(all_pictures), np.concatenate(all_walls)
    save_examples(all_pictures, all_walls, predict(net, all_pictures, device),
                  os.path.join(HERE, 'test_examples_full.png'), count=10)
    print('saved network/test_examples_full.png')


if __name__ == '__main__':
    main()
