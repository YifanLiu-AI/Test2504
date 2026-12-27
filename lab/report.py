"""Assemble measured results or regenerate the portable report without a dataset."""

import argparse
import json
from html import escape

import numpy as np

from benchmark import labels, models
from fetch import assets, cache, root, weights


def read(name):
    return json.loads((cache / (name + ".json")).read_text(encoding="utf-8"))


def assemble():
    results = []
    for k in ["linear", "fisher", "kernel"]:
        row = read(k)
        row["bytes"] = (weights / (k + ".npz")).stat().st_size
        row["type"] = "经典"
        results.append(row)
    run = read("cpu-0")
    for row in run["results"]:
        row["bytes"] = assets[row["model"] + ".onnx"][1]
        row["type"] = "神经"
        results.append(row)
    for row in results:
        cm = np.array(row["matrix"])
        assert cm.sum(1).tolist() == [958, 111, 1024, 1774, 1233, 1247, 831]
        assert abs(cm.trace() / 7178 - row["accuracy"]) < 1e-8
        assert (
            abs((2 * cm.diagonal() / (cm.sum(0) + cm.sum(1))).mean() - row["macro_f1"])
            < 1e-8
        )
    assert len(results) == 7
    timing = read("timing")
    for key, row in zip(
        ["linear", "fisher", "kernel"] + [r["model"] for r in results[3:]], results
    ):
        row["initial_ms"] = [row["p50"], row["p95"]]
        row["p50"], row["p95"] = timing[key]
    v2 = read("v2")
    pair_v2 = read("v2-b0")
    cm = np.array(v2["matrix"])
    assert np.array_equal(cm.sum(1), np.array(results[2]["matrix"]).sum(1))
    assert abs(cm.trace() / 7178 - v2["accuracy"]) < 1e-8
    assert (
        abs((2 * cm.diagonal() / (cm.sum(0) + cm.sum(1))).mean() - v2["macro_f1"])
        < 1e-8
    )
    assert pair_v2["all"]["mirror"] == cm.trace()
    b0 = next(r for r in results if r["model"] == "enet_b0_8_va_mtl")
    assert pair_v2["all"]["b0"] == np.trace(b0["matrix"])
    v2.update(
        type="经典",
        bytes=(weights / "v2.npz").stat().st_size,
        p50=timing["v2"][0],
        p95=timing["v2"][1],
    )
    results.append(v2)
    run["v2_vs_b0"] = pair_v2
    cpu = timing.get("_cpu", run["platform"])
    run["timing"] = f"{cpu}, seed 42, 256 samples, 8 warmups, batch=1, ms"
    pair = read("paired")
    assert sum(pair.values()) == 7178
    assert pair["kernel_only"] - pair["mbf_only"] == round(
        (results[2]["accuracy"] - results[3]["accuracy"]) * 7178
    )
    run["kernel_vs_mbf"] = pair
    run["results"] = results
    return run


def render(run):
    results = run["results"]
    names = [
        "HOG + LBP + Ridge",
        "Fisher + Ridge",
        "Mirror kernel + Ridge",
        *models,
        "Mirror kernel v2",
    ]
    if run["labels"] != labels or [r["model"] for r in results] != names:
        raise ValueError("expected the eight FER2013 methods in report order")
    v2 = results[7]
    b0 = next(r for r in results if r["model"] == "enet_b0_8_va_mtl")
    linear, fisher, old = results[:3]
    pair_v2 = run["v2_vs_b0"]
    pair = run["kernel_vs_mbf"]
    for row in results:
        cm = np.asarray(row["matrix"])
        if (
            cm.shape != (7, 7)
            or cm.dtype.kind not in "iu"
            or (cm < 0).any()
            or cm.sum(1).tolist() != [958, 111, 1024, 1774, 1233, 1247, 831]
            or cm.sum() != row["n"]
        ):
            raise ValueError("unexpected confusion matrix")
        f1 = 2 * cm.diagonal() / (cm.sum(0) + cm.sum(1))
        if (
            np.shape(row["f1"]) != (7,)
            or not np.isclose(cm.trace() / cm.sum(), row["accuracy"], rtol=0, atol=1e-8)
            or not np.allclose(f1, row["f1"], rtol=0, atol=1e-8)
            or not np.isclose(f1.mean(), row["macro_f1"], rtol=0, atol=1e-8)
            or not 0 <= row["p50"] <= row["p95"]
            or row["bytes"] <= 0
        ):
            raise ValueError("metrics do not match report data")
    for row in (fisher, old):
        if (
            any(type(row[k]) is not int or row[k] < 0 for k in ("fixed", "lost"))
            or row["fixed"] > linear["n"] - np.trace(linear["matrix"])
            or row["lost"] > np.trace(linear["matrix"])
            or row["fixed"] - row["lost"]
            != np.trace(row["matrix"]) - np.trace(linear["matrix"])
        ):
            raise ValueError("inconsistent changes relative to the linear baseline")
    if (
        any(
            type(pair[k]) is not int or pair[k] < 0
            for k in ("kernel_only", "mbf_only", "both", "neither")
        )
        or sum(pair.values()) != old["n"]
        or pair["both"] + pair["kernel_only"] != np.trace(old["matrix"])
        or pair["both"] + pair["mbf_only"] != np.trace(results[3]["matrix"])
    ):
        raise ValueError("inconsistent kernel vs MobileFaceNet paired counts")
    diff = np.diag(v2["matrix"]) - np.diag(b0["matrix"])
    for sample in ("all", "unique"):
        counts = pair_v2[sample]
        fields = ("both", "neither", "mirror_only", "b0_only")
        if (
            any(
                type(counts[k]) is not int or counts[k] < 0
                for k in (*fields, "n", "mirror", "b0")
            )
            or counts["n"] != (7178 if sample == "all" else 7092)
            or any(counts[k] > pair_v2["all"][k] for k in fields)
            or sum(counts[k] for k in fields) != counts["n"]
            or counts["both"] + counts["mirror_only"] != counts["mirror"]
            or counts["both"] + counts["b0_only"] != counts["b0"]
            or not np.isclose(
                (counts["mirror"] - counts["b0"]) / counts["n"], counts["difference"]
            )
        ):
            raise ValueError("inconsistent paired counts")
        lo, hi = counts["bootstrap95"]
        if not -1 <= lo <= counts["difference"] <= hi <= 1:
            raise ValueError("invalid paired interval")
    all_counts = pair_v2["all"]
    if (
        all_counts["mirror"] != np.trace(v2["matrix"])
        or all_counts["b0"] != np.trace(b0["matrix"])
        or all_counts["n"] != v2["n"]
    ):
        raise ValueError("paired results do not match the matrices")
    template = (root / "report.template.html").read_text(encoding="utf-8")
    template = template.replace("__K__", str(pair["kernel_only"])).replace(
        "__M__", str(pair["mbf_only"])
    )
    all_rows = pair_v2["all"]
    unique = pair_v2["unique"]
    fields = {
        "CPU": escape(run["timing"].split(", seed")[0]),
        "B0": f"{b0['accuracy']:.2%}",
        "B0HITS": f"{all_rows['b0']:,}",
        "V2HITS": f"{all_rows['mirror']:,}",
        "FISHER": f"{fisher['accuracy']:.2%}",
        "FISHERSIZE": f"{fisher['bytes'] / 1024:.0f}",
        "FEARSURPRISE": f"{diff[2] + diff[6]:+d}",
        "ANGERDISGUST": f"{diff[0] + diff[1]:+d}",
        "LDISGUST": str(linear["matrix"][1][1]),
        "KDISGUST": str(old["matrix"][1][1]),
        "KFIX": f"{old['fixed']:,}",
        "KLOST": f"{old['lost']:,}",
        "KDIFF": f"{old['fixed'] - old['lost']:+d}",
        "KSIZE": f"{old['bytes'] / (1024 * 1024):.0f}",
        "MDIFF": f"{pair['kernel_only'] - pair['mbf_only']:+d}",
        "FFIX": f"{fisher['fixed']:,}",
        "FLOST": f"{fisher['lost']:,}",
        "UNIQUE": f"{unique['n']:,}",
        "V2": f"{v2['accuracy']:.2%}",
        "GAP": f"{100 * all_rows['difference']:.2f}",
        "NET": str(all_rows["mirror"] - all_rows["b0"]),
        "ONLY": str(all_rows["mirror_only"]),
        "BONLY": str(all_rows["b0_only"]),
        "LO": f"{100 * all_rows['bootstrap95'][0]:.2f}",
        "HI": f"{100 * all_rows['bootstrap95'][1]:.2f}",
        "UNIQ": f"{100 * unique['difference']:.2f}",
    }
    for key, value in fields.items():
        template = template.replace("__" + key + "__", value)
    payload = json.dumps(results, ensure_ascii=False, allow_nan=False).replace(
        "<", chr(92) + "u003c"
    )
    return template.replace("__RESULTS__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--from-results", action="store_true", help="regenerate HTML from results.json"
    )
    source.add_argument(
        "--check",
        action="store_true",
        help="check the committed report without writing",
    )
    args = parser.parse_args()
    data = root / "results.json"
    output = root / "EmotiSense.html"
    recorded = args.from_results or args.check
    run = json.loads(data.read_text(encoding="utf-8")) if recorded else assemble()
    page = render(run)
    if args.check:
        if output.read_text(encoding="utf-8") != page:
            parser.error("stale HTML: regenerate with --from-results")
        print("PASS: eight matrices, paired results and HTML agree")
        return
    if not recorded:
        data.write_text(
            json.dumps(run, ensure_ascii=False, indent=2, allow_nan=False),
            encoding="utf-8",
        )
    output.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
