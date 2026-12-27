"""Check compression and accounting without accessing any photos or devices."""

import base64
import json
import unittest

import numpy as np

from benchmark import labels
from browser_model import pack, subspace
from fetch import root


class BrowserChecks(unittest.TestCase):
    def test_limits_of_quantization(self):
        values = np.array([[0, 1.2, -0.5], [30, 1, 10], [0, 0, 0]], dtype="f")
        packed, decoded = pack(values)
        raw = np.frombuffer(base64.b64decode(packed["codes"]), dtype=np.int8)
        np.testing.assert_allclose(
            raw.reshape(values.shape) * np.array(packed["scales"])[:, None], decoded
        )
        self.assertTrue(
            np.all(
                np.abs(values - decoded) <= np.array(packed["scales"])[:, None] * 0.501
            )
        )

    def test_mirror_form_on_synthetic_features(self):
        rng = np.random.default_rng(224)
        x = rng.normal(size=(80, 12)).astype("f")
        z = rng.normal(size=(5, 12)).astype("f")
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        z /= np.linalg.norm(z, axis=1, keepdims=True)
        w = rng.normal(size=(80, 7)).astype("f")
        p = np.arange(12)[::-1]
        test = np.vstack([z, z[:, p]])
        scores = sum(subspace(x, test, p, w, 1.0, sign, 6)[1] for sign in (1, -1))
        np.testing.assert_allclose(scores[:5], scores[5:], atol=1e-5)
        expected = 0.5 * (((test @ x.T) ** 2 + (test[:, p] @ x.T) ** 2) @ w)
        error = np.linalg.norm(scores - expected) / np.linalg.norm(expected)
        self.assertLess(error, 0.05)

    def test_summary_includes_missed_frames(self):
        result = json.loads((root / "browser-results.json").read_text())
        for mode, row in result.items():
            self.assertEqual(row["mode"], mode)
            self.assertEqual(row["labels"], labels)
            m = np.asarray(row["matrix"])
            self.assertEqual(m.shape, (7, 7))
            self.assertEqual(m.trace(), row["correct"])
            totals = m.sum(1) + row["missing"] + row["multiple"]
            self.assertEqual(totals.sum(), row["samples"])
            self.assertEqual(list(totals), [958, 111, 1024, 1774, 1233, 1247, 831])
            self.assertLessEqual(row["smallMargin"], m.sum())
        self.assertEqual(result["cropped"]["correct"], 4329)
        self.assertEqual(result["framed"]["correct"], 3351)
