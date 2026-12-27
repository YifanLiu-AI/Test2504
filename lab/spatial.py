"""Locally normalized signed gradients, with overlapping triangular windows."""

from functools import lru_cache

import numpy as np

from features import norm


@lru_cache(None)
def layout(side, bins):
    pos = (np.arange(48, dtype="f") + 0.5) * side / 48
    mid = np.arange(side, dtype="f") + 0.5
    window = np.maximum(1 - abs(pos[None, :] - mid[:, None]), 0)
    yy, xx = np.meshgrid(mid / side, mid / side, indexing="ij")
    # Smoothly suppress background, retain the brows and mouth.
    weight = np.exp(-2.5 * (xx - 0.5) ** 2 - 1.8 * (yy - 0.56) ** 2)
    idx = np.arange(side * side * bins).reshape(side, side, bins)
    perm = idx[:, ::-1, (bins // 2 - np.arange(bins)) % bins].reshape(-1)
    return window, weight, perm


def gradients(images):
    x = images.astype("f")
    z = np.pad(x, ((0, 0), (1, 1), (1, 1)), mode="reflect")
    dx = z[:, :, 2:] - z[:, :, :-2]
    dy = z[:, 2:, :] - z[:, :-2, :]
    return (
        dx[:, 2:] + 2 * dx[:, 1:-1] + dx[:, :-2],
        dy[:, :, 2:] + 2 * dy[:, :, 1:-1] + dy[:, :, :-2],
    )


def spatial(im, side=8, bins=16):
    dx, dy = gradients(im)
    mag = np.sqrt(np.hypot(dx, dy))
    ang = np.arctan2(dy, dx) * (bins / (2 * np.pi))
    lo = np.floor(ang).astype("i")
    frac = ang - lo
    ids = np.arange(im.size, dtype="i") * bins
    h = np.zeros(im.size * bins, dtype="f")
    h[ids + lo.ravel() % bins] = (mag * (1 - frac)).ravel()
    h[ids + (lo.ravel() + 1) % bins] = (mag * frac).ravel()
    window, weight, _ = layout(side, bins)
    h = h.reshape(len(im), 48, 48, bins)
    tmp = (window @ h.reshape(len(im), 48, -1)).reshape(len(im), side, 48, bins)
    v = window @ tmp
    return (norm(np.sqrt(v)) * weight[None, :, :, None]).reshape(len(im), -1)


def get(im, side, bins=16):
    a = np.empty((len(im), side * side * bins), "f")
    for i in range(0, len(a), 96):
        a[i : i + 96] = spatial(im[i : i + 96], side, bins)
    return a


def prepare(v, side, bins=16, dev=3000):
    perm = layout(side, bins)[2]
    mean = v[dev:].mean(0)
    center = (mean + mean[perm]) * 0.5
    return norm(v - center), center, perm
