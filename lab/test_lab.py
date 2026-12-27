import json
import os
import sys
import unittest

import numpy as np

from benchmark import cache, metrics, predict7, samples
from classic import split
from features import descriptors
from fetch import assets, verify
from predict import load_model


class LabTests(unittest.TestCase):
    def test_labels(self):
        np.testing.assert_array_equal(predict7(np.arange(10)), [0, 2, 3, 4, 5, 6, 7])
        np.testing.assert_array_equal(predict7(np.arange(7)), np.arange(7))
        for v in (np.arange(9), np.full(7, np.nan)):
            with self.assertRaises(ValueError):
                predict7(v)

    def test_metrics(self):
        self.assertEqual(metrics(list(range(7)), list(range(7)))["macro_f1"], 1)
        self.assertEqual(metrics([0, 1], [1, 0])["accuracy"], 0)
        with self.assertRaises(ValueError):
            metrics([], [])

    def test_split(self):
        x = np.array([[0], [0], [1], [2]], np.uint8)
        images, labels = split(x, np.array([6, 4, 5, 2]), x[2:3])
        self.assertEqual(sorted(zip(images.ravel(), labels)), [(0, 6), (2, 2)])

    def test_blank_input(self):
        import io

        from PIL import Image

        from predict import read_crop

        f = io.BytesIO()
        Image.new("L", (48, 48), 128).save(f, "PNG")
        f.seek(0)
        with self.assertRaises(ValueError):
            read_crop(f)

    def test_constant(self):
        for z in descriptors(np.zeros((2, 48, 48), np.uint8)):
            self.assertTrue(np.isfinite(z).all())

    @unittest.skipUnless(
        os.getenv("EMOTISENSE_FULL") == "1", "run the full reproduction first"
    )
    def test_offline(self):
        im, _ = next(samples())
        x = np.array(im.convert("L"))
        for k in ["linear", "kernel", "fisher"]:
            f = load_model(k)
            scores = f(x)
            self.assertEqual(scores.shape, (7,))
            self.assertTrue(np.isfinite(scores).all())
            if k != "linear":
                np.testing.assert_allclose(scores, f(x[:, ::-1]), atol=1e-5)
        self.assertNotIn("onnxruntime", sys.modules)

    @unittest.skipUnless(
        os.getenv("EMOTISENSE_FULL") == "1", "run the full reproduction first"
    )
    def test_integrity(self):
        for n in assets:
            if n.endswith(".tar") or (cache / n).exists():
                self.assertTrue(verify(n))

    @unittest.skipUnless(
        os.getenv("EMOTISENSE_FULL") == "1", "run the full reproduction first"
    )
    def test_results(self):
        old = json.loads((cache / "linear.json").read_text())
        for k in ["linear", "kernel", "fisher"]:
            r = json.loads((cache / (k + ".json")).read_text())
            a = np.array(r["matrix"])
            self.assertEqual(a.sum(), 7178)
            self.assertAlmostEqual(a.trace() / 7178, r["accuracy"])
            if k != "linear":
                self.assertEqual(
                    a.trace() - np.array(old["matrix"]).trace(), r["fixed"] - r["lost"]
                )


if __name__ == "__main__":
    unittest.main()
