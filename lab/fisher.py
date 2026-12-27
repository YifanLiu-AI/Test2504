"""Diagonal Gaussian mixture over local gradients. Closed-form ridge head."""

import json
import time

import numpy as np

from benchmark import cache, metrics
from classic import data, fit, split
from features import descriptors, extract, norm
from fetch import weights


def patches(x):
    cells = x[:, 512:1536].reshape(-1, 8, 8, 16)
    return norm(
        np.concatenate(
            [cells[:, i : i + 7, j : j + 7] for i in range(2) for j in range(2)], -1
        ).reshape(-1, 49, 64)
    )


def responsibilities(x, mu, var, pi):
    ll = x @ (mu / var).T - 0.5 * ((x * x) @ (1 / var).T)
    ll += np.log(pi) - 0.5 * (np.log(var) + mu * mu / var).sum(1)
    q = np.exp(ll - ll.max(1, keepdims=True))
    return q / q.sum(1, keepdims=True)


def learn(x):
    # Seeded subset drawn only from the fit partition.
    u = patches(x[3000:5000]).reshape(-1, 64)
    mean = u.mean(0)
    u -= mean
    vals, vecs = np.linalg.eigh(u.T @ u / len(u))
    proj = vecs[:, -12:] / np.sqrt(vals[-12:] + 1e-5)
    u = u @ proj
    mu = u[np.random.default_rng(14).choice(len(u), 16, replace=False)]
    var = np.ones_like(mu)
    pi = np.full(16, 1 / 16, np.float32)
    for _ in range(18):
        q = responsibilities(u, mu, var, pi)
        n = q.sum(0)[:, None] + 1e-5
        mu = q.T @ u / n
        var = np.maximum((q.T @ (u * u)) / n - mu**2, 0.08)
        pi = n[:, 0] / len(u)
    return {"mean": mean, "proj": proj, "mu": mu, "var": var, "pi": pi}


def pools():
    grid = np.arange(7, dtype=np.float32)
    basis = np.maximum(
        0, 1 - abs(grid[None, :] - np.array([1, 3, 5], np.float32)[:, None]) / 2.5
    )
    return (basis[:, None, :, None] * basis[None, :, None, :]).reshape(9, 49)


def encode(x, mean, proj, mu, var, pi):
    u = (patches(x) - mean) @ proj
    q = responsibilities(u.reshape(-1, 12), mu, var, pi).reshape(-1, 49, 16)
    z = (u[:, :, None, :] - mu) / np.sqrt(var)
    weights = q[:, :, :, None] / np.sqrt(pi[:, None])
    first = weights * z
    second = weights * (z * z - 1) * np.float32(0.70710678)
    parts = np.concatenate([first, second], axis=-1).reshape(len(x), 49, -1)
    fv = (pools() @ parts).reshape(len(x), -1)
    fv = norm(np.sign(fv) * np.sqrt(abs(fv)))
    return np.concatenate([x * 0.65, fv], axis=1)


def transform(x, book):
    return np.concatenate(
        [encode(x[i : i + 128], **book) for i in range(0, len(x), 128)]
    )


def run():
    test, truth = data(False)
    train, y = split(*data(True), test)
    x = extract(train)[1]
    book = learn(x)
    print("GMM fitted", book["pi"], flush=True)
    feats = transform(x, book)
    del x
    mirror = transform(extract(train[:, :, ::-1])[1], book)
    print("encoded", feats.shape, flush=True)
    # Average features across orientations for exact horizontal symmetry.
    feats += mirror
    feats *= 0.5
    del mirror
    prior = np.bincount(y[3000:]) / len(y[3000:])
    best = (-1, None, None)
    dev = []
    for alpha in [0.25, 2.0, 10.0]:
        w, b = fit(feats[3000:], y[3000:], alpha)
        scores = feats[:3000] @ w + b
        for power in [0, 0.25, 0.5, 0.75, 1.0]:
            m = metrics(y[:3000], (scores / prior**power).argmax(1))
            dev.append([alpha, power, m["accuracy"], m["macro_f1"]])
            if m["macro_f1"] > best[0]:
                best = m["macro_f1"], alpha, power
    print("selected", best, flush=True)
    _, alpha, power = best
    w, b = fit(feats, y, alpha)
    prior = np.bincount(y) / len(y)
    np.savez(weights / "fisher.npz", **book, w=w, b=b, prior=prior, power=power)
    xt = extract(test)[1]
    a = (transform(xt, book) + transform(extract(test[:, :, ::-1])[1], book)) * 0.5
    pred = ((a @ w + b) / prior**power).argmax(1)
    m = metrics(truth, pred)
    with np.load(weights / "linear.npz") as model:
        old = (xt[:, : model["w"].shape[0]] @ model["w"] + model["b"]).argmax(1)
    m.update(
        model="Fisher + Ridge",
        train=len(y),
        alpha=alpha,
        power=power,
        dev=dev,
        fixed=int(((old != truth) & (pred == truth)).sum()),
        lost=int(((old == truth) & (pred != truth)).sum()),
    )
    dur = []
    for im in test[:520]:
        start = time.perf_counter_ns()
        u = descriptors(np.stack([im, im[:, ::-1]]))[1]
        ((encode(u, **book).mean(0) @ w + b) / prior**power).argmax()
        dur.append((time.perf_counter_ns() - start) / 1e6)
    m.update(p50=float(np.median(dur[8:])), p95=float(np.percentile(dur[8:], 95)))
    print(m["accuracy"], m["macro_f1"], m["fixed"], m["lost"], flush=True)
    (cache / "fisher.json").write_text(json.dumps(m, indent=2))


if __name__ == "__main__":
    run()
