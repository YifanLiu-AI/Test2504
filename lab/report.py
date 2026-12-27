import json

import numpy as np

from fetch import assets, cache, root, weights


def read(name):
    return json.loads((cache / (name + ".json")).read_text())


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
    run["timing"] = "Apple M4 CPU, seed 42, 256 samples, 8 warmups, batch=1, ms"
    pair = read("paired")
    assert sum(pair.values()) == 7178
    assert pair["kernel_only"] - pair["mbf_only"] == round(
        (results[2]["accuracy"] - results[3]["accuracy"]) * 7178
    )
    run["kernel_vs_mbf"] = pair
    run["results"] = results
    (root / "results.json").write_text(json.dumps(run, ensure_ascii=False, indent=2))
    template = (root / "report.template.html").read_text()
    template = template.replace("__K__", str(pair["kernel_only"])).replace(
        "__M__", str(pair["mbf_only"])
    )
    all_rows = pair_v2["all"]
    unique = pair_v2["unique"]
    fields = {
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
    (root / "EmotiSense.html").write_text(
        template.replace("__RESULTS__", json.dumps(results, ensure_ascii=False))
    )


if __name__ == "__main__":
    assemble()
