"""Write the verified FER2013 test split to the browser detector's stdin."""

import argparse
import subprocess
from pathlib import Path

from benchmark import samples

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
    script = Path(__file__).resolve().parents[1] / "scripts" / "check_frames.cjs"
    frames = bytearray()
    for image, label in samples():
        if image.size != (48, 48):
            raise ValueError("unexpected image size")
        frames.append(label)
        frames.extend(image.convert("L").tobytes())
    if len(frames) != 7178 * 2305:
        raise ValueError("incomplete test split")
    command = ["node", script]
    if args.frames:
        command.append("--frames")
    if args.check:
        command.append("--check")
    subprocess.run(command, input=frames, check=True)
