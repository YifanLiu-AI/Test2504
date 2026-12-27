"""Default to the local journal. Keep explicit v3 commands available."""

import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("doctor", "run", "report", "--config", "legacy"):
        if sys.argv[1] == "legacy":
            sys.argv.pop(1)
        sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
        from emotisense.cli import main as launch
    else:
        from journal.__main__ import main as launch
    launch()


if __name__ == "__main__":
    main()
