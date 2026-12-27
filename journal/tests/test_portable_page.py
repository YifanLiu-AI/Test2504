import io
import sqlite3
import tarfile
import threading
import unittest
import zipfile
from html.parser import HTMLParser
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from journal.__main__ import serve
from journal.build import PAGE, render
from journal.convert import convert
from scripts.release_bundle import INCLUDE, build


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.external = []
        self.policy = ""

    def handle_starttag(self, tag, attrs):
        opts = dict(attrs)
        if "id" in opts:
            self.ids.append(opts["id"])
        for key in ("src", "href", "action", "srcset"):
            if key in opts and not opts[key].startswith("#"):
                self.external.append(opts[key])
        if opts.get("http-equiv") == "Content-Security-Policy":
            self.policy = opts["content"]


class PageChecks(unittest.TestCase):
    def test_page_is_reproducible_and_offline(self):
        text = render()
        self.assertEqual(PAGE.read_text(encoding="utf-8"), text)
        page = Page()
        page.feed(text)
        self.assertFalse(page.external)
        self.assertEqual(len(page.ids), len(set(page.ids)))
        self.assertIn("connect-src 'none'", page.policy)
        self.assertIn("worker-src blob:", page.policy)
        self.assertIn("audio: false", text)
        self.assertNotIn("fetch(", text)
        self.assertNotIn("innerHTML", text)

    def test_local_server_only_returns_the_journal(self):
        with serve(0) as server:
            bg = threading.Thread(target=server.serve_forever, daemon=True)
            bg.start()
            try:
                self.assertEqual(server.server_address[0], "127.0.0.1")
                for method, path, expected in [
                    ("GET", "/", 200),
                    ("HEAD", "/EmotiSense.html", 200),
                    ("GET", "/config.yaml", 404),
                    ("GET", "/../", 404),
                    ("POST", "/", 501),
                ]:
                    client = HTTPConnection(*server.server_address, timeout=5)
                    try:
                        client.request(method, path)
                        response = client.getresponse()
                        body = response.read()
                        self.assertEqual(response.status, expected)
                        if path == "/" and method == "GET":
                            self.assertEqual(body, PAGE.read_bytes())
                            self.assertIn("microphone=()", response.getheader("Permissions-Policy"))
                        if method == "HEAD":
                            self.assertEqual(body, b"")
                    finally:
                        client.close()
            finally:
                server.shutdown()
                bg.join(timeout=3)

    def test_only_packaged_files_appear_in_both_archives(self):
        packages = build()
        self.assertEqual(packages, build())
        for name, body in packages.items():
            if name.endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(body)) as archive:
                    files = archive.namelist()
                    self.assertIsNone(archive.testzip())
            elif name.endswith(".tar.gz"):
                with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as archive:
                    files = archive.getnames()
            else:
                self.assertEqual(body, PAGE.read_bytes())
                continue
            self.assertEqual([f.split("/", 1)[1] for f in files], list(INCLUDE))


class DatabaseChecks(unittest.TestCase):
    def load(self, rows):
        db = sqlite3.connect(":memory:")
        db.execute(
            "CREATE TABLE emotion_records(id INTEGER, timestamp REAL, emotion TEXT, probability REAL)"
        )
        db.executemany("INSERT INTO emotion_records VALUES(?,?,?,?)", rows)
        with patch("journal.convert.sqlite3.connect", return_value=db) as connect:
            result = convert(Path("old journal.db"), "UTC")
            self.assertTrue(connect.call_args.args[0].endswith("old%20journal.db?mode=ro"))
            self.assertTrue(connect.call_args.kwargs["uri"])
        return result

    def test_preserves_all_legacy_labels_scores_and_stable_ids(self):
        labels = ("angry", "disgust", "fear", "happy", "neutral", "sad", "surprise")
        rows = [(i, 1740873600 + i / 10, name, 96.25) for i, name in enumerate(labels)]
        result = self.load(rows)
        self.assertEqual(result, self.load(rows))
        self.assertEqual(result["format"], "emotisense.journal/1")
        entries = result["entries"]
        self.assertEqual(len({r["id"] for r in entries}), 7)
        self.assertEqual([r["label"] for r in entries], list(labels))
        self.assertEqual(entries[0]["score"], 96.25)
        self.assertEqual(entries[0]["at"], "2025-03-02T00:00:00")

    def test_bad_rows_fail_before_creating_a_backup(self):
        with self.assertRaises(ValueError):
            self.load([(1, 123, "angry", 105)])
        with self.assertRaises(ValueError):
            self.load([])


if __name__ == "__main__":
    unittest.main()
