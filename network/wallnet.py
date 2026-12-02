"""The wall-finding network: camera picture in, wall map out.

DeepLabV3 with a MobileNetV3 backbone (from torchvision). The backbone already learned to see shapes on millions of
real photos (ImageNet); we teach it only "wall or not wall". It won a comparison of 4 networks (plain stack, small
U-Net, LR-ASPP, DeepLabV3).

Used by the robot (load_trained, to_tensor), train.py and evaluate.py.
"""

import os

import cv2
import numpy as np
import torch
import torch.nn as nn
from torchvision.models import MobileNet_V3_Large_Weights
from torchvision.models.segmentation import deeplabv3_mobilenet_v3_large

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PROJECT, 'data')
HERE = os.path.join(PROJECT, 'network')
MODEL = os.path.join(HERE, 'wall_net_full.pt')     # the network the robot uses


def load_maze(maze, data=DATA):
    """All pictures and masks of one maze as two arrays:
    pictures (N, 192, 256, 3) and walls (N, 192, 256), where wall = 1 and not-wall = 0."""
    folder = os.path.join(data, maze)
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


def load_trained(device):
    """The trained network, ready to use (the weights come from our own file, no download)."""
    net = WallNet(pretrained=False).to(device)
    net.load_state_dict(torch.load(MODEL, map_location=device))
    net.eval()
    return net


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
