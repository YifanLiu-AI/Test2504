import numpy as np

from mirror2 import apply, cache, data, kernel, log, ridge, score, split
from spatial import get, prepare


def evaluate(x, perm, y, fn=kernel, alpha=0.18, folds=2, dev=3000):
    parts = []
    for ix in np.array_split(np.arange(dev, len(y)), folds):
        a = x[ix]
        flip = np.ascontiguousarray(a[:, perm])
        w, pr = ridge(a, flip, y[ix], alpha, fn)
        parts.append(apply(a, flip, x[:dev], w, pr, fn))
    return np.mean(parts, 0)


if __name__ == "__main__":
    test, _ = data(False)
    im, y = split(*data(True), test)
    base = np.load(cache / "base-dev.npz")["scores"]
    for side in (8, 12, 6, 10):
        x, center, perm = prepare(get(im, side), side)
        log("side", side)
        s = evaluate(x, perm, y)
        log("dev", score(y[:3000], s))
        np.savez(cache / f"s{side}-dev.npz", scores=s, y=y[:3000])
        log("combined", score(y[:3000], (s + base) * 0.5))
        del x
