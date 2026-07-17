#!/usr/bin/env python3
"""Focused acceptance audit for cashier ordering and notifications v2.5."""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "evidence_v25"
spec = importlib.util.spec_from_file_location("jati_v25_app", ROOT / "app.py")
app = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(app)


class QuietHandler(app.AppHandler):
    def log_message(self, fmt, *args):
        pass


def request(base: str, path: str, method: str = "GET", token: str = "", body=None):
    headers = {"Accept": "application/json"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read()
            return response.status, json.loads(raw), dict(response.headers)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return exc.code, json.loads(raw), dict(exc.headers)


def login(base: str, email: str, password: str) -> str:
    status, payload, _ = request(base, "/api/login", "POST", body={"email": email, "password": password})
    assert status == 200, (status, payload)
    return payload["token"]


def wait_server(url: str) -> None:
    for _ in range(60):
        try:
            with urllib.request.urlopen(url, timeout=1):
                return
        except Exception:
            time.sleep(0.1)
    raise AssertionError(f"Server tidak siap: {url}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for item in OUT.glob("*.png"):
        item.unlink()
    results: list[str] = []

    with tempfile.TemporaryDirectory(prefix="jati-v25-") as tmp:
        app.DATA_DIR = Path(tmp)
        app.DB_PATH = Path(tmp) / "v25.db"
        app.SESSIONS.clear()
        app.init_database()

        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        wait_server(base + "/api/health")

        try:
            cashier = login(base, "cashier@jati5.local", "kasir123")
            kitchen = login(base, "kitchen@jati5.local", "dapur123")
            owner = login(base, "owner@jati5.local", "owner123")

            # Make one item cross the low-stock threshold in this transaction.
            conn = app.db_connect()
            menu = conn.execute("SELECT id,name,stock FROM menus WHERE is_available=1 ORDER BY id LIMIT 1").fetchone()
            conn.execute("UPDATE menus SET stock=6 WHERE id=?", (menu["id"],))
            conn.commit()
            conn.close()

            payload = {
                "customer_name": "Audit Kasir v2.5",
                "order_type": "dine_in",
                "table_number": "A-05",
                "notes": "Tanpa es",
                "payment_method": "qris",
                "payment_confirmed": True,
                "client_request_id": "audit-v25-main-order",
                "items": [{"menu_id": menu["id"], "qty": 1}],
            }
            status, created, headers = request(base, "/api/orders", "POST", cashier, payload)
            assert status == 201, created
            assert "application/json" in headers.get("Content-Type", "")
            order = created["data"]
            assert re.fullmatch(r"JL-\d{6}-\d{3}", order["order_number"]), order["order_number"]
            assert order["status"] == "new" and order["total"] > 0
            assert len(order["items"]) == 1 and order["items"][0]["qty"] == 1

            conn = app.db_connect()
            db_order = conn.execute("SELECT * FROM orders WHERE id=?", (order["id"],)).fetchone()
            db_items = conn.execute("SELECT * FROM order_items WHERE order_id=?", (order["id"],)).fetchall()
            stock_after = conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0]
            conn.close()
            assert db_order and len(db_items) == 1 and stock_after == 5
            results.append("Order, detail, total, dan stok tersimpan atomik")

            _, queue, _ = request(base, "/api/orders?status=new,preparing,ready&limit=100", token=kitchen)
            assert any(item["id"] == order["id"] for item in queue["data"])
            results.append("Pesanan masuk antrean dapur")

            _, cashier_notifs, _ = request(base, "/api/notifications?limit=100", token=cashier)
            _, kitchen_notifs, _ = request(base, "/api/notifications?limit=100", token=kitchen)
            _, owner_notifs, _ = request(base, "/api/notifications?limit=100", token=owner)
            cashier_created = next(item for item in cashier_notifs["data"] if item["order_id"] == order["id"] and item["type"] == "order_created")
            assert any(item["order_id"] == order["id"] and item["type"] == "order_new" for item in kitchen_notifs["data"])
            assert any(item["type"] == "stock_low" and menu["name"] in item["message"] for item in owner_notifs["data"])
            results.append("Notifikasi role-based kasir, dapur, dan pemilik dibuat")

            # Same idempotency key must not reduce stock or duplicate notifications.
            before_counts = {
                "cashier": len(cashier_notifs["data"]),
                "kitchen": len(kitchen_notifs["data"]),
                "owner": len(owner_notifs["data"]),
            }
            status, duplicate, _ = request(base, "/api/orders", "POST", cashier, payload)
            assert status == 200 and duplicate.get("duplicate") is True
            conn = app.db_connect()
            assert conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0] == 5
            assert conn.execute("SELECT COUNT(*) FROM orders WHERE client_request_id=?", (payload["client_request_id"],)).fetchone()[0] == 1
            conn.close()
            _, c2, _ = request(base, "/api/notifications?limit=100", token=cashier)
            _, k2, _ = request(base, "/api/notifications?limit=100", token=kitchen)
            _, o2, _ = request(base, "/api/notifications?limit=100", token=owner)
            assert [len(c2["data"]), len(k2["data"]), len(o2["data"])] == [before_counts["cashier"], before_counts["kitchen"], before_counts["owner"]]
            results.append("Klik ganda/idempotensi tidak menggandakan order, stok, atau notifikasi")

            # Read state and status notification persistence.
            _, count_before, _ = request(base, "/api/notifications/count", token=cashier)
            status, marked, _ = request(base, f"/api/notifications/{cashier_created['id']}/read", "PUT", cashier, {})
            assert status == 200 and marked["data"]["read_at"]
            _, count_after, _ = request(base, "/api/notifications/count", token=cashier)
            assert count_after["unread"] == count_before["unread"] - 1

            assert request(base, f"/api/orders/{order['id']}/status", "PUT", kitchen, {"status": "preparing"})[0] == 200
            assert request(base, f"/api/orders/{order['id']}/status", "PUT", kitchen, {"status": "ready"})[0] == 200
            _, status_notifs, _ = request(base, "/api/notifications?limit=100", token=cashier)
            assert any(item["order_id"] == order["id"] and item["type"] == "order_ready" for item in status_notifs["data"])
            results.append("Read_at, badge, dan notifikasi perubahan status persisten")

            # Negative order scenarios.
            invalid_payload = dict(payload)
            invalid_payload["client_request_id"] = "audit-v25-invalid-table"
            invalid_payload["table_number"] = ""
            assert request(base, "/api/orders", "POST", cashier, invalid_payload)[0] == 400

            takeaway = dict(payload)
            takeaway["client_request_id"] = "audit-v25-takeaway"
            takeaway["order_type"] = "takeaway"
            takeaway["table_number"] = ""
            takeaway["payment_method"] = "cash"
            takeaway["cash_received"] = 100000
            assert request(base, "/api/orders", "POST", cashier, takeaway)[0] == 201

            insufficient = dict(payload)
            insufficient["client_request_id"] = "audit-v25-stock-fail"
            insufficient["items"] = [{"menu_id": menu["id"], "qty": 99}]
            conn = app.db_connect()
            order_count_before = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            conn.close()
            assert request(base, "/api/orders", "POST", cashier, insufficient)[0] == 400
            conn = app.db_connect()
            assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == order_count_before
            assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            conn.close()
            results.append("Validasi Dine In, Takeaway, stok gagal, dan rollback lulus")

            # Browser acceptance at laptop resolution against the real server.
            executable = shutil.which("chromium") or shutil.which("google-chrome")
            browser_errors: list[str] = []
            failed_requests: list[str] = []
            index_html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
            bridge = """<script>
            const realFetch = window.fetch.bind(window);
            window.fetch = (path, options) => realFetch('https://jati.local' + String(path), options);
            </script>"""
            html = index_html.replace("<head>", '<head><base href="https://jati.local/">')
            html = html.replace('<script src="./app.js" defer></script>', bridge + '<script src="./app.js" defer></script>')

            def proxy_to_live_server(route, request_obj):
                parsed = urlsplit(request_obj.url)
                target = base + parsed.path + (("?" + parsed.query) if parsed.query else "")
                headers = {}
                for name in ("Authorization", "Content-Type", "Accept"):
                    value = request_obj.headers.get(name.lower())
                    if value:
                        headers[name] = value
                data = request_obj.post_data_buffer if request_obj.method in {"POST", "PUT", "DELETE"} else None
                req = urllib.request.Request(target, data=data, headers=headers, method=request_obj.method)
                try:
                    with urllib.request.urlopen(req, timeout=15) as response:
                        route.fulfill(
                            status=response.status,
                            headers={
                                "Content-Type": response.headers.get("Content-Type", "application/octet-stream"),
                                "Access-Control-Allow-Origin": "*",
                            },
                            body=response.read(),
                        )
                except urllib.error.HTTPError as exc:
                    route.fulfill(
                        status=exc.code,
                        headers={
                            "Content-Type": exc.headers.get("Content-Type", "text/plain"),
                            "Access-Control-Allow-Origin": "*",
                        },
                        body=exc.read(),
                    )

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True, executable_path=executable, args=["--no-sandbox"]) if executable else playwright.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1366, "height": 768})
                page.set_default_timeout(15000)
                page.on("console", lambda msg: browser_errors.append(f"console:{msg.type}:{msg.text}") if msg.type == "error" else None)
                page.on("pageerror", lambda exc: browser_errors.append(f"pageerror:{exc}"))
                page.on("requestfailed", lambda req: failed_requests.append(f"{req.method} {req.url}: {req.failure}"))
                page.route("https://jati.local/**", proxy_to_live_server)
                page.set_content(html, wait_until="networkidle")
                page.fill("#login-email", "cashier@jati5.local")
                page.fill("#login-password", "kasir123")
                page.click("#login-button")
                page.wait_for_selector("#app-shell:not(.hidden)")
                page.evaluate("navigate('orders')")
                page.wait_for_selector(".menu-card:not([disabled])")
                page.locator(".menu-card:not([disabled])").first.click()
                assert page.locator("#createOrderButton").is_disabled()
                page.fill("#table-number", "B-07")
                assert page.locator("#createOrderButton").is_disabled()
                page.click("[data-pay='qris']")
                page.check("#qris-confirmed")
                assert page.locator("#createOrderButton").is_enabled()
                button_box = page.locator("#createOrderButton").bounding_box()
                assert button_box and button_box["y"] + button_box["height"] <= 768
                page.screenshot(path=str(OUT / "01_checkout_ready_1366x768.png"), full_page=True)

                # Two synchronous clicks exercise the in-flight guard.
                page.evaluate("const b=document.querySelector('#createOrderButton'); b.click(); b.click();")
                page.wait_for_selector(".receipt-modal")
                receipt_order_number = page.locator(".receipt-number strong").inner_text()
                assert receipt_order_number.startswith("JL-")
                assert "dapur" in page.locator(".receipt-note").inner_text().lower()
                page.screenshot(path=str(OUT / "02_order_success_modal.png"), full_page=True)
                page.click("#receipt-new-order")
                page.wait_for_selector("#createOrderButton")
                assert page.locator("#createOrderButton").is_disabled()
                assert page.locator(".cart-item").count() == 0

                page.evaluate("navigate('notifications')")
                page.wait_for_selector(".notification-center")
                assert page.locator(".notification-group").count() >= 1
                notif = page.locator("[data-notification-id]", has_text=receipt_order_number).first
                notif.wait_for()
                assert "unread" in (notif.get_attribute("class") or "")
                page.screenshot(path=str(OUT / "03_notification_center.png"), full_page=True)
                notif.click()
                page.wait_for_selector(".receipt-modal")
                assert page.locator(".receipt-number strong").inner_text() == receipt_order_number
                page.click("[data-close-receipt]")
                page.evaluate("navigate('notifications')")
                page.wait_for_selector("#mark-all-read")
                if page.locator("#mark-all-read").is_enabled():
                    page.click("#mark-all-read")
                    page.wait_for_function("document.querySelector('#mark-all-read')?.textContent.includes('Tandai semua dibaca')")
                width_metrics = page.evaluate("({scroll:document.documentElement.scrollWidth, client:document.documentElement.clientWidth})")
                assert width_metrics["scroll"] <= width_metrics["client"] + 1, width_metrics

                mobile = browser.new_page(viewport={"width": 390, "height": 844})
                mobile.set_default_timeout(15000)
                mobile.on("console", lambda msg: browser_errors.append(f"mobile-console:{msg.type}:{msg.text}") if msg.type == "error" else None)
                mobile.on("pageerror", lambda exc: browser_errors.append(f"mobile-pageerror:{exc}"))
                mobile.on("requestfailed", lambda req: failed_requests.append(f"mobile {req.method} {req.url}: {req.failure}"))
                mobile.route("https://jati.local/**", proxy_to_live_server)
                mobile.set_content(html, wait_until="networkidle")
                mobile.fill("#login-email", "cashier@jati5.local")
                mobile.fill("#login-password", "kasir123")
                mobile.click("#login-button")
                mobile.wait_for_selector("#app-shell:not(.hidden)")
                mobile.evaluate("navigate('notifications')")
                mobile.wait_for_selector(".notification-center")
                mobile_metrics = mobile.evaluate("({scroll:document.documentElement.scrollWidth, client:document.documentElement.clientWidth})")
                assert mobile_metrics["scroll"] <= mobile_metrics["client"] + 1, mobile_metrics
                mobile.screenshot(path=str(OUT / "04_notification_mobile.png"), full_page=True)
                mobile.evaluate("navigate('orders')")
                mobile.wait_for_selector(".menu-card:not([disabled])")
                mobile.locator(".menu-card:not([disabled])").first.click()
                mobile.fill("#table-number", "M-01")
                mobile.click("[data-pay='cash']")
                mobile.fill("#cash-received", "100000")
                mobile.locator("#createOrderButton").scroll_into_view_if_needed()
                assert mobile.locator("#createOrderButton").is_enabled()
                mobile_metrics = mobile.evaluate("({scroll:document.documentElement.scrollWidth, client:document.documentElement.clientWidth})")
                assert mobile_metrics["scroll"] <= mobile_metrics["client"] + 1, mobile_metrics
                mobile.screenshot(path=str(OUT / "05_checkout_mobile.png"), full_page=True)
                mobile.close()

                assert not browser_errors, browser_errors
                assert not failed_requests, failed_requests
                browser.close()
            results.append("UI desktop/mobile, loading guard, modal sukses, notification center, mark all, dan console lulus")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    print(f"PASS: {len(results)} audit Pemesanan Kasir dan Notifikasi v2.5")
    for idx, item in enumerate(results, 1):
        print(f"{idx:02d}. {item}")


if __name__ == "__main__":
    main()
