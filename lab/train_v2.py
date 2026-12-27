"""Locked configuration for the FER2013 comparison. No network weights."""

import hashlib
import json
import sys

import numpy as np

from benchmark import metrics
from classic import data, split
from fetch import cache, weights
from multiscale import Mirror, fit

SPEC = {"keys": ["s6", "t52", "t41"], "coeff": [0.45, 0.30, 0.25], "alpha": 0.12}
POWER = 0.25


def run():
    test, truth = data(False)
    train, y = split(*data(True), test)
    assert len(train) == 26942 and len(test) == 7178
    params = fit(train, y, **SPEC)
    params["power"] = POWER
    weights.mkdir(exist_ok=True)
    output = weights / "v2.npz"
    np.savez(output, **params)
    del params
    with np.load(output, allow_pickle=False) as fp:
        m = Mirror(fp)
    raw = m.batch(test)
    pred = (raw / m.prior**POWER).argmax(1)
    assert "onnxruntime" not in sys.modules
    np.savez(cache / "v2-pred.npz", truth=truth, pred=pred)
    r = metrics(truth, pred)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    r.update(
        model="Mirror kernel v2", train=len(train), sha256=digest, power=POWER, **SPEC
    )
    (cache / "v2.json").write_text(json.dumps(r, indent=2))
    print(r, flush=True)


if __name__ == "__main__":
    run()
