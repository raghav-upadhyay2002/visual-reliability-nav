import os
import glob
import time
import cv2
import numpy as np
import torch
import torch.nn as nn
from torchvision.models import MobileNet_V3_Large_Weights
from torchvision.models.segmentation import lraspp_mobilenet_v3_large




#Load the pairs
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'learn_data')
HELD_OUT = ['learn_02']   # the unseen test world: never train on it, never collect training data in it
SKIP = os.environ.get('TRAIN_SKIP', '').split(',')                       # worlds to leave out completely
MODEL_NAME = os.environ.get('MODEL_NAME', 'floor_wall_mobilenet.pt')     # file name to save the network as
SIZE = (128, 96)          # train on half-size pictures: 4x fewer pixels, much faster

train_pictures, train_answers, val_pictures, val_answers = [], [], [], []
test_pictures, test_answers = [], []
for folder in sorted(glob.glob(os.path.join(DATA_DIR, 'learn_*'))):
    name = os.path.basename(folder)
    if not os.path.isdir(folder):
        continue
    if name in SKIP:
        print(name + ': skipped')
        continue
    pictures, answers = [], []
    for rgb_path in sorted(glob.glob(os.path.join(folder, 'rgb', '*.png'))):
        label_path = os.path.join(folder, 'label', os.path.basename(rgb_path))
        img = cv2.resize(cv2.imread(rgb_path), SIZE, interpolation=cv2.INTER_AREA)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        lab =cv2.resize(cv2.imread(label_path, cv2.IMREAD_UNCHANGED), SIZE, interpolation=cv2.INTER_NEAREST)
        pictures.append(img)
        answers.append(lab)
    if name in HELD_OUT:
        test_pictures += pictures
        test_answers += answers
        print(name + ':', len(pictures), 'pairs -> TEST ONLY (never trained on)')
        continue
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
x_test = torch.tensor(np.array(test_pictures), dtype=torch.float32).permute(0, 3, 1, 2) / 255.0
y_test = torch.tensor(np.array(test_answers), dtype=torch.long)
print('pictures:', tuple(x_train.shape), ' answers:', tuple(y_train.shape))
print('train:', len(x_train), ' check:', len(x_val), ' test:', len(x_test))


#The network
model = lraspp_mobilenet_v3_large(weights=None, weights_backbone=MobileNet_V3_Large_Weights.IMAGENET1K_V1, num_classes=2)
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
print('network size:', sum(p.numel() for p in model.parameters()), 'numbers to learn')

def predict_scores(x):
    return model((x - MEAN) / STD)['out']

def predict(x):
    model.eval()
    with torch.no_grad():
        return torch.cat([predict_scores(x[i:i + 32]).argmax(dim=1) for i in range(0, len(x), 32)])



#Training

loss_fn = nn.CrossEntropyLoss(ignore_index=255)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
EPOCHS = 6
BATCH = 16

def accuracy(pred, target):
    ok = target != 255
    return (pred[ok] == target[ok]).float().mean().item()

def augment(x, y):
    x = x[:, torch.randperm(3)]
    gray = x.mean(dim=1, keepdim=True).expand_as(x)
    make_gray = torch.rand(x.shape[0], 1, 1, 1) < 0.3
    x = torch.where(make_gray, gray, x)
    if torch.rand(1).item() < 0.5:
        x, y = x.flip(3), y.flip(2)
    return x, y

for epoch in range(EPOCHS):
    start = time.time()
    model.train()
    order = torch.randperm(len(x_train))
    for i in range(0, len(order), BATCH):
        idx = order[i:i + BATCH]
        xb, yb = augment(x_train[idx], y_train[idx])
        loss = loss_fn(predict_scores(xb), yb)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    pred_val = predict(x_val)
    print(f'epoch {epoch + 1:2d}  loss {loss.item():.3f}  check accuracy {100 * accuracy(pred_val, y_val):.1f}%  ({time.time() - start:.0f}s)')


#save and look

pred_test = predict(x_test)
floor_as_wall = (pred_test[y_test == 0] == 1).float().mean().item()
print(f'TEST on {HELD_OUT}: accuracy {100 * accuracy(pred_test, y_test):.1f}%   floor called wall {100 * floor_as_wall:.1f}%')

torch.save(model.state_dict(), os.path.join(DATA_DIR, MODEL_NAME))
colors = np.array([(0, 200, 0), (0, 0, 220)], dtype=np.uint8)
rows = []
for k in [0, 50, 100, 150]:
    picture = (x_test[k].permute(1, 2, 0).numpy() * 255).astype(np.uint8)[:, :, ::-1]
    answer = colors[np.minimum(y_test[k].numpy(), 1)]
    guess = colors[pred_test[k].numpy()]
    rows.append(np.hstack([picture, answer, guess]))
cv2.imwrite(os.path.join(DATA_DIR, 'check_predictions_learn02.png'),
            cv2.resize(np.vstack(rows), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
print('saved', MODEL_NAME, 'and check_predictions_learn02.png in learn_data')