"""Multi-scale mirror kernel. All training and prediction are classical."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from benchmark import cache, metrics
from features import norm
from mirror2 import log, solve
from spatial import layout, spatial
from texture import patterns, permutation


def describe(im, key):
    side = int(key[1])
    if key[0] == "s":
        return spatial(im, side)
    return patterns(im, side, int(key[2]))


def order(key):
    return layout(int(key[1]), 16)[2] if key[0] == "s" else permutation(int(key[1]))


def encode(im, key, center=None):
    p = order(key)
    a = np.empty((len(im), len(p)), np.float32)
    for i in range(0, len(a), 32):
        a[i : i + 32] = describe(im[i : i + 32], key)
    if center is None:
        m = a.mean(0)
        center = (m + m[p]) * 0.5
    return norm(a - center), center


def pack(im, key):
    x, c = encode(im, key)
    scale = np.maximum(np.max(abs(x), axis=1, keepdims=True), 1e-8) / 127
    return {"q": np.rint(x / scale).astype(np.int8), "scale": scale, "center": c}


def unpack(part):
    return part["q"] * part["scale"]


def poly(x):
    return x * (0.14 + x * (0.6 + x * (1 + x)))


def fit(train, y, keys, coeff, alpha=0.12):
    n = len(train)
    prior = np.bincount(y, minlength=7).astype("f") / n
    params = {}
    gram = np.empty((n, n), np.float32)
    for j, (key, weight) in enumerate(zip(keys, coeff, strict=True)):
        part = pack(train, key)
        params.update({key + "_" + k: v for k, v in part.items()})
        x = unpack(part)
        flipped = np.ascontiguousarray(x[:, order(key)])
        for i in range(0, n, 384):
            end = min(n, i + 384)
            a = x[i:end]
            block = poly(a @ x[:end].T)
            block += poly(a @ flipped[:end].T)
            block *= 0.5 * weight
            if j:
                gram[i:end, :end] += block
            else:
                gram[i:end, :end] = block
        del x, flipped, block, a
        log(key, "gram", n)
    gram.flat[:: n + 1] += alpha
    w = solve(gram, np.eye(7, dtype="f")[y] - prior)
    log("solved", keys)
    return dict(
        **params,
        w=w,
        prior=prior,
        keys=np.asarray(keys),
        coeff=np.asarray(coeff, dtype="f"),
        alpha=alpha,
    )


class Mirror:
    def __init__(self, params):
        self.refs = []
        for key, amount in zip(params["keys"], params["coeff"], strict=True):
            raw = params[key + "_q"] * params[key + "_scale"]
            self.refs.append((str(key), amount, params[key + "_center"], raw))
        self.w = params["w"]
        self.prior = params["prior"]
        self.power = float(params.get("power", 0))

        # Single-image requests stream three independent reference matrices.
        # The pool creates threads lazily. Bulk scoring stays on batched BLAS.
        self.pool = ThreadPoolExecutor(max_workers=len(self.refs))

    def _channel(self, both, ref_info):
        key, weight, center, ref = ref_info
        q = norm(describe(both, key) - center)
        u = poly(q @ ref.T)
        n = len(both) // 2
        return ((u[:n] + u[n:]) @ self.w) * (0.5 * weight)

    def raw(self, images):
        both = np.concatenate((images, images[:, :, ::-1]))
        out = np.zeros((len(images), 7), dtype="f")
        if len(images) == 1:
            jobs = [self.pool.submit(self._channel, both, ref) for ref in self.refs]
            for job in jobs:
                out += job.result()
        else:
            for ref in self.refs:
                out += self._channel(both, ref)
        return out + self.prior

    def batch(self, images):
        return np.concatenate(
            [self.raw(images[i : i + 32]) for i in range(0, len(images), 32)]
        )

    def __call__(self, im):
        return self.raw(im[None])[0] / self.prior**self.power


def develop():
    from classic import data, split

    test, _ = data(False)
    x, y = split(*data(True), test)
    for title, keys, weights in [
        ("duo", ["s6", "t52"], [0.5, 0.5]),
        ("trio", ["s6", "t52", "t41"], [0.45, 0.3, 0.25]),
        ("textures", ["t52"], [1.0]),
    ]:
        params = fit(x[3000:], y[3000:], keys, weights)
        m = Mirror(params)
        s = m.batch(x[:3000])
        np.savez(cache / f"{title}-dev.npz", scores=s, y=y[:3000], prior=m.prior)
        for p in [0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4]:
            v = metrics(y[:3000], (s / m.prior**p).argmax(1))
            log(title, p, round(v["accuracy"], 5), round(v["macro_f1"], 5))
        del m, params


if __name__ == "__main__":
    develop()
