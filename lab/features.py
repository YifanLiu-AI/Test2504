"""Spatial gradient and local texture descriptors, without neural features."""

import numpy as np


def norm(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-6)


def hist(index, weight, bins, cell):
    n = len(index)
    side = 48 // cell
    ids = (
        np.arange(n)[:, None, None] * side**2
        + np.arange(48)[None, :, None] // cell * side
        + np.arange(48)[None, None, :] // cell
    ) * bins
    h = np.bincount(
        (ids + index).ravel(),
        weights=None if weight is None else weight.ravel(),
        minlength=n * side**2 * bins,
    ).reshape(n, side, side, bins)
    return h.astype(np.float32)


def descriptors(images):
    x = images.astype(np.float32)
    z = np.pad(x, ((0, 0), (1, 1), (1, 1)), mode="edge")
    around = [
        z[:, 1 + dy : 49 + dy, 1 + dx : 49 + dx]
        for dy, dx in [
            (0, 1),
            (1, 1),
            (1, 0),
            (1, -1),
            (0, -1),
            (-1, -1),
            (-1, 0),
            (-1, 1),
        ]
    ]
    dx = around[0] - around[4]
    dy = around[2] - around[6]
    mag = np.hypot(dx, dy)
    angle = (np.arctan2(dy, dx) * (8 / np.pi)) % 16
    lo = angle.astype(np.int32)
    frac = angle - lo
    h = hist(lo % 16, mag * (1 - frac), 16, 6) + hist((lo + 1) % 16, mag * frac, 16, 6)
    folded = h[..., :8] + h[..., 8:]
    hog = norm(np.sqrt(norm(folded)).reshape(len(x), -1))
    signed = norm(np.sqrt(norm(h)).reshape(len(x), -1))
    bits = [v >= x for v in around]
    trans = sum(b != bits[i - 1] for i, b in enumerate(bits))
    lbp = np.where(trans <= 2, sum(bits), 9)
    tex = norm(np.sqrt(hist(lbp, None, 10, 6)).reshape(len(x), -1))
    return hog, np.concatenate([hog, signed, tex * 0.7], axis=1)


def extract(x):
    return tuple(
        np.concatenate(a)
        for a in zip(*(descriptors(x[i : i + 192]) for i in range(0, len(x), 192)))
    )
