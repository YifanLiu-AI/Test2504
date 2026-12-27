"""Descriptive paired check of the closest lightweight comparison."""

import json

import numpy as np

from benchmark import cache, metrics, session
from classic import data
from features import extract
from fetch import weights
from nonlinear import final_scores, invariant


def check():
    x, truth = data(False)
    with np.load(weights / "kernel.npz") as model:
        a = invariant(
            extract(x)[1],
            extract(x[:, :, ::-1])[1],
            model["center"],
            model["landmarks"],
        )
        y = final_scores(
            a, model["w"], model["b"], model["prior"], model["power"]
        ).argmax(1)
    assert (
        metrics(truth, y)["matrix"]
        == json.loads((cache / "kernel.json").read_text())["matrix"]
    )
    s = session("mbf_va_mtl", "cpu")
    inp = s.get_inputs()[0]
    from PIL import Image

    pred = []
    for start in range(0, len(x), 32):
        batch = np.stack(
            [
                np.asarray(
                    Image.fromarray(im).resize((112, 112), Image.Resampling.BILINEAR),
                    np.float32,
                )
                for im in x[start : start + 32]
            ]
        )
        batch = np.repeat((batch[:, None] / 255 - 0.5) / 0.5, 3, 1)
        scores = s.run(None, {inp.name: batch})[0][:, [0, 2, 3, 4, 5, 6, 7]]
        pred.extend(scores.argmax(1))
    pred = np.array(pred)
    assert (
        metrics(truth, pred)["matrix"]
        == json.loads((cache / "cpu-0.json").read_text())["results"][0]["matrix"]
    )
    a = y == truth
    b = pred == truth
    result = {
        "kernel_only": int((a & ~b).sum()),
        "mbf_only": int((~a & b).sum()),
        "both": int((a & b).sum()),
        "neither": int((~a & ~b).sum()),
    }
    print(result)
    (cache / "paired.json").write_text(json.dumps(result))


if __name__ == "__main__":
    check()
