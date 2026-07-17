#!/usr/bin/env python3
"""End-to-end API audit for Jati Lima OS using a temporary SQLite database."""
from __future__ import annotations

import importlib.util
import json
import sqlite3
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("jati_app", ROOT / "app.py")
app = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(app)


class QuietHandler(app.AppHandler):
    def log_message(self, format, *args):
        pass


class Client:
    def __init__(self, base: str):
        self.base = base

    def request(self, method: str, path: str, *, token: str | None = None, body=None):
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                raw = response.read()
                content_type = response.headers.get("Content-Type", "")
                payload = json.loads(raw.decode("utf-8")) if "json" in content_type else raw
                return response.status, payload, response.headers
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            content_type = exc.headers.get("Content-Type", "")
            payload = json.loads(raw.decode("utf-8")) if raw and "json" in content_type else raw
            return exc.code, payload, exc.headers

    def login(self, email: str, password: str) -> str:
        status, payload, _ = self.request("POST", "/api/login", body={"email": email, "password": password})
        assert status == 200, (status, payload)
        return payload["token"]


def expect(status, expected, label):
    assert status == expected, f"{label}: expected {expected}, got {status}"


def run_audit():
    results: list[str] = []

    legacy = sqlite3.connect(":memory:")
    legacy.row_factory = sqlite3.Row
    legacy.executescript(
        """
        CREATE TABLE orders (id INTEGER PRIMARY KEY, created_by INTEGER);
        CREATE TABLE notifications (id INTEGER PRIMARY KEY, user_id INTEGER, read_at TEXT, created_at TEXT);
        CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, name TEXT, applied_at TEXT);
        """
    )
    app.apply_migrations(legacy)
    assert "client_request_id" in {row["name"] for row in legacy.execute("PRAGMA table_info(orders)")}
    assert legacy.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0] == 6
    legacy.close()
    results.append("Upgrade skema legacy tanpa menghapus data")

    with tempfile.TemporaryDirectory(prefix="jati-audit-") as tmp:
        tmp_path = Path(tmp)
        app.DATA_DIR = tmp_path
        app.DB_PATH = tmp_path / "audit.db"
        app.SESSIONS.clear()
        app.init_database()
        conn = app.db_connect()
        try:
            order_columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)")}
            notification_columns = {row["name"] for row in conn.execute("PRAGMA table_info(notifications)")}
            assert "client_request_id" in order_columns
            assert "read_at" in notification_columns
            assert conn.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0] >= 6
        finally:
            conn.close()
        results.append("Migration database dan indeks idempotensi")

        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        client = Client(f"http://127.0.0.1:{port}")

        try:
            status, payload, headers = client.request("GET", "/api/health")
            expect(status, 200, "health")
            assert payload["ok"] is True
            assert headers.get("X-Content-Type-Options") == "nosniff"
            results.append("Health check dan security headers")

            status, payload, _ = client.request("GET", "/api/me")
            expect(status, 401, "unauthenticated access")
            status, payload, _ = client.request("POST", "/api/login", body={"email": "owner@jati5.local", "password": "salah"})
            expect(status, 401, "invalid login")
            results.append("Login gagal dan sesi tanpa autentikasi")

            owner = client.login("owner@jati5.local", "owner123")
            cashier = client.login("cashier@jati5.local", "kasir123")
            kitchen = client.login("kitchen@jati5.local", "dapur123")
            results.append("Login tiga peran")

            expired_token = "expired-session-audit"
            app.SESSIONS[expired_token] = {
                "user": {"id": 999, "name": "Expired", "email": "expired@example.test", "role": "cashier"},
                "expires_at": (datetime.now() - timedelta(seconds=1)).replace(microsecond=0).isoformat(),
            }
            status, payload, _ = client.request("GET", "/api/me", token=expired_token)
            expect(status, 401, "expired session")
            assert expired_token not in app.SESSIONS
            results.append("Kedaluwarsa sesi dan pembersihan token")

            status, payload, _ = client.request("GET", "/api/dashboard", token=kitchen)
            expect(status, 403, "kitchen dashboard access")
            status, payload, _ = client.request("POST", "/api/menus", token=cashier, body={"name": "Tidak Boleh"})
            expect(status, 403, "cashier menu write")
            results.append("Hak akses owner, kasir, dan dapur")

            status, cats, _ = client.request("GET", "/api/categories", token=owner)
            expect(status, 200, "categories")
            category_id = cats["data"][0]["id"]
            menu_payload = {
                "category_id": category_id,
                "name": "Audit Kopi Rempah",
                "description": "Menu pengujian otomatis",
                "price": 19000,
                "stock": 8,
                "is_available": True,
                "accent": "amber",
                "initials": "AK",
            }
            status, created_menu, _ = client.request("POST", "/api/menus", token=owner, body=menu_payload)
            expect(status, 201, "create menu")
            menu_id = created_menu["data"]["id"]
            status, payload, _ = client.request("POST", "/api/menus", token=owner, body=menu_payload)
            expect(status, 400, "duplicate menu")
            invalid = dict(menu_payload, name="Accent Buruk", accent="javascript")
            status, payload, _ = client.request("POST", "/api/menus", token=owner, body=invalid)
            expect(status, 400, "invalid accent")
            updated = dict(menu_payload, name="Audit Kopi Rempah Baru", price=21000, stock=9)
            status, payload, _ = client.request("PUT", f"/api/menus/{menu_id}", token=owner, body=updated)
            expect(status, 200, "update menu")
            assert payload["data"]["price"] == 21000 and payload["data"]["stock"] == 9
            status, payload, _ = client.request("DELETE", f"/api/menus/{menu_id}", token=owner)
            expect(status, 200, "delete unused menu")
            status, payload, _ = client.request("DELETE", f"/api/menus/{menu_id}", token=owner)
            expect(status, 404, "delete missing menu")
            results.append("CRUD menu dan validasi input")

            status, menus_payload, _ = client.request("GET", "/api/menus", token=cashier)
            expect(status, 200, "get menus")
            chosen = next(m for m in menus_payload["data"] if m["is_available"] and m["stock"] >= 3)
            stock_before = chosen["stock"]
            order_body = {
                "customer_name": "Audit Pelanggan",
                "order_type": "dine_in",
                "table_number": "A7",
                "payment_method": "qris",
                "payment_confirmed": True,
                "notes": "Tanpa sedotan",
                "client_request_id": "audit-order-main",
                "items": [{"menu_id": chosen["id"], "qty": 2, "notes": "Hangat"}],
            }
            invalid_order = dict(order_body, table_number="")
            status, payload, _ = client.request("POST", "/api/orders", token=cashier, body=invalid_order)
            expect(status, 400, "dine-in without table")
            status, created_order, _ = client.request("POST", "/api/orders", token=cashier, body=order_body)
            expect(status, 201, "create order")
            order_id = created_order["data"]["id"]
            assert created_order["data"]["total"] == chosen["price"] * 2
            status, duplicate_order, _ = client.request("POST", "/api/orders", token=cashier, body=order_body)
            expect(status, 200, "idempotent duplicate order")
            assert duplicate_order["duplicate"] is True
            assert duplicate_order["data"]["id"] == order_id
            status, refreshed, _ = client.request("GET", "/api/menus", token=cashier)
            current = next(m for m in refreshed["data"] if m["id"] == chosen["id"])
            assert current["stock"] == stock_before - 2
            results.append("Idempotensi pesanan dan pencegahan double submission")

            status, kitchen_count_before, _ = client.request("GET", "/api/notifications/count", token=kitchen)
            expect(status, 200, "kitchen notification count")
            assert kitchen_count_before["unread"] >= 1
            status, kitchen_notifications, _ = client.request("GET", "/api/notifications?unread=1", token=kitchen)
            expect(status, 200, "kitchen unread notifications")
            order_notification = next(item for item in kitchen_notifications["data"] if item["order_id"] == order_id)
            notification_id = order_notification["id"]
            status, payload, _ = client.request("PUT", f"/api/notifications/{notification_id}/read", token=cashier, body={})
            expect(status, 404, "cross-user notification update denied")
            status, read_notification, _ = client.request("PUT", f"/api/notifications/{notification_id}/read", token=kitchen, body={})
            expect(status, 200, "mark notification read")
            assert read_notification["data"]["read_at"]
            status, read_again, _ = client.request("PUT", f"/api/notifications/{notification_id}/read", token=kitchen, body={})
            expect(status, 200, "mark notification read idempotent")
            status, kitchen_unread_after, _ = client.request("GET", "/api/notifications?unread=1", token=kitchen)
            expect(status, 200, "unread after mark read")
            assert all(item["id"] != notification_id for item in kitchen_unread_after["data"])
            status, read_all, _ = client.request("PUT", "/api/notifications/read-all", token=kitchen, body={})
            expect(status, 200, "read all notifications")
            assert read_all["updated"] >= 0
            status, kitchen_count_after, _ = client.request("GET", "/api/notifications/count", token=kitchen)
            expect(status, 200, "notification count after read all")
            assert kitchen_count_after["unread"] == 0
            results.append("Notifikasi read_at, read all, badge count, dan isolasi pengguna")

            status, payload, _ = client.request("GET", "/api/orders?status=invalid", token=cashier)
            expect(status, 400, "invalid order status filter")
            status, payload, _ = client.request("PUT", f"/api/orders/{order_id}/status", token=cashier, body={"status": "completed"})
            expect(status, 400, "invalid direct transition")
            status, payload, _ = client.request("PUT", f"/api/orders/{order_id}/status", token=kitchen, body={"status": "preparing"})
            expect(status, 200, "kitchen preparing")
            status, payload, _ = client.request("PUT", f"/api/orders/{order_id}/status", token=kitchen, body={"status": "ready"})
            expect(status, 200, "kitchen ready")
            status, payload, _ = client.request("PUT", f"/api/orders/{order_id}/status", token=kitchen, body={"status": "completed"})
            expect(status, 403, "kitchen complete denied")
            status, payload, _ = client.request("PUT", f"/api/orders/{order_id}/status", token=cashier, body={"status": "completed"})
            expect(status, 200, "cashier completes")
            results.append("Pemesanan, pengurangan stok, dan transisi dapur")

            status, menu_list, _ = client.request("GET", "/api/menus", token=cashier)
            chosen_now = next(m for m in menu_list["data"] if m["id"] == chosen["id"])
            cancel_stock_before = chosen_now["stock"]
            cancel_body = dict(
                order_body,
                customer_name="Audit Batal",
                client_request_id="audit-order-cancel",
                items=[{"menu_id": chosen["id"], "qty": 1}],
            )
            status, cancel_order, _ = client.request("POST", "/api/orders", token=cashier, body=cancel_body)
            expect(status, 201, "create cancellation order")
            cancel_id = cancel_order["data"]["id"]
            status, payload, _ = client.request("PUT", f"/api/orders/{cancel_id}/status", token=cashier, body={"status": "cancelled"})
            expect(status, 200, "cancel order")
            status, menu_after_cancel, _ = client.request("GET", "/api/menus", token=cashier)
            restored = next(m for m in menu_after_cancel["data"] if m["id"] == chosen["id"])
            assert restored["stock"] == cancel_stock_before
            status, payload, _ = client.request("PUT", f"/api/orders/{cancel_id}/status", token=cashier, body={"status": "cancelled"})
            expect(status, 400, "repeat cancellation")
            results.append("Pembatalan pesanan dan pemulihan stok")

            status, payload, _ = client.request("GET", "/api/reports?start=2026-12-31&end=2026-01-01", token=owner)
            expect(status, 400, "invalid report range")
            status, payload, _ = client.request("GET", "/api/reports?start=bad&end=2026-01-01", token=owner)
            expect(status, 400, "invalid report date")
            status, report, _ = client.request("GET", "/api/reports?start=2020-01-01&end=2030-01-01", token=owner)
            expect(status, 400, "report max range")
            status, report, _ = client.request("GET", "/api/reports?start=2026-01-01&end=2026-12-31", token=owner)
            expect(status, 200, "valid report")
            assert "summary" in report and "data" in report
            status, payload, headers = client.request("GET", "/api/reports.csv?start=2026-01-01&end=2026-12-31", token=cashier)
            expect(status, 200, "csv report")
            assert "text/csv" in headers.get("Content-Type", "") and payload.startswith(b"\xef\xbb\xbf")
            status, payload, _ = client.request("GET", "/api/reports?start=2026-01-01&end=2026-12-31", token=kitchen)
            expect(status, 403, "kitchen report denied")
            results.append("Laporan, rentang tanggal, dan ekspor CSV")

            status, body, headers = client.request("GET", "/../../etc/passwd")
            expect(status, 403, "path traversal denied")
            assert b"root:x:" not in body
            status, html, headers = client.request("GET", "/")
            expect(status, 200, "application shell")
            assert b"Jati Lima" in html
            assert "frame-ancestors 'none'" in headers.get("Content-Security-Policy", "")
            results.append("Proteksi traversal file dan CSP")

            status, payload, _ = client.request("POST", "/api/logout", token=owner, body={})
            expect(status, 200, "logout")
            status, payload, _ = client.request("GET", "/api/me", token=owner)
            expect(status, 401, "session invalidated")
            results.append("Logout dan invalidasi sesi")

            # Restart the HTTP server using the same database to verify persistence.
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
            app.SESSIONS.clear()
            server2 = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
            port2 = server2.server_address[1]
            thread2 = threading.Thread(target=server2.serve_forever, daemon=True)
            thread2.start()
            client2 = Client(f"http://127.0.0.1:{port2}")
            cashier2 = client2.login("cashier@jati5.local", "kasir123")
            status, persisted, _ = client2.request("GET", f"/api/orders/{order_id}", token=cashier2)
            expect(status, 200, "persisted order")
            assert persisted["data"]["status"] == "completed"
            kitchen2 = client2.login("kitchen@jati5.local", "dapur123")
            status, persisted_notifications, _ = client2.request("GET", "/api/notifications", token=kitchen2)
            expect(status, 200, "persisted notifications")
            persisted_notification = next(item for item in persisted_notifications["data"] if item["id"] == notification_id)
            assert persisted_notification["read_at"] is not None
            results.append("Persistensi pesanan dan status notifikasi setelah server dimulai ulang")
            server2.shutdown()
            server2.server_close()
            thread2.join(timeout=3)
            server = None
        finally:
            if server is not None:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)

    print(f"PASS: {len(results)} kelompok pengujian")
    for index, item in enumerate(results, 1):
        print(f"{index:02d}. {item}")


if __name__ == "__main__":
    run_audit()
