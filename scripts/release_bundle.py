"""Package the offline journal and the reproducible desktop source separately."""

from __future__ import annotations

import gzip
import hashlib
import io
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from journal import __version__
from journal.build import verify

INCLUDE = (
    "EmotiSense.html",
    "LICENSE",
    "examples/week.json",
    "examples/emotion_log.txt",
    "docs/quickstart.txt",
)


def contents(root=ROOT):
    for name in INCLUDE:
        path = root / name
        if path.is_symlink() or not path.is_file() or path.resolve() != path.absolute():
            raise ValueError(f"Expected a regular file: {name}")
        yield name, path.read_bytes()


def build(root=ROOT):
    base = f"emotisense-{__version__}"
    archive = io.BytesIO()
    tar = io.BytesIO()
    with (
        zipfile.ZipFile(archive, "w") as zf,
        tarfile.open(fileobj=tar, mode="w") as tf,
    ):
        for name, data in contents(root):
            path = f"{base}/{name}"
            meta = zipfile.ZipInfo(path)
            meta.create_system = 3
            meta.external_attr = 0o100644 << 16
            zf.writestr(meta, data, compress_type=zipfile.ZIP_DEFLATED)
            entry = tarfile.TarInfo(path)
            entry.size = len(data)
            tf.addfile(entry, io.BytesIO(data))
    return {
        f"{base}.zip": archive.getvalue(),
        f"{base}.tar.gz": gzip.compress(tar.getvalue(), mtime=0),
        "EmotiSense.html": (root / "EmotiSense.html").read_bytes(),
    }


def source_archives(root=ROOT):
    """Use the committed release tree only, never local journals or untracked files."""
    if not (root / ".git").exists():
        return {}
    base = f"emotisense-{__version__}-source"
    files = {}
    for fmt in ("zip", "tar.gz"):
        files[f"{base}.{fmt}"] = subprocess.check_output(
            ["git", "archive", f"--format={fmt}", f"--prefix={base}/", "HEAD"], cwd=root
        )
    return files


if __name__ == "__main__":
    verify()
    files = {**build(), **source_archives()}
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    checks = []
    for filename, payload in files.items():
        (dist / filename).write_bytes(payload)
        checks.append(f"{hashlib.sha256(payload).hexdigest()}  {filename}\n")
        print(filename)
    manifest = "".join(checks).encode()
    (dist / "SHA256SUMS").write_bytes(manifest)
    (dist / f"emotisense-{__version__}.sha256").write_bytes(manifest)
