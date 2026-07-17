#!/usr/bin/env python3
"""Audit khusus login API dan CORS untuk frontend Live Server."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("jati_login_app", ROOT / "app.py")
app = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(app)


class QuietAppHandler(app.AppHandler):
    def log_message(self, fmt, *args):
        pass


def api_request(base: str, method: str, path: str, *, body=None, origin: str | None = None):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if origin:
        headers["Origin"] = origin
    if method == "OPTIONS":
        headers["Access-Control-Request-Method"] = "POST"
        headers["Access-Control-Request-Headers"] = "content-type"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            raw = response.read()
            payload = json.loads(raw.decode("utf-8")) if raw else None
            return response.status, payload, response.headers
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        ctype = exc.headers.get("Content-Type", "")
        payload = json.loads(raw.decode("utf-8")) if raw and "json" in ctype else raw
        return exc.code, payload, exc.headers


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="jati-login-") as tmp:
        app.DATA_DIR = Path(tmp)
        app.DB_PATH = Path(tmp) / "login.db"
        app.SESSIONS.clear()
        app.init_database()

        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietAppHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        api_base = f"http://127.0.0.1:{port}"
        live_server_origin = "http://127.0.0.1:5500"

        try:
            status, payload, headers = api_request(
                api_base, "OPTIONS", "/api/login", origin=live_server_origin
            )
            assert status == 204, (status, payload)
            assert headers.get("Access-Control-Allow-Origin") == live_server_origin
            assert "POST" in headers.get("Access-Control-Allow-Methods", "")
            assert "Content-Type" in headers.get("Access-Control-Allow-Headers", "")

            status, payload, headers = api_request(
                api_base,
                "POST",
                "/api/login",
                body={"email": "owner@jati5.local", "password": "salah"},
                origin=live_server_origin,
            )
            assert status == 401, (status, payload)
            assert payload["message"] == "Email atau password salah"
            assert "application/json" in headers.get("Content-Type", "")
            assert headers.get("Access-Control-Allow-Origin") == live_server_origin

            login_results = []
            for email, password, role in [
                ("owner@jati5.local", "owner123", "owner"),
                ("cashier@jati5.local", "kasir123", "cashier"),
                ("kitchen@jati5.local", "dapur123", "kitchen"),
            ]:
                status, payload, headers = api_request(
                    api_base,
                    "POST",
                    "/api/login",
                    body={"email": email, "password": password},
                    origin=live_server_origin,
                )
                assert status == 200, (email, status, payload)
                assert payload["ok"] is True
                assert payload["user"]["role"] == role
                assert payload["token"]
                assert payload["expires_in_seconds"] > 0
                assert "application/json" in headers.get("Content-Type", "")
                assert headers.get("Access-Control-Allow-Origin") == live_server_origin
                login_results.append(
                    {
                        "email": email,
                        "method": "POST",
                        "status": status,
                        "role": role,
                        "content_type": headers.get("Content-Type", ""),
                    }
                )

            status, payload, headers = api_request(
                api_base,
                "POST",
                "/api/tidak-ada",
                body={},
                origin=live_server_origin,
            )
            assert status == 401 or status == 404
            # Tanpa token, middleware authentication dapat menolak lebih dahulu.
            assert "application/json" in headers.get("Content-Type", "")

            log_text = app.LOG_PATH.read_text(encoding="utf-8") if app.LOG_PATH.exists() else ""
            for secret in ("owner123", "kasir123", "dapur123"):
                assert secret not in log_text

            print("PASS: login POST, 401 kredensial salah, CORS Live Server 5500, session token, dan tiga role")
            print(json.dumps(login_results, indent=2))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    main()
