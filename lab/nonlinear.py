"""Non-neural kernel approximation with landmarks and left/right symmetrization."""

import json
import time

import numpy as np

from benchmark import cache, metrics
from classic import data, fit, split
from features import descriptors, extract, norm
from fetch import weights


def map_batch(x, center, landmarks):
    dots = norm(x - center) @ landmarks.T
    return dots * (0.3 + dots)


def invariant(x, mirror, center, landmarks):
    return (
        map_batch(x, center, landmarks) + map_batch(mirror, center, landmarks)
    ) * 0.5


def fit_map(x, mirror):
    center = (x[3000:].mean(0) + mirror[3000:].mean(0)) * 0.5
    landmarks = norm(x[3000:7096] - center)
    a = np.empty((len(x), landmarks.shape[0]), np.float32)
    for i in range(0, len(x), 512):
        sl = slice(i, i + 512)
        a[sl] = invariant(x[sl], mirror[sl], center, landmarks)
    return a, center, landmarks


def final_scores(x, w, b, prior, power):
    return (x @ w + b) / prior**power


def run():
    test, truth = data(False)
    train, y = split(*data(True), test)
    x = extract(train)[1]
    mirror = extract(train[:, :, ::-1])[1]
    a, center, landmarks = fit_map(x, mirror)
    print("mapping", a.shape, flush=True)
    best = (-1, None, None)
    dev = []
    prior = np.bincount(y[3000:]) / len(y[3000:])
    for alpha in [0.1, 1.0, 10.0]:
        w, b = fit(a[3000:], y[3000:], alpha)
        scores = a[:3000] @ w + b
        for power in [0, 0.25, 0.5, 0.75, 1.0]:
            m = metrics(y[:3000], (scores / prior**power).argmax(1))
            dev.append([alpha, power, m["accuracy"], m["macro_f1"]])
            if m["macro_f1"] > best[0]:
                best = m["macro_f1"], alpha, power
    print("best", best, flush=True)
    _, alpha, power = best
    w, b = fit(a, y, alpha)
    prior = np.bincount(y) / len(y)
    np.savez(
        weights / "kernel.npz",
        center=center,
        landmarks=landmarks,
        w=w,
        b=b,
        prior=prior,
        power=power,
    )
    xt = extract(test)[1]
    reflected = extract(test[:, :, ::-1])[1]
    v = invariant(xt, reflected, center, landmarks)
    pred = final_scores(v, w, b, prior, power).argmax(1)
    m = metrics(truth, pred)
    with np.load(weights / "linear.npz") as model:
        old = (xt[:, : model["w"].shape[0]] @ model["w"] + model["b"]).argmax(1)
    m.update(
        model="Mirror kernel + Ridge",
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
        f = map_batch(u, center, landmarks).mean(0)
        final_scores(f, w, b, prior, power).argmax()
        dur.append((time.perf_counter_ns() - start) / 1e6)
    m.update(p50=float(np.median(dur[8:])), p95=float(np.percentile(dur[8:], 95)))
    print(m["accuracy"], m["macro_f1"], m["fixed"], m["lost"], flush=True)
    (cache / "kernel.json").write_text(json.dumps(m, indent=2))


if __name__ == "__main__":
    run()
