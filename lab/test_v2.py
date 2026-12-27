import hashlib
import json
import os
import sys
import unittest
from unittest.mock import patch

import numpy as np

from benchmark import cache, metrics, samples
from fetch import weights
from mirror2 import solve
from multiscale import describe, order
from predict import load_model
from train_v2 import SPEC


class MirrorTests(unittest.TestCase):
    def test_portable_solver_uses_only_lower_triangle(self):
        a = np.array([[3, np.nan], [1, 4]], dtype="f")
        b = np.array([[7], [6]], dtype="f")
        with patch("mirror2.sys.platform", "linux"):
            np.testing.assert_allclose(solve(a, b), [[2], [1]], atol=1e-6)
        with self.assertRaises(ValueError):
            solve(a, b[:, 0])
        a.setflags(write=False)
        with self.assertRaises(ValueError):
            solve(a, b)

    def test_inplace_solver(self):
        rng = np.random.default_rng(112)
        a = rng.normal(size=(32, 32)).astype("f")
        a = a @ a.T + np.eye(32, dtype="f")
        b = rng.normal(size=(32, 7)).astype("f")
        tri = np.tril(a)
        tri[np.triu_indices(32, 1)] = np.nan
        np.testing.assert_allclose(a @ solve(tri, b), b, atol=2e-5)

    def test_mirror_permutation(self):
        x = np.random.default_rng(725).integers(0, 256, (8, 48, 48), dtype=np.uint8)
        for key in SPEC["keys"]:
            perm = order(key)
            np.testing.assert_array_equal(perm[perm], np.arange(len(perm)))
            np.testing.assert_allclose(
                describe(x, key)[:, perm], describe(x[:, :, ::-1], key), atol=1e-5
            )

    @unittest.skipUnless(
        os.getenv("EMOTISENSE_FULL") == "1", "run the full reproduction first"
    )
    def test_prediction_parity(self):
        from itertools import islice

        f = load_model("v2")
        x = np.stack([np.array(a.convert("L")) for a, _ in islice(samples(), 17)])
        b = f.batch(x) / f.prior**f.power
        np.testing.assert_allclose(
            b, f.batch(x[:, :, ::-1]) / f.prior**f.power, atol=1e-5
        )
        for im, v in zip(x[:4], b[:4], strict=True):
            np.testing.assert_allclose(v, f(im), atol=3e-5)
        with np.load(cache / "v2-pred.npz") as saved:
            np.testing.assert_array_equal(saved["pred"][: len(x)], b.argmax(1))
        self.assertNotIn("onnxruntime", sys.modules)

    @unittest.skipUnless(
        os.getenv("EMOTISENSE_FULL") == "1", "run the full reproduction first"
    )
    def test_testset(self):
        result = json.loads((cache / "v2.json").read_text())
        self.assertEqual(
            hashlib.sha256((weights / "v2.npz").read_bytes()).hexdigest(),
            result["sha256"],
        )
        with np.load(cache / "v2-pred.npz") as pred:
            m = metrics(pred["truth"], pred["pred"])
        self.assertEqual(m["n"], 7178)
        for key in m:
            self.assertEqual(m[key], result[key])
        self.assertGreater(m["accuracy"], 0.5755084981889106)


if __name__ == "__main__":
    unittest.main()
