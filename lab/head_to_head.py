"""Pair the journal classifier and EfficientNet-B0 on identical FER2013 crops."""

import argparse
import contextlib
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from benchmark import evaluate, labels, metrics, samples
from check_frames import browser_run
from compare_b0 import paired
from fetch import assets, cache, download, root, verify
from predict import load_model

BASELINE = "enet_b0_8_va_mtl"
REFERENCE = root / "journal-vs-b0.json"


def required():
    return [
        name
        for name in assets
        if name.endswith(".tar") and not name.startswith("train-")
    ] + [BASELINE + ".onnx"]


def check_assets(fetch):
    if fetch:
        cache.mkdir(exist_ok=True)
    for name in required():
        if fetch:
            download(name)
        if not verify(name):
            raise ValueError(
                f"Missing or invalid {name}. Add --fetch to download the test assets."
            )


def scores(truth, predictions, baseline, unique):
    """Validate integer labels before computing paired counts on two subsets."""
    metrics(truth, predictions)
    metrics(truth, baseline)
    y = np.asarray(truth)
    ours = np.asarray(predictions)
    b0 = np.asarray(baseline)
    idx = np.asarray(unique)
    if (
        idx.dtype.kind not in "iu"
        or idx.ndim != 1
        or idx.size == 0
        or idx.min() < 0
        or idx.max() >= len(y)
        or np.unique(idx).size != idx.size
    ):
        raise ValueError("invalid unique image indices")
    return {"all": paired(y, ours, b0), "unique": paired(y[idx], ours[idx], b0[idx])}


def save_predictions(path, truth, base, journal, v2=None):
    """Write paired integer labels in source order, without any images or paths."""
    columns = {"truth": truth, "b0": base, "journal": journal}
    if v2 is not None:
        columns["v2"] = v2
    for values in columns.values():
        metrics(truth, values)
    # A second run should never replace the file we want to compare against.
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["index0", *columns])
        writer.writerows(zip(range(len(truth)), *columns.values(), strict=True))


def evaluate_pair(include_v2, *, predictions=None):
    items = list(samples())
    truth = np.array([label for _, label in items])
    seen = set()
    unique = []
    for i, (im, _) in enumerate(items):
        key = im.convert("L").tobytes()
        if key not in seen:
            unique.append(i)
            seen.add(key)

    js = browser_run(items, predictions=True)
    compact = js.pop("predictions")
    if js["labels"] != labels or js["matrix"] != metrics(truth, compact)["matrix"]:
        raise ValueError("inconsistent label order or JavaScript predictions")
    base = []
    row = evaluate(BASELINE, "cpu", items, predictions=base)
    if row["matrix"] != metrics(truth, base)["matrix"]:
        raise ValueError("inconsistent B0 predictions")
    result = {
        "labels": labels,
        "baseline": BASELINE,
        "b0_matrix": row["matrix"],
        "journal_matrix": js["matrix"],
        "journal_vs_b0": scores(truth, compact, base, unique),
    }
    predicted = None
    if include_v2:
        model = load_model("v2")
        images = np.stack([np.asarray(im.convert("L")) for im, _ in items])
        raw = model.batch(images) / model.prior**model.power
        if raw.shape != (len(items), len(labels)) or not np.isfinite(raw).all():
            raise ValueError("invalid v2 scores")
        predicted = raw.argmax(1)
        result["v2_matrix"] = metrics(truth, predicted)["matrix"]
        result["v2_vs_b0"] = scores(truth, predicted, base, unique)
    if predictions is not None:
        save_predictions(predictions, truth, base, compact, predicted)
    return result


def reference(include_v2):
    recorded = json.loads(REFERENCE.read_text(encoding="utf-8"))
    if include_v2:
        full = json.loads((root / "results.json").read_text(encoding="utf-8"))
        (row,) = (r for r in full["results"] if r["model"] == "Mirror kernel v2")
        recorded.update(v2_vs_b0=full["v2_vs_b0"], v2_matrix=row["matrix"])
    return recorded


def describe(name, pair):
    stats = pair["all"]
    lo, hi = stats["bootstrap95"]
    return (
        f"{name} {stats['mirror']}/{stats['n']} vs B0 {stats['b0']}/{stats['n']} | "
        f"{stats['difference'] * 100:+.2f} pp | paired 95% interval {lo * 100:.2f} to {hi * 100:.2f} pp"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="download four test shards and one reference (55 MB)",
    )
    parser.add_argument(
        "--v2",
        action="store_true",
        help="also evaluate the locally trained research model",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare matrices and paired counts with the repository",
    )
    parser.add_argument(
        "--json", action="store_true", help="print only aggregate results to stdout"
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        help="save one line per test crop to a new CSV, without images or filenames",
    )
    args = parser.parse_args(argv)
    try:
        with contextlib.redirect_stdout(sys.stderr):
            if args.predictions is not None and args.predictions.exists():
                raise ValueError(
                    f"Choose a new file: {args.predictions} already exists."
                )
            if args.v2:
                from fetch import weights

                if not (weights / "v2.npz").is_file():
                    raise ValueError("Run train_v2.py first or omit --v2.")
            check_assets(args.fetch)
            result = evaluate_pair(args.v2, predictions=args.predictions)
        changed = []
        if args.check:
            expected = reference(args.v2)
            changed = [
                k
                for k in sorted(result.keys() | expected.keys())
                if result.get(k) != expected.get(k)
            ]
        if args.json:
            print(json.dumps(result, indent=2, allow_nan=False))
        else:
            print(describe("Journal", result["journal_vs_b0"]))
            if args.v2:
                print(describe("Mirror v2", result["v2_vs_b0"]))
        if args.check:
            print(
                "DIFF: " + ", ".join(changed) if changed else "MATCH", file=sys.stderr
            )
        return int(bool(changed))
    except (
        OSError,
        ValueError,
        KeyError,
        ImportError,
        subprocess.CalledProcessError,
    ) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
