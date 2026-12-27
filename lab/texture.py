"""Oriented uniform local binary patterns with triangular pooling."""

from functools import lru_cache

import numpy as np

from features import norm
from spatial import layout


@lru_cache(None)
def codes():
    idx = np.arange(256)
    bits = (idx[:, None] >> np.arange(8)) & 1
    uniform = (bits != np.roll(bits, 1, axis=1)).sum(1) <= 2
    lut = np.full(256, 58, np.uint8)
    lut[uniform] = np.arange(58)
    rev = bits[:, (4 - np.arange(8)) % 8] @ (1 << np.arange(8))
    return lut, np.r_[lut[rev[uniform]], 58]


def permutation(side):
    return (
        np.arange(side * side * 59)
        .reshape(side, side, 59)[:, ::-1, codes()[1]]
        .reshape(-1)
    )


def patterns(im, side, radius):
    lut, _ = codes()
    r = radius
    z = np.pad(im.astype("i"), ((0, 0), (r + 1, r + 1), (r + 1, r + 1)), mode="reflect")
    z = z[:, 2:] + 2 * z[:, 1:-1] + z[:, :-2]
    z = z[:, :, 2:] + 2 * z[:, :, 1:-1] + z[:, :, :-2]
    c = z[:, r : r + 48, r : r + 48]
    idx = np.zeros_like(im)
    for i, (y, x) in enumerate(
        [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]
    ):
        oy = r + y * r
        ox = r + x * r
        idx |= (z[:, oy : oy + 48, ox : ox + 48] >= c).astype(np.uint8) << i
    h = np.zeros((im.size, 59), np.float32)
    h[np.arange(im.size), lut[idx.ravel()]] = 1
    w, weight, _ = layout(side, 16)
    u = (w @ h.reshape(len(im), 48, -1)).reshape(len(im), side, 48, 59)
    return (norm(np.sqrt(w @ u)) * weight[None, :, :, None]).reshape(len(im), -1)


def pattern_data(im, side, r):
    x = np.empty((len(im), side * side * 59), np.float32)
    for i in range(0, len(im), 32):
        x[i : i + 32] = patterns(im[i : i + 32], side, r)
    return x


if __name__ == "__main__":
    from experiments.ablate import sharp
    from experiments.explore import evaluate
    from mirror2 import cache, data, log, score, split

    test, _ = data(False)
    im, y = split(*data(True), test)
    base = (
        np.load(cache / "base-dev.npz")["scores"]
        + np.load(cache / "sharp-1-dev.npz")["scores"]
    ) * 0.5
    for side, r in [(5, 2), (5, 1), (4, 3)]:
        p = permutation(side)
        x = pattern_data(im, side, r)
        assert np.allclose(x[:4, p], patterns(im[:4, :, ::-1], side, r), atol=1e-5)
        c = x[3000:].mean(0)
        x = norm(x - (c + c[p]) * 0.5)
        s = evaluate(x, p, y, fn=sharp, alpha=0.12)
        log("dev", side, r, score(y[:3000], s))
        np.savez(cache / f"t{side}-{r}-dev.npz", scores=s, y=y[:3000])
        log("combined", score(y[:3000], (s + base * 3) * 0.25))
        del x
