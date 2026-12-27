"""Post-lock benchmark only. Neither B0 logits nor its labels enter training."""

import json

import numpy as np

from benchmark import cache, evaluate, metrics, samples


def paired(y, ours, base):
    a = ours == y
    b = base == y
    delta = a.astype(int) - b.astype(int)
    counts = np.bincount(delta + 1, minlength=3)
    draws = np.random.default_rng(42).multinomial(len(y), counts / len(y), size=50000)
    ci = np.quantile((draws[:, 2] - draws[:, 0]) / len(y), [0.025, 0.975])
    return {
        "n": len(y),
        "mirror": int(a.sum()),
        "b0": int(b.sum()),
        "both": int((a & b).sum()),
        "mirror_only": int(counts[2]),
        "b0_only": int(counts[0]),
        "neither": int((~a & ~b).sum()),
        "difference": float(delta.mean()),
        "bootstrap95": ci.tolist(),
    }


def compare():
    model = "enet_b0_8_va_mtl"
    truth = np.load(cache / "v2-pred.npz")
    ours = truth["pred"]
    items = list(samples())
    y = np.array([v for _, v in items])
    assert np.array_equal(y, truth["truth"])
    assert (
        metrics(y, ours)["matrix"]
        == json.loads((cache / "v2.json").read_text())["matrix"]
    )
    base = []
    m = evaluate(model, "cpu", items, predictions=base)
    orig = next(
        r
        for r in json.loads((cache / "cpu-0.json").read_text())["results"]
        if r["model"] == model
    )
    assert m["matrix"] == orig["matrix"]
    base = np.array(base)
    seen = set()
    unique = []
    for i, (im, _) in enumerate(items):
        key = im.convert("L").tobytes()
        if key not in seen:
            unique.append(i)
        seen.add(key)
    r = {
        "all": paired(y, ours, base),
        "unique": paired(y[unique], ours[unique], base[unique]),
    }
    print(r, flush=True)
    (cache / "v2-b0.json").write_text(json.dumps(r, indent=2))


if __name__ == "__main__":
    compare()
