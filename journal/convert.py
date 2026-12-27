"""Convert a v3 SQLite journal to a browser backup without touching the original."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def convert(source: Path, zone: str | None = None) -> dict:
    tz = timezone.utc if zone == "UTC" else ZoneInfo(zone) if zone else None
    entries = []
    uri = source.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        sql = (
            "SELECT id, timestamp, emotion, probability FROM emotion_records ORDER BY timestamp, id"
        )
        for identifier, seconds, label, probability in db.execute(sql):
            if (
                not isinstance(label, str)
                or not label.strip()
                or len(label.encode("utf-16-le")) > 80
                or any(ord(c) < 32 for c in label)
                or not isinstance(seconds, (int, float))
                or not math.isfinite(seconds)
                or not isinstance(probability, (int, float))
                or not 0 <= probability <= 100
            ):
                raise ValueError(f"Invalid data in row {identifier}. No backup created.")
            original = json.dumps([identifier, seconds, label, probability], ensure_ascii=False)
            local = datetime.fromtimestamp(seconds, tz)
            if local.year < 1000:
                raise ValueError("Expected a four-digit year")
            entries.append(
                {
                    "id": "sqlite-" + hashlib.sha256(original.encode()).hexdigest()[:32],
                    "at": local.replace(tzinfo=None).isoformat(timespec="seconds"),
                    "label": label.strip(),
                    "source": "legacy",
                    "score": probability,
                    "note": "",
                }
            )
    if not entries:
        raise ValueError("No rows in emotion_records")
    return {"format": "emotisense.journal/1", "entries": entries}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("output", type=Path, help="Choose a new .json filename")
    parser.add_argument(
        "--zone", help="IANA time zone of recording, e.g. Asia/Shanghai. Defaults to local time"
    )
    args = parser.parse_args()
    if args.output.suffix.lower() != ".json":
        parser.error("Choose a .json output path")
    try:
        result = convert(args.database, args.zone)
        payload = (json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        if len(payload) > 64 * 1024**2:
            raise ValueError("Backup exceeds the browser import limit of 64 MiB.")
        with args.output.open("xb") as out:
            out.write(payload)
    except (sqlite3.Error, ValueError, OSError, OverflowError, ZoneInfoNotFoundError) as err:
        parser.error(str(err))
    print(f"{len(result['entries'])} entries -> {args.output}")


if __name__ == "__main__":
    main()
