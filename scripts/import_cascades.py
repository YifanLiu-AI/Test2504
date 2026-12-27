"""Compile the pinned OpenCV face cascade into an offline browser asset.

No network calls. The upstream distribution notices travel with the data,
including when the app is downloaded as one HTML file.
"""

import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree

DEST = Path(__file__).resolve().parents[1] / "journal" / "vision" / "models.js"
SOURCE = "https://raw.githubusercontent.com/opencv/opencv/4.12.0/data/haarcascades/"
INPUTS = {
    "face": (
        "haarcascade_frontalface_alt.xml",
        "6281df13459cc218ff047d02b2ae3859b12ff14a93ffe8952f7b33fad7b9697b",
    ),
}


def number(text):
    value = float(text)
    return int(value) if value.is_integer() else float(f"{value:.9g}")


def build(directory):
    models = {}
    header = []
    for key, (name, digest) in INPUTS.items():
        body = (directory / name).read_bytes()
        if hashlib.sha256(body).hexdigest() != digest:
            raise ValueError(f"unexpected input file: {name}")
        header.append(SOURCE + name)
        header.append(body.decode().split("<!--", 1)[1].split("-->", 1)[0].strip())
        data = ElementTree.fromstring(body).find("cascade")
        features = []
        for feature in data.find("features"):
            if int(feature.findtext("tilted", "0")):
                raise ValueError("expected upright rectangles")
            rects = [[number(x) for x in r.text.split()] for r in feature.find("rects")]
            features.append(rects)
        stages = []
        for stage in data.find("stages"):
            trees = []
            for node in stage.find("weakClassifiers"):
                left, right, idx, threshold = node.findtext("internalNodes").split()
                if (left, right) != ("0", "-1"):
                    raise ValueError("only two-leaf stumps supported")
                leaves = [number(x) for x in node.findtext("leafValues").split()]
                trees.append([number(threshold), *leaves, *features[int(idx)]])
            stages.append([number(stage.findtext("stageThreshold")), trees])
        models[key] = {
            "width": int(data.findtext("width")),
            "height": int(data.findtext("height")),
            "stages": stages,
        }
    text = "/*\n" + "\n\n".join(header) + "\n*/\n"
    text += "const FaceModels = " + json.dumps(models, separators=(",", ":")) + ";\n"
    text += 'if (typeof module !== "undefined") module.exports = FaceModels;\n'
    return text


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    bundle = build(args.directory)
    if args.check:
        if DEST.read_text(encoding="utf-8") != bundle:
            cli.error("models.js is out of date")
    else:
        DEST.write_bytes(bundle.encode("utf-8"))
