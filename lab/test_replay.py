"""Regression checks for comparing local predictions and a recorded benchmark."""

import contextlib
import io
import json
import unittest
from unittest.mock import patch

import numpy as np

from benchmark import metrics
from fetch import root
from predict import load_model
from replay import compare, main
from report import render


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.y = [0, 1, 2, 3]
        self.reference = {"model": "Mirror kernel v2", **metrics(self.y, [0, 1, 3, 2])}

    def test_exact_replay(self):
        result = compare(self.reference, self.y, [0, 1, 3, 2])
        self.assertTrue(result["matched"])
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["correct"], 2)
        with patch("replay.replay", return_value=result):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["--json"]), 0)
            self.assertEqual(json.loads(output.getvalue()), result)

    def test_same_accuracy_different_cells(self):
        result = compare(self.reference, self.y, [0, 1, 0, 2])
        self.assertEqual(result["correct"], result["reference_correct"])
        self.assertFalse(result["matched"])
        self.assertEqual(len(result["changes"]), 2)
        with patch("replay.replay", return_value=result):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([]), 1)
            self.assertIn("fearful -> angry: reference 0, local 1", output.getvalue())

    def test_reject_different_split(self):
        with self.assertRaisesRegex(ValueError, "class counts"):
            compare(self.reference, [0, 1, 2, 2], self.y)

    def test_invalid_labels_are_not_confusion_matrix_indices(self):
        for p in [[-1], [7], [1.5], [True], [[1]], [0, 1], [np.nan]]:
            with self.subTest(p=p), self.assertRaises(ValueError):
                metrics([0], p)
        with self.assertRaises(ValueError):
            metrics([-1], [0])

    def test_missing_model_guidance(self):
        with patch("predict.weights", root / "unused-model-directory"):
            with self.assertRaisesRegex(ValueError, "train_v2.py"):
                load_model("v2")
            with self.assertRaisesRegex(ValueError, "classic.py, then fisher.py"):
                load_model("fisher")
        with patch("replay.weights", root / "unused-model-directory"):
            error = io.StringIO()
            with (
                contextlib.redirect_stderr(error),
                self.assertRaises(SystemExit) as exc,
            ):
                main([])
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("train_v2.py", error.getvalue())

    def test_report_consistency(self):
        raw = (root / "results.json").read_text(encoding="utf-8")
        for path, value in [
            (("labels", 0), "happy"),
            (("results", 1, "fixed"), -1),
            (("results", 2, "model"), "Other"),
            (("kernel_vs_mbf", "neither"), 0),
            (("v2_vs_b0", "all", "bootstrap95"), [0.6, 0.3]),
            (("v2_vs_b0", "unique", "n"), 7178),
        ]:
            data = node = json.loads(raw)
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                render(data)
