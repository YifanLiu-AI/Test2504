"""Small, offline contract tests. Live models are exercised by --check."""

import contextlib
import csv
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from xml.etree import ElementTree

import numpy as np
from PIL import Image

import head_to_head as h
from check_frames import browser_run
from fetch import root


class PairTests(unittest.TestCase):
    def test_selects_only_the_test_split_and_one_baseline(self):
        names = h.required()
        self.assertEqual(
            set(names), {"0.tar", "1.tar", "2.tar", "3.tar", h.BASELINE + ".onnx"}
        )
        self.assertEqual(sum(h.assets[n][1] for n in names), 55094954)
        with (
            patch("head_to_head.verify", return_value=False),
            patch("head_to_head.download") as get,
        ):
            with self.assertRaisesRegex(ValueError, "--fetch"):
                h.check_assets(False)
            get.assert_not_called()

    def test_paired_flips_and_duplicate_exclusion(self):
        stats = h.scores(
            [0, 1, 2, 3, 0], [0, 2, 2, 4, 0], [1, 1, 2, 4, 1], [0, 1, 2, 3]
        )
        self.assertEqual(stats["all"]["mirror_only"], 2)
        self.assertEqual(stats["all"]["b0_only"], 1)
        self.assertEqual(stats["all"]["both"], 1)
        self.assertEqual(stats["all"]["neither"], 1)
        self.assertEqual(stats["all"]["difference"], 0.2)
        self.assertEqual(stats["unique"]["difference"], 0.0)

    def test_rejects_misalignment(self):
        for bad in ([], [-1], [0, 0], [0, 2], [0, 1.5], [[1]]):
            with self.assertRaisesRegex(ValueError, "indices"):
                h.scores([0, 1], [1, 0], [0, 1], bad)
        with self.assertRaises(ValueError):
            h.scores([0, 1], [0], [0, 1], [0])
        with self.assertRaises(ValueError):
            browser_run([], framed=True, predictions=True)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            browser_run([])

    def test_accuracy_badge_is_the_replayed_model(self):
        badges = root.parent / "docs" / "badges"
        row = h.reference(True)["v2_vs_b0"]["all"]
        title = ElementTree.parse(badges / "accuracy.svg").findtext(
            "{http://www.w3.org/2000/svg}title"
        )
        self.assertEqual(title, f"FER2013 {row['mirror'] / row['n']:.2%}")
        for name in ("uv", "offline"):
            self.assertIsNotNone(ElementTree.parse(badges / (name + ".svg")).getroot())

    def test_tables_agree_with_all_three_reports(self):
        data = h.reference(True)
        full = json.loads((root / "results.json").read_text(encoding="utf-8"))
        compact = json.loads(
            (root / "browser-results.json").read_text(encoding="utf-8")
        )["cropped"]
        self.assertEqual(compact["labels"], data["labels"])
        self.assertEqual(full["labels"], data["labels"])
        self.assertEqual(data["journal_matrix"], compact["matrix"])
        self.assertEqual(
            data["b0_matrix"],
            next(r["matrix"] for r in full["results"] if r["model"] == h.BASELINE),
        )
        base = np.array(data["b0_matrix"])
        for key in ("journal", "v2"):
            measurements = data[key + "_vs_b0"]
            stats = measurements["all"]
            ours = np.array(data[key + "_matrix"])
            np.testing.assert_array_equal(ours.sum(1), base.sum(1))
            self.assertEqual(ours.shape, (7, 7))
            self.assertEqual(int(base.sum()), 7178)
            self.assertEqual(int(ours.trace()), stats["mirror"])
            self.assertEqual(int(base.trace()), stats["b0"])
            for row in measurements.values():
                self.assertEqual(
                    row["n"],
                    sum(row[i] for i in ("both", "neither", "b0_only", "mirror_only")),
                )
                self.assertEqual(row["mirror"], row["both"] + row["mirror_only"])
                self.assertEqual(row["b0"], row["both"] + row["b0_only"])
                self.assertAlmostEqual(
                    row["difference"], (row["mirror"] - row["b0"]) / row["n"]
                )

    def test_json_is_machine_readable_and_drift_has_its_own_exit_status(self):
        recorded = h.reference(False)
        output = io.StringIO()
        errors = io.StringIO()
        with (
            patch("head_to_head.check_assets"),
            patch("head_to_head.evaluate_pair", return_value=recorded) as predict,
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(errors),
        ):
            self.assertEqual(h.main(["--check", "--json"]), 0)
            self.assertEqual(json.loads(output.getvalue()), recorded)
            self.assertIn("MATCH", errors.getvalue())
            predict.return_value = {**recorded, "labels": ["changed"]}
            self.assertEqual(h.main(["--check"]), 1)
            self.assertIn("DIFF: labels", errors.getvalue())
            predict.side_effect = ValueError("dataset missing")
            self.assertEqual(h.main([]), 2)

    def test_export_aligns_all_models_and_preserves_duplicate_rows(self):
        truth = [0, 1, 0]
        baseline, compact, large = [1, 1, 1], [0, 0, 0], [0, 1, 0]
        items = [(Image.new("L", (48, 48), label), label) for label in truth]

        def evaluate(name, provider, samples, *, predictions):
            self.assertEqual((name, provider), (h.BASELINE, "cpu"))
            predictions.extend(baseline)
            return h.metrics(truth, baseline)

        model = SimpleNamespace(
            prior=np.ones(7), power=1, batch=lambda images: np.eye(7)[large]
        )
        js = {**h.metrics(truth, compact), "predictions": compact, "labels": h.labels}
        with (
            TemporaryDirectory() as directory,
            patch.object(h, "samples", return_value=items),
            patch.object(h, "browser_run", return_value=js),
            patch.object(h, "evaluate", side_effect=evaluate),
            patch.object(h, "load_model", return_value=model),
        ):
            path = Path(directory) / "paired.csv"
            result = h.evaluate_pair(True, predictions=path)
            with path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(rows[0], ["index0", "truth", "b0", "journal", "v2"])
            self.assertEqual(
                rows[1:],
                [
                    ["0", "0", "1", "0", "0"],
                    ["1", "1", "1", "0", "1"],
                    ["2", "0", "1", "0", "0"],
                ],
            )
            self.assertEqual(result["v2_vs_b0"]["all"]["n"], 3)
            self.assertEqual(result["v2_vs_b0"]["unique"]["n"], 2)

    def test_cli_keeps_existing_predictions_and_does_not_download(self):
        with (
            TemporaryDirectory() as directory,
            patch.object(h, "check_assets") as assets,
            contextlib.redirect_stderr(io.StringIO()) as errors,
        ):
            path = Path(directory) / "paired.csv"
            h.save_predictions(path, [0], [1], [2])
            before = path.read_bytes()
            self.assertEqual(before, b"index0,truth,b0,journal\n0,0,1,2\n")
            self.assertEqual(h.main(["--predictions", str(path), "--fetch"]), 2)
            self.assertIn("already exists", errors.getvalue())
            assets.assert_not_called()
            with self.assertRaises(FileExistsError):
                h.save_predictions(path, [1], [2], [3])
            self.assertEqual(path.read_bytes(), before)

    def test_export_validates_columns_before_creating_a_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "paired.csv"
            for bad in ([1, 2], [7], [-1], [0.5]):
                with self.assertRaises(ValueError):
                    h.save_predictions(path, [0], [1], [2], bad)
                self.assertFalse(path.exists())
