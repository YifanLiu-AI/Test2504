"""Compact seven-class mirror kernel for the offline journal.

Train with NumPy and Pillow. The page ships quantized coefficients, without
training examples or lookup tables of individual faces. Run from lab/ after
fetch.py has verified the FER2013 shards. Use --dev to hold out 3,000 examples.
"""

import argparse
import base64
import json
from pathlib import Path

import numpy as np

from benchmark import labels, metrics
from classic import data, split
from mirror2 import log, solve
from multiscale import encode, order

CHANNELS = [("s6", 0.45), ("t52", 0.30), ("t41", 0.25)]
LINEAR = 0.20
ALPHA = 0.50
RANKS = [192, 128]
POWER = 0.25
TARGET = Path(__file__).resolve().parents[1] / "journal" / "vision" / "weights.js"


def coefficients(parts, y):
    """Solve the regularized mirror-averaged quadratic kernel in blocks."""
    n = len(y)
    prior = np.bincount(y, minlength=7).astype("f") / n
    gram = np.zeros((n, n), np.float32)
    for key, amount, x, _, _, p in parts:
        mirror = np.ascontiguousarray(x[:, p])
        for start in range(0, n, 512):
            end = min(start + 512, n)
            u = x[start:end] @ x[:end].T
            v = x[start:end] @ mirror[:end].T
            gram[start:end, :end] += (
                amount * 0.5 * (u * (LINEAR + u) + v * (LINEAR + v))
            )
        del mirror
        log("gram", key)
    gram.flat[:: n + 1] += ALPHA
    w = solve(gram, np.eye(7, dtype="f")[y] - prior)
    return prior, w


def pack(a):
    """One scale per row. Return decoded coefficients for the parity check."""
    scale = np.maximum(np.max(np.abs(a), axis=1, keepdims=True), 1e-8) / 127
    codes = np.clip(np.rint(a / scale), -127, 127).astype(np.int8)
    return {
        "scales": scale[:, 0].tolist(),
        "codes": base64.b64encode(codes.tobytes()).decode("ascii"),
    }, codes * scale


def subspace(x, test, p, w, amount, sign, rank):
    # Horizontal reflection commutes with each fitted quadratic. A feature and
    # its reflection contribute either their sum or their difference.
    indices = np.arange(len(p))
    i = np.flatnonzero((p > indices) | ((p == indices) & (sign > 0)))
    j = p[i]
    scale = np.where(i == j, 0.5, 1 / np.sqrt(2)).astype("f")
    q = np.ascontiguousarray((x[:, i] + sign * x[:, j]) * scale)
    values, vectors = np.linalg.eigh((q.T @ q / len(x)).astype("d"))
    root = np.sqrt(np.maximum(values, 1e-8))
    z = (vectors * root).astype("f")
    inverse = (vectors / root).astype("f")
    forms = np.stack(
        [z.T @ ((q.T @ (w[:, k : k + 1] * q)) * amount) @ z for k in range(7)]
    )

    # Keep directions that carry energy across all seven decisions. Weight by
    # the data covariance, so rare high-amplitude directions cannot dominate.
    energy = (forms.transpose((0, 2, 1)) @ forms).sum(axis=0)
    _, basis = np.linalg.eigh(energy.astype("d"))
    basis = np.ascontiguousarray(basis[:, ::-1][:, :rank], dtype="f")
    projection, decoded = pack((inverse @ basis).T * scale)
    matrix = basis.T @ forms @ basis
    a, b = np.tril_indices(rank)
    triangle = matrix[:, a, b] + matrix[:, b, a] * (a != b)
    weights, lower = pack(triangle)
    t = (test[:, i] + sign * test[:, j]) @ decoded.T
    matrix.fill(0)
    matrix[:, a, b] = lower
    scores = np.sum((t @ matrix) * t[None, :, :], axis=-1).T
    return {
        "sign": sign,
        "left": i.tolist(),
        "right": j.tolist(),
        "projection": projection,
        "triangle": weights,
    }, scores


def fit(train, y, test):
    parts = []
    for key, amount in CHANNELS:
        x, center = encode(train, key)
        t, _ = encode(test, key, center)
        parts.append((key, amount, x, t, center, order(key)))
    prior, w = coefficients(parts, y)
    scores = np.tile(prior, (len(test), 1))
    groups = []
    for key, amount, x, t, center, p in parts:
        linear = (x.T @ w) * (amount * LINEAR * 0.5)
        linear += linear[p]
        packed, decoded = pack(linear.T)
        scores += t @ decoded.T
        blocks = []
        for sign, rank in zip((1, -1), RANKS, strict=True):
            block, response = subspace(x, t, p, w, amount, sign, rank)
            blocks.append(block)
            scores += response
        groups.append(
            {
                "key": key,
                "center": center.tolist(),
                "linear": packed,
                "blocks": blocks,
            }
        )
        log("compiled", key)

    return {
        "labels": labels,
        "prior": prior.tolist(),
        "power": POWER,
        "groups": groups,
    }, scores / prior**POWER


def run(dev=False, target=TARGET):
    test, truth = data(False)
    train, y = split(*data(True), test)
    if (len(train), len(test)) != (26942, 7178):
        raise ValueError("unexpected dataset size")
    if dev:
        test, truth, train, y = train[:3000], y[:3000], train[3000:], y[3000:]
    model, scores = fit(train, y, test)
    report = metrics(truth, scores.argmax(1))
    if not dev:
        text = "// Generated by lab/browser_model.py. Mirror kernel, seven expression labels.\n"
        text += (
            "const ExpressionModel = "
            + json.dumps(model, separators=(",", ":"))
            + ";\n"
        )
        text += 'if (typeof module !== "undefined") module.exports = ExpressionModel;\n'
        target.write_bytes(text.encode("utf-8"))
        log("bytes", target.stat().st_size)
    print(json.dumps(report))
    return scores


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dev", action="store_true")
    args = cli.parse_args()
    run(args.dev)
