"""Trains a neural cellular automaton (after Mordvintsev and others, "Growing Neural Cellular Automata") that makes a symbol out of noise around one seed.

  python3 train_neural.py NAME [ROUNDS]      NAME: anything that symbols.find knows, as owl or hourglass   -> neural/NAME.npz, for automata.grown
One network and one core for each; the same seed gives the same network.
"""
import os
import sys
import time
import zlib

import numpy as np
import torch
import torch.nn.functional as F

import film  # noqa: F401
import automata
import symbols
from forms import many
from rng import Rng

SIZE, CHANNELS, HIDDEN, NOISE, BATCH, POOL = 40, 12, 56, .5, 4, 64


def target(name, r):
    p = symbols.figure(symbols.find(name, r), r, 1500).points[:, :2]
    k = np.round((p * .84 + 1) / 2 * (SIZE - 1)).astype(int).clip(0, SIZE - 1)
    x = np.zeros((SIZE, SIZE), np.float32)
    np.add.at(x, (k[:, 1], k[:, 0]), 1)
    return torch.tensor(np.minimum(1, x / 1.5))


def main():
    name, rounds = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2500
    torch.set_num_threads(1)
    r = Rng(zlib.crc32(name.encode()))
    draw = lambda *shape: torch.tensor(many(r, *shape), dtype=torch.float32)
    want = target(name, r)
    dx = torch.tensor(np.outer([1, 2, 1], [-1, 0, 1]) / 8, dtype=torch.float32)
    lap = torch.tensor(np.array([[1, 2, 1], [2, -12, 2], [1, 2, 1]]) / 16, dtype=torch.float32)
    look = torch.stack([dx, dx.T, lap]).flip(1, 2)[:, None].repeat(CHANNELS, 1, 1, 1)       # scipy.ndimage.convolve turns its kernel round
    look = look.reshape(CHANNELS, 3, 3, 3).transpose(0, 1).reshape(3 * CHANNELS, 1, 3, 3)
    a = ((draw(4 * CHANNELS, HIDDEN) - .5) * 2 * (6 / (4 * CHANNELS + HIDDEN)) ** .5).requires_grad_()
    a0, b = torch.zeros(HIDDEN, requires_grad=True), torch.zeros(HIDDEN, CHANNELS, requires_grad=True)
    best = torch.optim.Adam([a, a0, b], 2e-3)
    slower = torch.optim.lr_scheduler.MultiStepLR(best, [rounds // 2, rounds * 4 // 5], .3)
    dice = torch.Generator().manual_seed(r.below(1 << 31))    # torch's own, only for which cells act

    def begin(n):
        x = (torch.rand(n, CHANNELS, SIZE, SIZE, generator=dice) - .5) * NOISE
        x[:, 3:, SIZE // 2, SIZE // 2] = 1
        return x
    kept, told, began = begin(POOL), time.time(), time.time()
    for k in range(rounds):
        i = torch.tensor([r.below(POOL) for _ in range(BATCH)]).unique()
        x = kept[i].clone()
        x[0] = begin(1)[0]
        for _ in range(48 + r.below(33)):
            groups = F.conv2d(x.repeat(1, 3, 1, 1), look, padding=1, groups=3 * CHANNELS)
            y = torch.cat([x, groups], 1).permute(0, 2, 3, 1)
            y = (F.relu(y @ a + a0) @ b).permute(0, 3, 1, 2)
            x = x + y * (torch.rand(len(x), 1, SIZE, SIZE, generator=dice) < .5)
        loss = ((x[:, 0] - want) ** 2).mean() + 1e-3 * (x.abs() - 2).clamp(min=0).pow(2).mean()
        best.zero_grad()
        loss.backward()
        for p in (a, a0, b):
            p.grad /= p.grad.norm() + 1e-8
        best.step()
        slower.step()
        kept[i] = x.detach().clamp(-4, 4)
        if time.time() - told > 60 or k + 1 == rounds or k == 9:
            told = time.time()
            print(f"{name}: {k + 1}/{rounds}, error {loss.item():.4f} (empty picture {want.pow(2).mean():.4f}), {told - began:.0f} s used, about {(told - began) / (k + 1) * (rounds - k - 1):.0f} s left", flush=True)
    out = os.path.join(os.environ.get("BATCHLI_OUTPUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "neural")), name + ".npz")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    part = os.path.join(os.path.dirname(out), f".{name}.{os.getpid()}.part")          # (a film that is drawn now sees the old network or the whole new one)
    with open(part, "wb") as f:
        np.savez_compressed(f, version=automata.VERSION, a=a.detach().numpy().astype(np.float16), a0=a0.detach().numpy().astype(np.float16), b=b.detach().numpy().astype(np.float16), size=SIZE, noise=NOISE, error=loss.item())
    os.replace(part, out)
    print(out)


if __name__ == "__main__":
    main()
