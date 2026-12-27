"""Offline CLI for an already-cropped, consenting face image."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from features import descriptors
from fetch import weights


def load_model(method):
    scripts = {
        "linear": "classic",
        "kernel": "nonlinear",
        "fisher": "fisher",
        "v2": "train_v2",
    }
    if method not in scripts:
        raise ValueError("unknown method")
    path = weights / (method + ".npz")
    if not path.is_file():
        chain = "classic.py, then " if method in ("kernel", "fisher") else ""
        raise ValueError(
            f"Missing {path.name}. Run fetch.py, then {chain}{scripts[method]}.py in lab/"
        )
    with np.load(path, allow_pickle=False) as f:
        if method == "v2":
            from multiscale import Mirror

            return Mirror(f)
        params = dict(f)
    w = params.pop("w")
    b = params.pop("b")
    if method == "linear":
        k = int(params["k"])
        return lambda a: descriptors(a[None])[k][0] @ w + b
    scale = params.pop("prior") ** params.pop("power")
    if method == "kernel":
        from nonlinear import map_batch

        encode = map_batch
    else:
        from fisher import encode

    def predict(a):
        x = descriptors(np.stack([a, a[:, ::-1]]))[1]
        return (encode(x, **params).mean(0) @ w + b) / scale

    return predict


def read_crop(path):
    with Image.open(path) as im:
        if im.width * im.height > 16000000:
            raise ValueError("image exceeds 16 MP")
        if min(im.size) < 24:
            raise ValueError("图像过小，请使用至少 24×24 的人脸裁剪图")
        crop = np.asarray(
            ImageOps.exif_transpose(im)
            .convert("L")
            .resize((48, 48), Image.Resampling.BILINEAR)
        )

        if float(crop.std()) < 2:
            raise ValueError("图像近乎纯色，无法提取有效纹理")
        return crop


def main():
    from benchmark import labels

    parser = argparse.ArgumentParser(
        description="本地表情标签实验，仅接受已经裁剪的人脸。输出为排序分数，不是概率。"
    )
    parser.add_argument("crop", type=Path)
    parser.add_argument(
        "--method", choices=["linear", "kernel", "fisher", "v2"], default="fisher"
    )
    args = parser.parse_args()
    try:
        score = load_model(args.method)(read_crop(args.crop))
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            [
                {"label": labels[i], "score": round(float(score[i]), 6)}
                for i in score.argsort()[::-1][:3]
            ],
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
