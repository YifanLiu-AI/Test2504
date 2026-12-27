"""Render a standalone, accessible FER2013 chart for the GitHub README."""

import argparse
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
LABELS = [
    ("angry", "愤怒"),
    ("disgusted", "厌恶"),
    ("fearful", "恐惧"),
    ("happy", "高兴"),
    ("neutral", "中性"),
    ("sad", "悲伤"),
    ("surprised", "惊讶"),
]


def chart(data):
    if data["labels"] != [key for key, _ in LABELS]:
        raise ValueError("unexpected label order")
    (study,) = (r for r in data["results"] if r["model"] == "Mirror kernel v2")
    rows = []
    for i, (row, (_, name)) in enumerate(zip(study["matrix"], LABELS, strict=True)):
        total = sum(row)
        rows.append((row[i] / total, name, row[i], total))
    rows.sort(reverse=True)
    total = sum(t for _, _, _, t in rows)
    hits = sum(c for _, _, c, _ in rows)
    summary = "，".join(f"{name} {rate:.1%}" for rate, name, _, _ in rows)
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="880" height="450" '
        'viewBox="0 0 880 450" role="img" aria-labelledby="title desc">',
        '<title id="title">镜像核 v2 在七种表情上的识别结果</title>',
        f'<desc id="desc">FER2013 各类召回率。{summary}。</desc>',
        '<rect width="880" height="450" rx="22" fill="#112d32"/>',
        '<g font-family="system-ui, sans-serif" fill="#f9fcf9">',
        '<text x="32" y="44" font-weight="650" font-size="25">哪种表情最好认？</text>',
        '<text x="848" y="43" font-size="17" text-anchor="end" fill="#bed9d3">'
        "FER2013   /   Mirror kernel v2</text>",
        '<path d="M32 67H848M32 390H848" stroke="#376064"/>',
    ]
    for i, (rate, name, correct, count) in enumerate(rows):
        y = 100 + 44 * i
        tint = "#88e1c2" if i < 2 else "#92c5dc"
        out.extend(
            [
                f'<text x="34" y="{y + 6}" font-size="21">{name}</text>',
                f'<rect x="112" y="{y - 10}" width="468" height="17" rx="5" fill="#284a4f"/>',
                f'<rect x="112" y="{y - 10}" width="{468 * rate:.2f}" height="17" '
                f'rx="5" fill="{tint}"/>',
                f'<text x="670" y="{y + 6}" font-size="21" text-anchor="end" '
                f'font-weight="650">{rate:.1%}</text>',
                f'<text x="847" y="{y + 6}" font-size="18" text-anchor="end" '
                f'fill="#c0d6da">{correct:,} / {count:,}</text>',
            ]
        )
    out.extend(
        [
            '<text x="34" y="426" font-size="17" fill="#bed9d3">条形长度表示该类照片中认对的比例</text>',
            '<text x="847" y="427" text-anchor="end" font-size="20" fill="#88e1c2">'
            f"共认对 {hits:,} / {total:,} 张</text>",
            "</g></svg>",
        ]
    )
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    svg = chart(json.loads((BASE / "results.json").read_text(encoding="utf-8")))
    path = BASE / "docs" / "expressions.svg"
    if args.check:
        if path.read_text(encoding="utf-8") != svg:
            cli.error("outdated chart, run python chart.py")
        print("PASS: per-class chart matches the recorded counts")
    else:
        path.write_text(svg, encoding="utf-8")
