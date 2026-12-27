"""Run the tests for the shipped journal without a webcam, packages or network."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(
        list(map(str, args)),
        cwd=ROOT,
        check=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


if __name__ == "__main__":
    node = shutil.which("node")
    if not node:
        raise SystemExit("Install Node.js 22 or newer to run browser tests")
    run(sys.executable, "-m", "journal", "--check")
    run(sys.executable, "-m", "unittest", "discover", "-s", "journal/tests", "-v")
    run(node, "--test", *sorted((ROOT / "journal/tests").glob("*.test.cjs")))
