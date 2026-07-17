#!/usr/bin/env python3
"""Audit HTTP status, Content-Type, dan body resource statis."""
from __future__ import annotations

import importlib.util
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("jati_assets_app", ROOT / "app.py")
app = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(app)


class QuietHandler(app.AppHandler):
    def log_message(self, fmt, *args):
        pass


def request(url: str) -> tuple[int, str, bytes]:
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return response.status, response.headers.get("Content-Type", ""), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Content-Type", ""), exc.read()


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="jati-assets-") as tmp:
        app.DATA_DIR = Path(tmp)
        app.DB_PATH = Path(tmp) / "assets-test.db"
        app.SESSIONS.clear()
        app.init_database()

        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        try:
            expected = {
                "/": (200, "text/html"),
                "/styles.css": (200, "text/css"),
                "/app.js": (200, "javascript"),
                "/favicon.ico": (200, "image/"),
            }
            results = {}
            for path, (wanted_status, wanted_mime) in expected.items():
                status, content_type, body = request(base + path)
                assert status == wanted_status, (path, status)
                assert wanted_mime in content_type.lower(), (path, content_type)
                assert body, path
                if path in {"/styles.css", "/app.js"}:
                    prefix = body.lstrip()[:20].lower()
                    assert not prefix.startswith(b"<!doctype") and not prefix.startswith(b"<html"), path
                results[path] = {"status": status, "content_type": content_type, "bytes": len(body)}

            status, content_type, body = request(base + "/resource-tidak-ada.css")
            assert status == 404
            assert "text/plain" in content_type.lower()
            assert b"Resource tidak ditemukan" in body
            results["/resource-tidak-ada.css"] = {"status": status, "content_type": content_type, "bytes": len(body)}
            print("PASS: static assets", results)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    main()
