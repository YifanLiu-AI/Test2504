import numpy as np

from experiments.explore import evaluate
from mirror2 import cache, data, kernel, log, score, split
from spatial import get, prepare


def sharp(a, b, flip):
    u = a @ b.T
    v = a @ flip.T
    return (
        u * (0.14 + u * (0.6 + u * (1 + u))) + v * (0.14 + v * (0.6 + v * (1 + v)))
    ) * 0.5


def smooth(a, b, flip):
    u = a @ b.T
    v = a @ flip.T
    return (u * (1 + u) + v * (1 + v)) * 0.5


if __name__ == "__main__":
    test, _ = data(False)
    im, y = split(*data(True), test)
    base = np.load(cache / "base-dev.npz")["scores"]
    x, _, perm = prepare(get(im, 6), 6)
    for fn, folds, alpha in [
        (sharp, 2, 0.12),
        (smooth, 2, 0.1),
        (kernel, 1, 0.18),
        (sharp, 1, 0.12),
    ]:
        title = f"{fn.__name__}-{folds}"
        log(title)
        s = evaluate(x, perm, y, fn=fn, alpha=alpha, folds=folds)
        log("dev", score(y[:3000], s))
        np.savez(cache / f"{title}-dev.npz", scores=s, y=y[:3000])
        log("combined", score(y[:3000], (s + base) * 0.5))
