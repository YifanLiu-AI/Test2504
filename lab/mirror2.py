"""Mirror-invariant kernel ridge. No neural libraries or learned embeddings."""

import ctypes as ct
import sys
import time

import numpy as np

from benchmark import cache, metrics
from classic import data, split
from features import extract, norm

start = time.monotonic()


def log(*args):
    print(round(time.monotonic() - start, 1), *args, flush=True)


def solve(k, b):
    """Solve a symmetric system from its lower triangle. The input matrix is scratch."""
    if (
        k.dtype != np.float32
        or not k.flags.c_contiguous
        or not k.flags.writeable
        or b.ndim != 2
        or k.shape != (len(b), len(b))
        or not len(b)
        or not b.shape[1]
    ):
        raise ValueError(
            "expected a writable C-order float32 square matrix and 2-D RHS"
        )
    if sys.platform != "darwin":
        # Mirror rows into the already allocated upper triangle. Two np.tril
        # temporaries would each occupy another 2.7 GiB for the full split.
        for j in range(len(k) - 1):
            k[j, j + 1 :] = k[j + 1 :, j]
        return np.linalg.solve(k, b)
    lib = ct.CDLL("/System/Library/Frameworks/Accelerate.framework/Accelerate")
    rhs = np.array(b, dtype=np.float32, order="F", copy=True)
    n = ct.c_int(len(b))
    r = ct.c_int(b.shape[1])
    err = ct.c_int()
    lib.sposv_(
        ct.c_char_p(b"U"),
        ct.byref(n),
        ct.byref(r),
        ct.c_void_p(k.ctypes.data),
        ct.byref(n),
        ct.c_void_p(rhs.ctypes.data),
        ct.byref(n),
        ct.byref(err),
    )
    if err.value:
        raise ValueError(err.value)
    return rhs


def kernel(a, b, flip):
    u = a @ b.T
    v = a @ flip.T
    return (u * (0.4 + u * (1 + u)) + v * (0.4 + v * (1 + v))) * 0.5


def ridge(x, flip, y, alpha=0.18, fn=kernel):
    n = len(y)
    g = np.empty((n, n), np.float32)
    for i in range(0, n, 768):
        j = min(i + 768, n)
        g[i:j, :j] = fn(x[i:j], x[:j], flip[:j])
    log("gram", n)
    g.flat[:: n + 1] += alpha
    prior = np.bincount(y) / n
    w = solve(g, np.eye(7, dtype=np.float32)[y] - prior.astype(np.float32))
    log("solved")
    return w, prior


def apply(x, flip, t, w, prior, fn=kernel):
    return (
        np.concatenate([fn(t[i : i + 384], x, flip) @ w for i in range(0, len(t), 384)])
        + prior
    )


def score(y, s):
    prior = np.bincount(y) / len(y)
    return [
        (p, round(m["accuracy"], 5), round(m["macro_f1"], 5))
        for p in (0, 0.15, 0.25, 0.35, 0.45, 0.55)
        for m in [metrics(y, (s / prior**p).argmax(1))]
    ]


def original():
    test, _ = data(False)
    im, y = split(*data(True), test)
    x = extract(im)[1]
    flip = extract(im[:, :, ::-1])[1]
    c = (x[3000:].mean(0) + flip[3000:].mean(0)) * 0.5
    x = norm(x - c)
    flip = norm(flip - c)
    log("features", x.shape)
    parts = []
    for ix in np.array_split(np.arange(3000, len(y)), 2):
        w, pr = ridge(x[ix], flip[ix], y[ix])
        parts.append(apply(x[ix], flip[ix], x[:3000], w, pr))
        log("dev", score(y[:3000], np.mean(parts, 0)))
    np.savez(cache / "base-dev.npz", scores=np.mean(parts, 0), y=y[:3000])


if __name__ == "__main__":
    original()
