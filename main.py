"""EmotiSense desktop launcher. The portable journal also runs with python -m journal."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    first = args[0] if args else ""
    if first in {"journal", "--check", "--port", "--no-browser"} or first.startswith("--port="):
        from journal.__main__ import main as open_journal

        open_journal(args[1:] if first == "journal" else args)
        return

    if first == "legacy":
        args.pop(0)
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))

    from emotisense.cli import main as desktop

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    desktop(args)


if __name__ == "__main__":
    main()
