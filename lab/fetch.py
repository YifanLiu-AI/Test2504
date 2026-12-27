import concurrent.futures
import hashlib
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
assets = json.loads((root / "assets.json").read_text())
cache = root / ".tmp"
weights = root / "models"


def verify(name):
    path = cache / name
    _url, size, digest = assets[name]
    if not path.exists() or path.stat().st_size != size:
        return False
    # The data shards publish SHA-256, the ONNX files use Git blob IDs.
    h = (
        hashlib.sha256()
        if len(digest) == 64
        else hashlib.sha1(f"blob {size}\0".encode())
    )
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest() == digest


def download(name):
    if verify(name):
        return
    url, size, _ = assets[name]
    subprocess.run(
        [
            "curl",
            "--proto",
            "=https",
            "-fsSL",
            "--retry",
            "2",
            "--max-time",
            "120",
            "--max-filesize",
            str(size),
            url,
            "-o",
            str(cache / name),
        ],
        check=True,
    )
    if not verify(name):
        raise ValueError(name)
    print(name, flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--neural", action="store_true", help="also fetch ONNX baselines"
    )
    args = parser.parse_args()
    files = [n for n in assets if args.neural or n.endswith(".tar")]
    cache.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(download, files))
