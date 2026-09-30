import os
import glob
import time
import cv2
import numpy as np
import torch
import torch.nn as nn




#Load the pairs
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'learn_data')
HELD_OUT = ['learn_02']   # the unseen test world: never train on it, never collect training data in it
SIZE = (128, 96)          # train on half-size pictures: 4x fewer pixels, much faster

train_pictures, train_answers, val_pictures, val_answers = [], [], [], []
for folder in sorted(glob.glob(os.path.join(DATA_DIR, 'learn_*'))):
    name = os.path.basename(folder)
    if not os.path.isdir(folder):
        continue
    if name in HELD_OUT:
        print(name + ': skipped (held-out test world)')
        continue
    pictures, answers = [], []
    for rgb_path in sorted(glob.glob(os.path.join(folder, 'rgb', '*.png'))):
        label_path = os.path.join(folder, 'label', os.path.basename(rgb_path))
        img = cv2.resize(cv2.imread(rgb_path), SIZE, interpolation=cv2.INTER_AREA)
        lab = cv2.resize(cv2.imread(label_path, cv2.IMREAD_UNCHANGED), SIZE, interpolation=cv2.INTER_NEAREST)
        pictures.append(img)
        answers.append(lab)
    print(name + ':', len(pictures), 'pairs')
    # last 20% of each world is its check set
    n_train = int(0.8 * len(pictures))
    train_pictures += pictures[:n_train]
    train_answers += answers[:n_train]
    val_pictures += pictures[n_train:]
    val_answers += answers[n_train:]

x_train = torch.tensor(np.array(train_pictures), dtype=torch.float32).permute(0, 3, 1, 2) / 255.0
y_train = torch.tensor(np.array(train_answers), dtype=torch.long)
x_val = torch.tensor(np.array(val_pictures), dtype=torch.float32).permute(0, 3, 1, 2) / 255.0
y_val = torch.tensor(np.array(val_answers), dtype=torch.long)
print('pictures:', tuple(x_train.shape), ' answers:', tuple(y_train.shape))
print('train:', len(x_train), ' check:', len(x_val))


#The network
def block(c_in, c_out):
    return nn.Sequential(nn.Conv2d(c_in, c_out, 3, padding=1), nn.BatchNorm2d(c_out), nn.ReLU())

model = nn.Sequential(
    block(3, 16), nn.MaxPool2d(2),       # 128x96 -> 64x48
    block(16, 32), nn.MaxPool2d(2),      # -> 32x24
    block(32, 64), nn.MaxPool2d(2),      # -> 16x12
    block(64, 64),
    nn.Upsample(scale_factor=8, mode='bilinear', align_corners=False),   # back to 128x96
    block(64, 16),
    nn.Conv2d(16, 2, 1),                 # 2 scores per pixel: floor, wall
)
print('network size:', sum(p.numel() for p in model.parameters()), 'numbers to learn')



#Training

loss_fn = nn.CrossEntropyLoss(ignore_index=255)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
EPOCHS = 15
BATCH = 16

def accuracy(pred, target):
    ok = target != 255
    return (pred[ok] == target[ok]).float().mean().item()

for epoch in range(EPOCHS):
    start = time.time()
    model.train()
    order = torch.randperm(len(x_train))
    for i in range(0, len(order), BATCH):
        idx = order[i:i + BATCH]
        scores = model(x_train[idx])
        loss = loss_fn(scores, y_train[idx])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    model.eval()
    with torch.no_grad():
        pred_val = model(x_val).argmax(dim=1)
    print(f'epoch {epoch + 1:2d}  loss {loss.item():.3f}  check accuracy {100 * accuracy(pred_val, y_val):.1f}%  ({time.time() - start:.0f}s)')


#save and look

torch.save(model.state_dict(), os.path.join(DATA_DIR, 'floor_wall_model.pt'))

colors = np.array([(0, 200, 0), (0, 0, 220)], dtype=np.uint8)   # floor green, wall red
rows = []
for k in [0, 25, 50, 75]:
    picture = (x_val[k].permute(1, 2, 0).numpy() * 255).astype(np.uint8)
    answer = colors[np.minimum(y_val[k].numpy(), 1)]
    guess = colors[pred_val[k].numpy()]
    rows.append(np.hstack([picture, answer, guess]))
cv2.imwrite(os.path.join(DATA_DIR, 'check_predictions.png'),
            cv2.resize(np.vstack(rows), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
print('saved the model and check_predictions.png in learn_data')