"""Recompute the v2 test confusion matrix from a locally trained model."""

import argparse
import json
import sys

import numpy as np

from benchmark import labels, metrics
from classic import data
from fetch import root, weights
from predict import load_model


def compare(row, truth, predictions):
    """Compare counts, never rounded percentages or machine-specific timings."""
    expected = np.asarray(row["matrix"])
    measured = metrics(truth, predictions)
    matrix = np.asarray(measured["matrix"])
    if (
        row["model"] != "Mirror kernel v2"
        or expected.shape != matrix.shape
        or expected.dtype.kind not in "iu"
        or (expected < 0).any()
        or not np.array_equal(expected.sum(1), matrix.sum(1))
    ):
        raise ValueError("unexpected reference matrix or test class counts")
    changes = [
        {
            "actual": labels[i],
            "predicted": labels[j],
            "reference": int(expected[i, j]),
            "local": int(matrix[i, j]),
        }
        for i, j in zip(*np.nonzero(matrix != expected), strict=True)
    ]
    return {
        "matched": not changes,
        "correct": int(matrix.trace()),
        "reference_correct": int(expected.trace()),
        "labels": labels,
        **measured,
        "changes": changes,
    }


def replay():
    if not (weights / "v2.npz").is_file():
        raise ValueError("missing models/v2.npz. Run fetch.py and train_v2.py first")
    reference = json.loads((root / "results.json").read_text(encoding="utf-8"))
    if reference["labels"] != labels:
        raise ValueError("reference label order does not match the classifier")
    (row,) = (r for r in reference["results"] if r["model"] == "Mirror kernel v2")
    # Re-open verified test shards. Do not use stored predictions or test metrics.
    images, truth = data(False)
    model = load_model("v2")
    scores = model.batch(images) / model.prior**model.power
    if scores.shape != (len(truth), len(labels)) or not np.isfinite(scores).all():
        raise ValueError("invalid scores from the local model")
    return compare(row, truth, scores.argmax(1))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json", action="store_true", help="emit the matrix and changed cells"
    )
    args = parser.parse_args(argv)
    try:
        result = replay()
    except (KeyError, OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        print(
            f"{'MATCH' if result['matched'] else 'DIFF'} | "
            f"{result['correct']}/{result['n']} | accuracy {result['accuracy']:.2%} | "
            f"macro F1 {result['macro_f1']:.2%} | {len(result['changes'])} changed cells"
        )
        for cell in result["changes"]:
            print(
                f"{cell['actual']} -> {cell['predicted']}: "
                f"reference {cell['reference']}, local {cell['local']}"
            )
    return 0 if result["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
