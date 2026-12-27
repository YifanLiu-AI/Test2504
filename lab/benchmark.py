"""Offline, batch-one FER2013 evaluation. Inputs are already cropped faces."""

import argparse
import io
import json
import platform
import tarfile
import time

import numpy as np
from PIL import Image

from fetch import assets, cache, verify

labels = ["angry", "disgusted", "fearful", "happy", "neutral", "sad", "surprised"]
models = ["mbf_va_mtl", "enet_b0_8_va_mtl", "enet_b2_7", "mobilevit_va_mtl"]


def samples(train=False):
    for file in sorted(
        x for x in assets if x.endswith(".tar") and x.startswith("train-") == train
    ):
        if not verify(file):
            raise ValueError("Run fetch.py first: " + file)
        with tarfile.open(cache / file) as t:
            members = {i.name: i for i in t}
            for info in members.values():
                if info.name.endswith(".jpg"):
                    y = int(t.extractfile(members[info.name[:-3] + "cls"]).read())
                    if not 0 <= y < 7:
                        raise ValueError("invalid label")
                    with Image.open(io.BytesIO(t.extractfile(info).read())) as im:
                        yield im.convert("RGB"), y


def metrics(y, p):
    y, p = np.asarray(y), np.asarray(p)
    if y.ndim != 1 or y.size == 0 or p.shape != y.shape:
        raise ValueError("empty or unpaired inputs")
    for ids in (y, p):
        if ids.dtype.kind not in "iu" or (ids < 0).any() or (ids >= len(labels)).any():
            raise ValueError("expected integer label indices in the range 0..6")
    cm = np.zeros((7, 7), int)
    np.add.at(cm, (y, p), 1)
    tp = cm.diagonal()
    f1 = 2 * tp / np.maximum(1, cm.sum(0) + cm.sum(1))
    return {
        "n": len(y),
        "accuracy": float(tp.sum() / len(y)),
        "macro_f1": float(f1.mean()),
        "f1": f1.tolist(),
        "matrix": cm.tolist(),
    }


def predict7(raw):
    if raw.shape not in [(7,), (10,)] or not np.isfinite(raw).all():
        raise ValueError("invalid model output")
    return raw if len(raw) == 7 else raw[[0, 2, 3, 4, 5, 6, 7]]


def session(name, backend):
    import onnxruntime as ort

    file = name + ".onnx"
    if not verify(file):
        raise ValueError("Run fetch.py first: " + file)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    opts.inter_op_num_threads = 1
    providers = ["CPUExecutionProvider"]
    if backend == "coreml":
        if "CoreMLExecutionProvider" not in ort.get_available_providers():
            raise RuntimeError("Core ML unavailable")
        providers.insert(
            0,
            (
                "CoreMLExecutionProvider",
                {"ModelFormat": "MLProgram", "MLComputeUnits": "ALL"},
            ),
        )
        opts.add_free_dimension_override_by_name("batch_size", 1)
    s = ort.InferenceSession(str(cache / file), opts, providers=providers)
    if backend == "coreml" and "CoreMLExecutionProvider" not in s.get_providers():
        raise RuntimeError("Core ML not enabled")
    return s


def evaluate(name, backend, items, *, predictions=None):
    s = session(name, backend)
    inp = s.get_inputs()[0]
    size = inp.shape[-1]
    mean, std = (
        ([0.5] * 3, [0.5] * 3)
        if name.startswith("mbf")
        else ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    )
    mean, std = np.array(mean, np.float32), np.array(std, np.float32)

    def run(im):
        x = (
            np.asarray(im.resize((size, size), Image.Resampling.BILINEAR), np.float32)
            / 255
        )
        batch = np.ascontiguousarray(((x - mean) / std).transpose(2, 0, 1)[None])
        return predict7(s.run(None, {inp.name: batch})[0][0])

    for _ in range(8):
        run(items[0][0])
    pred = []
    times = []
    for i, (im, y) in enumerate(items):
        start = time.perf_counter_ns()
        pred.append(int(run(im).argmax()))
        times.append((time.perf_counter_ns() - start) / 1e6)
        if (i + 1) % 1800 == 0:
            print(name, i + 1, flush=True)
    if predictions is not None:
        predictions.extend(pred)
    result = metrics([y for _, y in items], pred)
    result.update(
        model=name,
        providers=s.get_providers(),
        size=size,
        p50=float(np.median(times)),
        p95=float(np.percentile(times, 95)),
    )
    print(
        name,
        result["n"],
        result["accuracy"],
        result["macro_f1"],
        result["p50"],
        flush=True,
    )
    return result


if __name__ == "__main__":
    import onnxruntime as ort

    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--backend", choices=["cpu", "coreml"], default="cpu")
    parser.add_argument("--models", choices=models, nargs="+", default=models)
    args = parser.parse_args()
    items = list(samples())
    print(len(items), np.bincount([y for _, y in items]), flush=True)
    if args.limit:
        idx = np.random.default_rng(42).permutation(len(items))[: args.limit]
        items = [items[i] for i in idx]
    results = []
    for name in args.models:
        results.append(evaluate(name, args.backend, items))
        dest = cache / f"{args.backend}-{args.limit}.json"
        dest.write_text(
            json.dumps(
                {
                    "labels": labels,
                    "ort": ort.__version__,
                    "platform": platform.platform(),
                    "results": results,
                },
                indent=2,
            )
        )
