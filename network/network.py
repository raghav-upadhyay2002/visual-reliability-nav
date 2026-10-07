"""Wall-finding network: camera picture in, wall map out.

The network is DeepLabV3 with a MobileNetV3 backbone (from torchvision). The backbone already
learned to see shapes on millions of real photos (ImageNet); we teach it only "wall or not wall".
It won a comparison of 4 networks (plain stack, small U-Net, LR-ASPP, DeepLabV3), see the notes below.

First test: train on 2 mazes, then check on a maze the network has never seen.

Run from the project folder:
    python network/network.py

It prints the loss and the test score every epoch, then saves:
    network/wall_net.pt         the trained network
    network/test_examples.png   rows of: camera picture | true mask | predicted mask

The first run downloads the pretrained backbone (about 20 MB) from pytorch.org.
"""

import os

import cv2
import numpy as np
import torch
import torch.nn as nn
from torchvision.models import MobileNet_V3_Large_Weights
from torchvision.models.segmentation import deeplabv3_mobilenet_v3_large

# ---- settings ----
TRAIN_MAZES = ['train_maze_01', 'train_maze_04']   # the network learns from these
TEST_MAZE = 'train_maze_02'                        # never used for learning, only for the score
EPOCHS = 20           # how many times the network sees every training picture
BATCH_SIZE = 16       # pictures per learning step
LEARNING_RATE = 0.001

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PROJECT, 'data')
HERE = os.path.join(PROJECT, 'network')


def load_maze(maze):
    """All pictures and masks of one maze as two arrays:
    pictures (N, 192, 256, 3) and walls (N, 192, 256), where wall = 1 and not-wall = 0."""
    folder = os.path.join(DATA, maze)
    names = sorted(os.listdir(os.path.join(folder, 'images')))
    pictures, walls = [], []
    for name in names:
        pictures.append(cv2.imread(os.path.join(folder, 'images', name)))                       # BGR, like Webots
        walls.append(cv2.imread(os.path.join(folder, 'masks', name), cv2.IMREAD_GRAYSCALE) // 255)  # 255 -> 1
    print(f'loaded {maze}: {len(names)} pictures')
    return np.array(pictures), np.array(walls)


def to_tensor(pictures):
    """(N, H, W, 3) uint8 numbers 0..255  ->  (N, 3, H, W) float numbers 0..1, the shape PyTorch wants."""
    return torch.from_numpy(pictures).permute(0, 3, 1, 2).float() / 255.0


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


class WallNet(nn.Module):
    """DeepLabV3 + MobileNetV3. Input: BGR pictures with numbers 0..1. Output: one score per pixel,
    above 0 means wall, below 0 means not wall."""

    def __init__(self, pretrained=True):
        super().__init__()
        backbone = MobileNet_V3_Large_Weights.IMAGENET1K_V1 if pretrained else None
        self.net = deeplabv3_mobilenet_v3_large(weights_backbone=backbone, num_classes=1, aux_loss=False)
        # the backbone was trained on RGB photos scaled with these ImageNet numbers, so we do the same
        self.register_buffer('mean', torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer('std', torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def forward(self, x):
        rgb = x.flip(1)                                   # BGR -> RGB
        return self.net((rgb - self.mean) / self.std)['out']


def wall_iou(predicted, true):
    """Overlap score of the wall areas: (pixels both call wall) / (pixels at least one calls wall). 1.0 = perfect."""
    both = np.logical_and(predicted == 1, true == 1).sum()
    either = np.logical_or(predicted == 1, true == 1).sum()
    return both / either


def predict(net, pictures, device):
    """Wall map (N, H, W) with 1 = wall, 0 = not wall, for a numpy array of pictures."""
    net.eval()
    results = []
    with torch.no_grad():
        for i in range(0, len(pictures), 64):
            scores = net(to_tensor(pictures[i:i + 64]).to(device))
            results.append((scores[:, 0] > 0).cpu().numpy().astype(np.uint8))
    return np.concatenate(results)


def save_examples(pictures, true_walls, predicted_walls, path, count=8):
    """One picture with `count` rows: camera picture | true mask | predicted mask."""
    rows = []
    for i in np.linspace(0, len(pictures) - 1, count).astype(int):
        true = cv2.cvtColor(true_walls[i] * 255, cv2.COLOR_GRAY2BGR)
        pred = cv2.cvtColor(predicted_walls[i] * 255, cv2.COLOR_GRAY2BGR)
        rows.append(np.hstack([pictures[i], true, pred]))
    cv2.imwrite(path, np.vstack(rows))


def main():
    torch.manual_seed(0)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print('device:', device)

    # ---- data ----
    train = [load_maze(m) for m in TRAIN_MAZES]
    train_pictures = np.concatenate([p for p, _ in train])
    train_walls = np.concatenate([w for _, w in train])
    test_pictures, test_walls = load_maze(TEST_MAZE)

    # ---- network, loss, optimiser ----
    net = WallNet().to(device)
    loss_function = nn.BCEWithLogitsLoss()      # how wrong the wall scores are, pixel by pixel
    optimiser = torch.optim.Adam(net.parameters(), lr=LEARNING_RATE)

    # ---- training ----
    for epoch in range(1, EPOCHS + 1):
        net.train()
        order = torch.randperm(len(train_pictures)).numpy()     # new random order every epoch
        total_loss = 0.0
        for i in range(0, len(order), BATCH_SIZE):
            batch = order[i:i + BATCH_SIZE]
            x = to_tensor(train_pictures[batch])
            y = torch.from_numpy(train_walls[batch]).float().unsqueeze(1)   # (B, 1, H, W)
            x, y = augment(x, y)
            x, y = x.to(device), y.to(device)
            loss = loss_function(net(x), y)
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
            total_loss += loss.item() * len(batch)

        test_iou = wall_iou(predict(net, test_pictures, device), test_walls)
        print(f'epoch {epoch:2d}   train loss {total_loss / len(order):.4f}   test wall IoU ({TEST_MAZE}) {test_iou:.3f}')

    # ---- save ----
    torch.save(net.state_dict(), os.path.join(HERE, 'wall_net.pt'))
    predicted = predict(net, test_pictures, device)
    save_examples(test_pictures, test_walls, predicted, os.path.join(HERE, 'test_examples.png'))
    print(f'final test wall IoU on {TEST_MAZE}: {wall_iou(predicted, test_walls):.3f}  (goal: 0.90 or more)')
    print('saved network/wall_net.pt and network/test_examples.png')


if __name__ == '__main__':
    main()
