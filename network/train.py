"""Train the wall network: learn from the 12 train mazes, score on the 3 val mazes after every epoch.

The maze lists come from controllers/maze_robot/splits.json, so the test mazes are never touched here.
Needs the pictures in data/ (collect them with NAV_COLLECT=1, see docs/ROBOT.md).

Run from the project folder:
    python network/train.py

Every time the average val score beats the best so far, it saves:
    network/wall_net_full.pt     the best network so far (overwrites the one in git)
    network/val_examples.png     rows of: camera picture | true mask | predicted mask (from all 3 val mazes)
"""

import json
import os

import numpy as np
import torch
import torch.nn as nn

from wallnet import HERE, MODEL, PROJECT, WallNet, load_maze, predict, save_examples, to_tensor, wall_iou

EPOCHS = 20
BATCH_SIZE = 16
LEARNING_RATE = 0.001     # starts here and slowly drops to almost 0 by the last epoch


def augment(x, y):
    """Make every training picture look new, so the network learns wall SHAPES instead of
    remembering "this colour was wall". The mask y is only mirrored, never recoloured.
      - mirror half of the pictures left-right
      - shuffle the colour channels (a blue wall can become green or red)
      - make each colour channel a bit stronger or weaker, and the whole picture brighter or darker"""
    flip = torch.rand(len(x)) < 0.5
    x[flip], y[flip] = x[flip].flip(3), y[flip].flip(3)
    for i in range(len(x)):
        x[i] = x[i][torch.randperm(3)]
    gain = torch.empty(len(x), 3, 1, 1).uniform_(0.6, 1.4)
    brightness = torch.empty(len(x), 1, 1, 1).uniform_(-0.15, 0.15)
    x = (x * gain + brightness).clamp(0, 1)
    return x, y


def main():
    torch.manual_seed(0)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print('device:', device)

    splits = json.load(open(os.path.join(PROJECT, 'controllers', 'maze_robot', 'splits.json')))
    print('train mazes:', len(splits['train']), '  val mazes:', splits['val'])

    # ---- data ----
    train = [load_maze(m) for m in splits['train']]
    train_pictures = np.concatenate([p for p, _ in train])
    train_walls = np.concatenate([w for _, w in train])
    val = {m: load_maze(m) for m in splits['val']}
    print(f'{len(train_pictures)} training pictures')

    # ---- network, loss, optimiser, learning-rate schedule ----
    net = WallNet().to(device)
    loss_function = nn.BCEWithLogitsLoss()
    optimiser = torch.optim.Adam(net.parameters(), lr=LEARNING_RATE)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, T_max=EPOCHS)   # lr: 0.001 -> ~0, smoothly

    # ---- training ----
    best_score, best_epoch = -1.0, 0
    for epoch in range(1, EPOCHS + 1):
        net.train()
        order = torch.randperm(len(train_pictures)).numpy()
        total_loss = 0.0
        for i in range(0, len(order), BATCH_SIZE):
            batch = order[i:i + BATCH_SIZE]
            x = to_tensor(train_pictures[batch])
            y = torch.from_numpy(train_walls[batch]).float().unsqueeze(1)
            x, y = augment(x, y)
            x, y = x.to(device), y.to(device)
            loss = loss_function(net(x), y)
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
            total_loss += loss.item() * len(batch)
        schedule.step()

        # score every val maze separately, then their average
        scores = {m: wall_iou(predict(net, pictures, device), walls) for m, (pictures, walls) in val.items()}
        average = sum(scores.values()) / len(scores)
        each = '  '.join(f'{m[-2:]}: {s:.3f}' for m, s in scores.items())
        line = f'epoch {epoch:2d}   loss {total_loss / len(order):.4f}   val IoU  {each}   average {average:.3f}'

        if average > best_score:            # new best: keep this network
            best_score, best_epoch = average, epoch
            torch.save(net.state_dict(), MODEL)
            all_pictures = np.concatenate([p for p, _ in val.values()])
            all_walls = np.concatenate([w for _, w in val.values()])
            save_examples(all_pictures, all_walls, predict(net, all_pictures, device),
                          os.path.join(HERE, 'val_examples.png'), count=9)
            line += '   <- best so far, saved'
        print(line)

    print(f'best average val wall IoU: {best_score:.3f} at epoch {best_epoch}  (goal: 0.90 or more)')
    print('saved network/wall_net_full.pt and network/val_examples.png')


if __name__ == '__main__':
    main()
