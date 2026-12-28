"""Open the journal in a browser, serving only the offline page on loopback."""

from __future__ import annotations

import argparse
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__
from .build import PAGE, verify


class JournalPage(BaseHTTPRequestHandler):
    def do_HEAD(self) -> bool:
        if self.path not in ("/", "/EmotiSense.html"):
            self.send_error(404)
            return False
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(self.server.document)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Permissions-Policy", "camera=(self), microphone=(), geolocation=()")
        self.end_headers()
        return True

    def do_GET(self) -> None:
        if self.do_HEAD():
            self.wfile.write(self.server.document)

    def log_message(self, *args: object) -> None:
        return


def serve(port: int = 8765) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), JournalPage)
    server.document = PAGE.read_bytes()
    return server


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--port", type=int, default=8765, help="Local port. Keep it stable for the same notebook."
    )
    parser.add_argument("--no-browser", action="store_true", help="Print the local address only")
    parser.add_argument(
        "--check", action="store_true", help="Verify the page and exit without starting a server"
    )
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port from 1 to 65535")
    verify()
    if args.check:
        print(f"EmotiSense {__version__} | OK | Python {sys.version.split()[0]}")
        return
    try:
        server = serve(args.port)
    except OSError as error:
        parser.error(
            f"{error}. Try the already running journal or choose --port. Different ports have separate storage."
        )
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"EmotiSense {__version__} | {url} | Ctrl+C to quit", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
