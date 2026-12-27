"""Write verified FER2013 crops to the JavaScript reader's stdin."""

import argparse
import json
import subprocess
from pathlib import Path

from benchmark import samples


def browser_run(items, *, framed=False, check=False, predictions=False):
    """Return aggregate counts, and optionally one label index per aligned crop."""
    if framed and predictions:
        raise ValueError("Paired tests need one prediction per crop")
    script = Path(__file__).resolve().parents[1] / "scripts" / "check_frames.cjs"
    frames = bytearray()
    for image, label in items:
        if image.size != (48, 48) or not 0 <= label < 7:
            raise ValueError("unexpected image size or label")
        frames.append(label)
        frames.extend(image.convert("L").tobytes())
    if len(frames) != 7178 * 2305:
        raise ValueError("incomplete test split")
    command = ["node", script]
    if framed:
        command.append("--frames")
    if check:
        command.append("--check")
    if predictions:
        command.append("--predictions")
    data = subprocess.check_output(command, input=frames)
    return json.loads(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--frames",
        action="store_true",
        help="Include face localization on a gray surround",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare every matrix cell with the recorded run",
    )
    args = parser.parse_args()
    print(
        json.dumps(
            browser_run(samples(), framed=args.frames, check=args.check), indent=2
        )
    )
