"""Rehearse the v2 path with seven synthetic texture classes, without downloads."""

import sys

import numpy as np

from multiscale import Mirror, fit
from train_v2 import POWER, SPEC


def textures(seed, count):
    rng = np.random.default_rng(seed)
    a, b = np.mgrid[:48, :48]
    fields = [
        a,
        b,
        a + b,
        a - b,
        np.hypot(a - 24, b - 24),
        abs(a - 24) + abs(b - 24),
        np.maximum(abs(a - 24), abs(b - 24)),
    ]
    images = []
    for k, u in enumerate(fields):
        for _ in range(count):
            # Vary phase, contrast and noise. Different frequencies break diagonal ties.
            v = 127 + rng.uniform(65, 100) * np.cos(
                u * (0.34 + 0.1 * k) + rng.uniform(-0.4, 0.4)
            )
            images.append(
                np.clip(v + rng.normal(0, 5, v.shape), 0, 255).astype(np.uint8)
            )
    return np.stack(images), np.repeat(np.arange(7), count)


def main():
    x, y = textures(42, 6)
    test, target = textures(73, 2)
    params = fit(x, y, **SPEC)
    params["power"] = POWER
    model = Mirror(params)
    scores = model.batch(test)
    np.testing.assert_allclose(scores, model.batch(test[:, :, ::-1]), atol=1e-5)
    n = int((scores.argmax(1) == target).sum())
    if n != len(target) or "onnxruntime" in sys.modules:
        raise RuntimeError("Synthetic fixture failed")
    print(
        f"PASS · {len(x)} train / {len(test)} test · mirror invariant · synthetic textures only"
    )


if __name__ == "__main__":
    main()
