import json
import time

import numpy as np

from benchmark import cache, metrics, samples
from features import descriptors, extract
from fetch import weights


def data(train):
    images, y = zip(*samples(train))
    return np.stack([np.asarray(im.convert("L")) for im in images]), np.array(y)


def split(x, y, test):
    excluded = {a.tobytes() for a in test}
    seen = set()
    keep = []
    for i, a in enumerate(x):
        key = a.tobytes()
        if key not in excluded and key not in seen:
            keep.append(i)
            seen.add(key)
    order = np.random.default_rng(42).permutation(keep)
    return x[order], y[order]


def fit(x, y, alpha):
    m = x.mean(0)
    z = x - m
    target = np.eye(7, dtype=np.float32)[y]
    b = target.mean(0)
    gram = z.T @ z
    gram.flat[:: len(gram) + 1] += alpha
    w = np.linalg.solve(gram, z.T @ (target - b))
    return w, b - m @ w


def run():
    test, truth = data(False)
    train, y = split(*data(True), test)
    print("unique train", len(train), flush=True)
    train_features = extract(train)
    print("features ready", flush=True)
    results = []
    best = None
    for k, x in enumerate(train_features):
        for alpha in (0.25, 2.0, 12.0):
            w, b = fit(x[3000:], y[3000:], alpha)
            pred = (x[:3000] @ w + b).argmax(1)
            m = metrics(y[:3000], pred)
            print(k, alpha, m["accuracy"], m["macro_f1"], flush=True)
            results.append([k, alpha, m["accuracy"], m["macro_f1"]])
            if best is None or m["macro_f1"] > best[0]:
                best = (m["macro_f1"], k, alpha)
    _, k, alpha = best
    x = train_features[k]
    w, b = fit(x, y, alpha)
    weights.mkdir(exist_ok=True)
    np.savez(weights / "linear.npz", k=k, w=w, b=b)
    v = extract(test)[k]
    p = (v @ w + b).argmax(1)
    m = metrics(truth, p)
    m.update(
        model="HOG + Ridge" if k == 0 else "HOG + LBP + Ridge",
        dev=results,
        alpha=alpha,
        train=len(y),
    )
    dur = []
    for a in test[:520]:
        start = time.perf_counter_ns()
        (descriptors(a[None])[k] @ w + b).argmax()
        dur.append((time.perf_counter_ns() - start) / 1e6)
    m.update(p50=float(np.median(dur[8:])), p95=float(np.percentile(dur[8:], 95)))
    print("linear", m["accuracy"], m["macro_f1"], flush=True)
    (cache / "linear.json").write_text(json.dumps(m, indent=2))


if __name__ == "__main__":
    run()
