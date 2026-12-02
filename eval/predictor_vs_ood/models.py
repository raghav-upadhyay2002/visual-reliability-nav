"""Small PyTorch networks. Pictures are 3 x 48 x 64 (uint8 on the GPU, scaled to 0..1 here)."""

import torch
import torch.nn as nn
import torch.nn.functional as F

SIGNAL_DIM = 8 * 4          # 8 time steps x (left_cmd, right_cmd, wall_ahead, wall_share)


def to_float(images_u8):
    """N x 48 x 64 x 3 uint8 (GPU) -> N x 3 x 48 x 64 float in 0..1"""
    return images_u8.permute(0, 3, 1, 2).float() / 255.0


def prepare_signals(signals):
    """N x 8 x 4 raw -> N x 32 roughly in -1..1 (wheel commands are up to +-6.3 rad/s, wall_share up to ~0.4)"""
    scale = torch.tensor([1 / 6.3, 1 / 6.3, 1.0, 2.5], device=signals.device)
    return (signals * scale).reshape(len(signals), -1)


def conv_stack(channels=(16, 32, 64, 64)):
    layers, c_in = [], 3
    for c_out in channels:
        layers += [nn.Conv2d(c_in, c_out, 3, stride=2, padding=1), nn.BatchNorm2d(c_out), nn.ReLU()]
        c_in = c_out
    return nn.Sequential(*layers)          # 48 x 64 -> 3 x 4


class PictureNet(nn.Module):
    """'Ours': picture (+ optional robot signals) -> one logit = danger of a collision / close call soon."""

    def __init__(self, use_signals):
        super().__init__()
        self.use_signals = use_signals
        self.conv = conv_stack()
        self.picture_fc = nn.Sequential(nn.Flatten(), nn.Dropout(0.3), nn.Linear(64 * 3 * 4, 64), nn.ReLU())
        if use_signals:
            self.signal_fc = nn.Sequential(nn.Linear(SIGNAL_DIM, 32), nn.ReLU())
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(64 + (32 if use_signals else 0), 1))

    def forward(self, images, signals=None):
        h = self.picture_fc(self.conv(images))
        if self.use_signals:
            h = torch.cat([h, self.signal_fc(signals)], dim=1)
        return self.head(h).squeeze(1)


class Decoder(nn.Module):
    def __init__(self, latent):
        super().__init__()
        self.fc = nn.Linear(latent, 64 * 3 * 4)
        self.net = nn.Sequential(
            nn.ConvTranspose2d(64, 64, 4, 2, 1), nn.ReLU(),     # 6 x 8
            nn.ConvTranspose2d(64, 32, 4, 2, 1), nn.ReLU(),     # 12 x 16
            nn.ConvTranspose2d(32, 16, 4, 2, 1), nn.ReLU(),     # 24 x 32
            nn.ConvTranspose2d(16, 3, 4, 2, 1))                 # 48 x 64

    def forward(self, z):
        return self.net(self.fc(z).view(-1, 64, 3, 4))          # logits


class AutoEncoder(nn.Module):
    """OOD-AE: score = reconstruction error (mean squared error per picture)."""

    def __init__(self, latent=64):
        super().__init__()
        self.encoder = nn.Sequential(conv_stack(), nn.Flatten(), nn.Linear(64 * 3 * 4, latent))
        self.decoder = Decoder(latent)

    def forward(self, x):
        return torch.sigmoid(self.decoder(self.encoder(x)))

    def score(self, x):
        return ((self(x) - x) ** 2).mean(dim=(1, 2, 3))


class VIB(nn.Module):
    """OOD-KL: variational information bottleneck network. Encoder -> Gaussian z (32 numbers) -> decoder
    rebuilds the picture. Trained with  reconstruction + beta * KL(q(z|x) || N(0, I)).
    Score = that KL for the picture (how much 'information' the picture needs beyond what clean pictures need)."""

    def __init__(self, latent=32):
        super().__init__()
        self.encoder = nn.Sequential(conv_stack(), nn.Flatten(), nn.Linear(64 * 3 * 4, 2 * latent))
        self.decoder = Decoder(latent)
        self.latent = latent

    def kl(self, mu, logvar):
        return 0.5 * (mu ** 2 + logvar.exp() - 1 - logvar).sum(dim=1)

    def loss(self, x, beta=1.0):
        mu, logvar = self.encoder(x).chunk(2, dim=1)
        z = mu + torch.randn_like(mu) * (0.5 * logvar).exp()
        recon = F.binary_cross_entropy_with_logits(self.decoder(z), x, reduction='none').sum(dim=(1, 2, 3))
        return (recon + beta * self.kl(mu, logvar)).mean()

    def score(self, x):
        mu, logvar = self.encoder(x).chunk(2, dim=1)
        return self.kl(mu, logvar)
