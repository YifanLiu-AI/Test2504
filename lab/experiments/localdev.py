import numpy as np

from experiments.explore import evaluate
from mirror2 import cache, data, log, score, split
from spatial import get, prepare


def region(a, b, flip):
    def k(x):
        # top/bottom half serve as independent expression cues
        h = a.shape[1] // 2
        u = a[:, :h] @ x[:, :h].T
        v = a[:, h:] @ x[:, h:].T
        s = u + v
        return s * (0.14 + s * (0.6 + s * (1 + s))) + 2 * (
            u * u * (0.5 + u * (1 + u)) + v * v * (0.5 + v * (1 + v))
        )

    return 0.5 * (k(b) + k(flip))


def radial(a, b, flip):
    def k(x):
        u = a @ x.T
        return np.expm1(3 * u) * 0.1

    return 0.5 * (k(b) + k(flip))


def power(a, b, flip):
    def k(x):
        u = a @ x.T
        return u * (0.05 + u * (0.3 + u * (0.8 + u * (1 + u))))

    return 0.5 * (k(b) + k(flip))


if __name__ == "__main__":
    test, _ = data(False)
    im, y = split(*data(True), test)
    base = np.load(cache / "base-dev.npz")["scores"]
    for side in (6, 8):
        x, _, perm = prepare(get(im, side), side)
        for fn in [region, radial, power]:
            log(side, fn.__name__)
            s = evaluate(x, perm, y, fn=fn, alpha=0.08)
            log("dev", score(y[:3000], s))
            np.savez(cache / f"{fn.__name__}-{side}-dev.npz", scores=s, y=y[:3000])
            log("combined", score(y[:3000], (s + base) * 0.5))
