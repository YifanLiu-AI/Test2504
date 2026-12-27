import json
import unittest

import numpy as np

from demo import textures
from fetch import root
from multiscale import Mirror, fit
from report import render
from train_v2 import SPEC


class PortableChecks(unittest.TestCase):
    def test_demo_round_trip(self):
        x, y = textures(42, 4)
        model = Mirror(fit(x, y, **SPEC))
        z, _ = textures(73, 2)
        scores = model.batch(z)
        np.testing.assert_allclose(scores, np.stack([model(a) for a in z]), atol=2e-5)
        self.assertEqual(scores.shape, (14, 7))

    def test_report(self):
        rows = json.loads((root / "results.json").read_text(encoding="utf-8"))[
            "results"
        ]
        self.assertEqual(len(rows), 8)
        for row in rows:
            m = np.asarray(row["matrix"])
            self.assertEqual(int(m.sum()), 7178)
            self.assertAlmostEqual(row["accuracy"], m.trace() / m.sum())
            self.assertAlmostEqual(
                row["macro_f1"], (2 * m.diagonal() / (m.sum(0) + m.sum(1))).mean()
            )

    def test_portable_html(self):
        source = json.loads((root / "results.json").read_text(encoding="utf-8"))
        page = render(source)
        self.assertEqual(page, (root / "EmotiSense.html").read_text(encoding="utf-8"))
        self.assertNotIn("__RESULTS__", page)
        source["timing"] = "Other CPU, seed 42"
        self.assertIn("Other CPU", render(source))
        source["v2_vs_b0"]["all"]["mirror_only"] += 1
        with self.assertRaisesRegex(ValueError, "paired counts"):
            render(source)

    def test_bad_table(self):
        source = json.loads((root / "results.json").read_text(encoding="utf-8"))
        source["results"][0]["accuracy"] += 0.1
        with self.assertRaisesRegex(ValueError, "metrics"):
            render(source)
