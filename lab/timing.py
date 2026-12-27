"""Repeat latency on the same 256 items, one method at a time."""

import json
import platform
import time

import numpy as np

from benchmark import cache, evaluate, models, samples
from predict import load_model


def main():
    items = list(samples())
    selection = np.random.default_rng(42).permutation(len(items))[:256]
    rows = [items[i] for i in selection]
    times = {"_cpu": f"{platform.system()} {platform.machine()} CPU"}
    for name in ["linear", "fisher", "kernel", "v2"]:
        f = load_model(name)
        for _ in range(8):
            f(np.asarray(rows[0][0].convert("L")))
        dt = []
        for im, _ in rows:
            tick = time.perf_counter_ns()
            f(np.asarray(im.convert("L"))).argmax()
            dt.append((time.perf_counter_ns() - tick) / 1e6)
        times[name] = [float(np.median(dt)), float(np.percentile(dt, 95))]
    for name in models:
        run = evaluate(name, "cpu", rows)
        times[name] = [run["p50"], run["p95"]]
    (cache / "timing.json").write_text(json.dumps(times, indent=2))


if __name__ == "__main__":
    main()
