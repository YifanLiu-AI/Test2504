"""Bundle the journal, including the worker, as one portable page."""

from __future__ import annotations

import argparse
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
PAGE = SOURCE.parent / "EmotiSense.html"
WORKER = [
    "vision/models.js",
    "vision/detector.js",
    "vision/weights.js",
    "vision/expression.js",
    "vision/worker.js",
]
APP = ["core.js", "store.js", "camera.js", "ui/app.js"]


def render() -> str:
    page = (SOURCE / "ui/index.html").read_text(encoding="utf-8")
    for marker, files in (
        ("/*STYLE*/", ["ui/style.css"]),
        ("/*WORKER*/", WORKER),
        ("/*APP*/", APP),
    ):
        content = "\n".join((SOURCE / name).read_text(encoding="utf-8") for name in files)
        if page.count(marker) != 1 or "</script" in content.lower() or "</style" in content.lower():
            raise ValueError(f"invalid HTML boundary: {marker}")
        page = page.replace(marker, content)
    return page


def verify() -> None:
    if not PAGE.is_file() or PAGE.read_text(encoding="utf-8") != render():
        raise SystemExit("Run python -m journal.build to refresh EmotiSense.html")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare without modifying the file")
    if parser.parse_args().check:
        verify()
        print("OK: EmotiSense.html matches the sources")
    else:
        PAGE.write_bytes(render().encode("utf-8"))
        print(PAGE.name)


if __name__ == "__main__":
    main()
