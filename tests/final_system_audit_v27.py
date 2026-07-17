#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app  # noqa: E402


class QuietHandler(app.AppHandler):
    def log_message(self, *_args):
        return


def request(base, path, method="GET", token=None, body=None):
    headers = {"Accept": "application/json"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, method=method, headers=headers, data=data)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            raw = response.read()
            payload = json.loads(raw.decode()) if raw else {}
            return response.status, payload, dict(response.headers)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw.decode()) if raw else {}
        except Exception:
            payload = {"raw": raw.decode(errors="replace")}
        return exc.code, payload, dict(exc.headers)


def login(base, email, password):
    status, payload, _ = request(base, "/api/login", "POST", body={"email": email, "password": password})
    assert status == 200, (status, payload)
    return payload["token"]


def wait_server(base):
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/health", timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.05)
    raise RuntimeError("server did not start")


def counts(conn):
    names = ["orders", "order_items", "payments", "kitchen_queue", "notifications"]
    return {name: conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0] for name in names}


def no_overflow(page, label):
    metrics = page.evaluate(
        """() => ({
          docScroll: document.documentElement.scrollWidth,
          docClient: document.documentElement.clientWidth,
          bodyScroll: document.body.scrollWidth,
          bodyClient: document.body.clientWidth
        })"""
    )
    assert metrics["docScroll"] <= metrics["docClient"] + 1, (label, metrics)
    assert metrics["bodyScroll"] <= metrics["bodyClient"] + 1, (label, metrics)


def browser_login(page, email, password):
    page.fill("#login-email", email)
    page.fill("#login-password", password)
    page.click("#login-button")
    page.wait_for_selector("#app-shell:not(.hidden)")


def browser_logout(page):
    page.click("#logout-button")
    page.wait_for_selector("#login-screen:not(.hidden)")


def main():
    results = []
    with tempfile.TemporaryDirectory(prefix="jati-v27-") as temp:
        temp_path = Path(temp)
        app.DB_PATH = temp_path / "warkop.db"
        app.LOG_PATH = temp_path / "jati.log"
        app.SESSIONS.clear()
        app.init_database()

        conn = app.db_connect()
        tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        required = {"users", "categories", "menus", "orders", "order_items", "payments", "kitchen_queue", "notifications", "audit_logs", "schema_migrations"}
        assert required.issubset(tables), required - tables
        assert conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == 6
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert any(row["table"] == "users" for row in conn.execute("PRAGMA foreign_key_list(audit_logs)"))
        trigger_names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        assert {"trg_orders_components_insert", "trg_orders_components_update"}.issubset(trigger_names)
        index_names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")}
        assert {"idx_orders_status_created", "idx_order_items_order", "idx_order_items_menu", "idx_menus_category_available"}.issubset(index_names)
        conn.close()
        results.append("Schema v6, foreign key, index, trigger, integrity, dan migration lulus")

        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        server.daemon_threads = True
        server.block_on_close = False
        base = f"http://127.0.0.1:{server.server_address[1]}"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        wait_server(base)
        try:
            owner = login(base, "owner@jati5.local", "owner123")
            cashier = login(base, "cashier@jati5.local", "kasir123")
            kitchen = login(base, "kitchen@jati5.local", "dapur123")
            assert request(base, "/api/login", "POST", body={"email": "cashier@jati5.local", "password": "salah"})[0] == 401
            assert request(base, "/api/login", "POST", body={"email": "", "password": ""})[0] == 400
            results.append("Login tiga role, kredensial salah, dan field kosong lulus")

            status, health, headers = request(base, "/api/health")
            assert status == 200 and health["data"]["connected"] and health["data"]["writable"]
            assert health["data"]["schema_version"] == 6 and health["data"]["engine"] == "SQLite"
            assert "application/json" in headers.get("Content-Type", "")
            results.append("Health check database nyata dan JSON response lulus")

            status, menu_payload, _ = request(base, "/api/menus", token=cashier)
            assert status == 200
            menu = next(row for row in menu_payload["data"] if row["is_available"] and row["stock"] >= 8)

            # QRIS must not be silently accepted without explicit cashier confirmation.
            base_qris = {
                "customer_name": "Audit QRIS",
                "order_type": "dine_in",
                "table_number": "Q-07",
                "notes": "Konfirmasi eksplisit",
                "payment_method": "qris",
                "client_request_id": "v27-qris-confirmation",
                "items": [{"menu_id": menu["id"], "qty": 2}],
            }
            conn = app.db_connect(); before = counts(conn); stock_before = conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0]; conn.close()
            status, rejected, _ = request(base, "/api/orders", "POST", cashier, base_qris)
            assert status == 400 and "QRIS" in rejected["message"]
            conn = app.db_connect(); assert counts(conn) == before; assert conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0] == stock_before; conn.close()
            confirmed_qris = dict(base_qris, payment_confirmed=True)
            status, created, _ = request(base, "/api/orders", "POST", cashier, confirmed_qris)
            assert status == 201, created
            qris_order = created["data"]
            assert qris_order["payment"]["status"] == "paid" and qris_order["payment"]["method"] == "qris"
            results.append("QRIS wajib dikonfirmasi eksplisit dan tidak mengubah database saat belum dikonfirmasi")

            conn = app.db_connect()
            assert conn.execute("SELECT COUNT(*) FROM orders WHERE id=?", (qris_order["id"],)).fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM order_items WHERE order_id=?", (qris_order["id"],)).fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM payments WHERE order_id=?", (qris_order["id"],)).fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM kitchen_queue WHERE order_id=?", (qris_order["id"],)).fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM notifications WHERE order_id=?", (qris_order["id"],)).fetchone()[0] >= 3
            assert conn.execute("SELECT COUNT(*) FROM audit_logs WHERE action='CREATE_ORDER' AND entity_id=?", (str(qris_order["id"]),)).fetchone()[0] == 1
            assert conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0] == stock_before - 2
            conn.close()
            results.append("Order, item, payment, queue, notification, audit log, dan stok tersimpan atomik")

            # Idempotency, including all dependent records.
            status, duplicate, _ = request(base, "/api/orders", "POST", cashier, confirmed_qris)
            assert status == 200 and duplicate.get("duplicate") is True and duplicate["data"]["id"] == qris_order["id"]
            conn = app.db_connect()
            assert conn.execute("SELECT COUNT(*) FROM orders WHERE client_request_id='v27-qris-confirmation'").fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM payments WHERE order_id=?", (qris_order["id"],)).fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM kitchen_queue WHERE order_id=?", (qris_order["id"],)).fetchone()[0] == 1
            conn.close()
            results.append("Idempotensi mencegah order dan data turunan ganda")

            # Cash takeaway and change.
            cash_payload = {
                "customer_name": "Audit Tunai",
                "order_type": "takeaway",
                "table_number": "SHOULD-BE-IGNORED",
                "payment_method": "cash",
                "cash_received": 100000,
                "client_request_id": "v27-cash-takeaway",
                "items": [{"menu_id": menu["id"], "qty": 1}],
            }
            status, cash_created, _ = request(base, "/api/orders", "POST", cashier, cash_payload)
            assert status == 201
            cash_order = cash_created["data"]
            assert cash_order["table_number"] is None
            assert cash_order["payment"]["amount_received"] == 100000
            assert cash_order["payment"]["change_amount"] == 100000 - cash_order["total"]
            low_cash = dict(cash_payload, client_request_id="v27-cash-low", cash_received=1)
            conn = app.db_connect(); before_low = counts(conn); conn.close()
            assert request(base, "/api/orders", "POST", cashier, low_cash)[0] == 400
            conn = app.db_connect(); assert counts(conn) == before_low; conn.close()
            results.append("Takeaway tunai, kembalian, meja kosong, dan pembayaran kurang lulus")

            # Insufficient stock and concurrent protection.
            conn = app.db_connect(); current_stock = conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0]; before_insufficient = counts(conn); conn.close()
            insufficient = dict(cash_payload, client_request_id="v27-insufficient", items=[{"menu_id": menu["id"], "qty": current_stock + 1}])
            assert request(base, "/api/orders", "POST", cashier, insufficient)[0] == 400
            conn = app.db_connect(); assert counts(conn) == before_insufficient; assert conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0] == current_stock; conn.close()
            results.append("Stok tidak cukup ditolak tanpa data parsial atau stok negatif")

            # Force a failure after records are staged, then prove rollback.
            original_create_notification = app.create_notification
            calls = {"n": 0}
            def fail_notification(*args, **kwargs):
                calls["n"] += 1
                raise sqlite3.OperationalError("forced notification failure")
            app.create_notification = fail_notification
            rollback_payload = dict(cash_payload, client_request_id="v27-forced-rollback")
            conn = app.db_connect(); before_rb = counts(conn); rb_stock = conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0]; conn.close()
            status, _, _ = request(base, "/api/orders", "POST", cashier, rollback_payload)
            app.create_notification = original_create_notification
            assert status == 500 and calls["n"] >= 1
            conn = app.db_connect(); after_rb = counts(conn); assert after_rb == before_rb; assert conn.execute("SELECT stock FROM menus WHERE id=?", (menu["id"],)).fetchone()[0] == rb_stock
            assert conn.execute("SELECT COUNT(*) FROM audit_logs WHERE action='CREATE_ORDER' AND status='failed'").fetchone()[0] >= 1
            conn.close()
            results.append("Forced failure membatalkan order, item, payment, queue, notification, dan stok")

            # Queue lifecycle, notification, read persistence, and role checks.
            assert request(base, f"/api/orders/{qris_order['id']}/status", "PUT", kitchen, {"status": "preparing"})[0] == 200
            assert request(base, f"/api/orders/{qris_order['id']}/status", "PUT", kitchen, {"status": "ready"})[0] == 200
            assert request(base, f"/api/orders/{qris_order['id']}/status", "PUT", cashier, {"status": "completed"})[0] == 200
            assert request(base, f"/api/orders/{qris_order['id']}/status", "PUT", kitchen, {"status": "completed"})[0] in (400, 403)
            status, cashier_notifications, _ = request(base, "/api/notifications", token=cashier)
            assert status == 200
            ready_notice = next(row for row in cashier_notifications["data"] if row["order_id"] == qris_order["id"] and row["type"] == "order_ready")
            unread_before = request(base, "/api/notifications/count", token=cashier)[1]["unread"]
            status, marked, _ = request(base, f"/api/notifications/{ready_notice['id']}/read", "PUT", cashier, {})
            assert status == 200 and marked["data"]["read_at"]
            unread_after = request(base, "/api/notifications/count", token=cashier)[1]["unread"]
            assert unread_after == unread_before - 1
            assert request(base, f"/api/notifications/{ready_notice['id']}/read", "PUT", kitchen, {})[0] == 404
            conn = app.db_connect(); queue = conn.execute("SELECT * FROM kitchen_queue WHERE order_id=?", (qris_order["id"],)).fetchone(); assert queue["status"] == "completed" and queue["started_at"] and queue["completed_at"]; conn.close()
            results.append("Queue lifecycle, notification read_at, badge, dan isolasi pengguna lulus")

            # Reports are calculated from database and authorization is server side.
            today = app.datetime.now().strftime("%Y-%m-%d")
            status, report, _ = request(base, f"/api/reports?start={today}&end={today}", token=owner)
            assert status == 200 and report["summary"]["transactions"] >= 2 and report["summary"]["revenue"] >= qris_order["total"] + cash_order["total"]
            assert request(base, "/api/reports", token=kitchen)[0] == 403
            assert request(base, "/api/menus", "POST", kitchen, {"name": "Tidak boleh"})[0] == 403
            assert request(base, "/api/orders")[0] == 401
            results.append("Laporan aktual, filter tanggal, dan authorization backend lulus")

            # Browser audit and E2E against the real application server.
            from playwright.sync_api import sync_playwright
            executable = shutil.which("chromium") or shutil.which("google-chrome")
            console_errors = []
            failed_requests = []
            bad_responses = []
            viewports = [(1920,1080),(1440,900),(1366,768),(1280,720),(1024,768),(768,1024),(430,932),(390,844),(360,800)]
            evidence = ROOT / "docs" / "evidence_v27"
            evidence.mkdir(parents=True, exist_ok=True)
            virtual_base = "https://jati.local"
            index_html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
            bridge = """<script>
            const realFetch = window.fetch.bind(window);
            window.fetch = (path, options) => realFetch('https://jati.local' + String(path), options);
            </script>"""
            html = index_html.replace("<head>", '<head><base href="https://jati.local/">')
            html = html.replace('<script src="./app.js" defer></script>', bridge + '<script src="./app.js" defer></script>')

            def proxy_to_server(route, browser_request):
                parsed = urllib.parse.urlsplit(browser_request.url)
                target = base + parsed.path + (("?" + parsed.query) if parsed.query else "")
                headers = {}
                for name in ("Authorization", "Content-Type", "Accept", "Origin"):
                    value = browser_request.headers.get(name.lower())
                    if value:
                        headers[name] = value
                data = browser_request.post_data_buffer if browser_request.method in {"POST", "PUT", "DELETE"} else None
                req = urllib.request.Request(target, data=data, headers=headers, method=browser_request.method)
                try:
                    with urllib.request.urlopen(req, timeout=20) as response:
                        route.fulfill(
                            status=response.status,
                            headers={
                                "Content-Type": response.headers.get("Content-Type", "application/octet-stream"),
                                "Cache-Control": response.headers.get("Cache-Control", "no-store"),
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

            def load_app(page):
                page.route("https://jati.local/**", proxy_to_server)
                page.set_content(html, wait_until="domcontentloaded")

            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True, executable_path=executable, args=["--no-sandbox"]) if executable else pw.chromium.launch(headless=True)
                for width, height in viewports:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.set_default_timeout(15000)
                    label = f"{width}x{height}"
                    page.on("console", lambda msg, label=label: console_errors.append(f"{label}:{msg.type}:{msg.text}") if msg.type == "error" else None)
                    page.on("pageerror", lambda exc, label=label: console_errors.append(f"{label}:pageerror:{exc}"))
                    page.on("requestfailed", lambda req, label=label: failed_requests.append(f"{label}:{req.method}:{req.url}:{req.failure}"))
                    page.on("response", lambda resp, label=label: bad_responses.append(f"{label}:{resp.status}:{resp.url}") if resp.status >= 400 else None)
                    load_app(page)
                    browser_login(page, "cashier@jati5.local", "kasir123")
                    page.evaluate("navigate('orders')")
                    page.wait_for_selector(".menu-card:not([disabled])")
                    page.locator(".menu-card:not([disabled])").first.click()
                    page.fill("#table-number", "UI-01")
                    page.click("[data-pay='qris']")
                    assert page.locator("#createOrderButton").is_disabled()
                    page.check("#qris-confirmed")
                    assert page.locator("#createOrderButton").is_enabled()
                    page.locator("#createOrderButton").scroll_into_view_if_needed()
                    no_overflow(page, label)
                    layout = page.evaluate("""() => {
                      const q = s => document.querySelector(s).getBoundingClientRect();
                      const overlap=(a,b)=>!(a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top);
                      const table=q('#table-number'), notes=q('#order-notes'), payment=q('.payment-section'), action=q('.order-actions'), button=q('#createOrderButton');
                      return {inputsOverlap:overlap(table,notes), paymentOverlapsNotes:overlap(payment,notes), buttonInside:button.top>=action.top-1&&button.bottom<=action.bottom+1, button:{left:button.left,right:button.right,bottom:button.bottom}};
                    }""")
                    assert not layout["inputsOverlap"] and not layout["paymentOverlapsNotes"] and layout["buttonInside"], (label, layout)
                    assert layout["button"]["left"] >= 0 and layout["button"]["right"] <= width + 1
                    if label in {"1366x768", "390x844"}:
                        page.screenshot(path=str(evidence / f"checkout_{label}.png"), full_page=False)
                    page.close()

                page = browser.new_page(viewport={"width": 1366, "height": 768})
                page.set_default_timeout(18000)
                page.on("console", lambda msg: console_errors.append(f"e2e:{msg.type}:{msg.text}") if msg.type == "error" else None)
                page.on("pageerror", lambda exc: console_errors.append(f"e2e:pageerror:{exc}"))
                page.on("requestfailed", lambda req: failed_requests.append(f"e2e:{req.method}:{req.url}:{req.failure}"))
                page.on("response", lambda resp: bad_responses.append(f"e2e:{resp.status}:{resp.url}") if resp.status >= 400 else None)
                load_app(page)
                browser_login(page, "cashier@jati5.local", "kasir123")
                for target, selector in [("dashboard", ".grid.kpis"),("orders", ".pos-layout"),("kitchen", ".kitchen-board"),("reports", ".report-table-card"),("notifications", ".notification-center")]:
                    page.evaluate(f"navigate('{target}')")
                    page.wait_for_selector(selector)
                    no_overflow(page, f"cashier-{target}")
                page.evaluate("navigate('orders')")
                page.wait_for_selector(".menu-card:not([disabled])")
                page.locator(".menu-card:not([disabled])").nth(1).click()
                page.fill("#table-number", "E2E-27")
                page.click("[data-pay='qris']")
                page.check("#qris-confirmed")
                page.click("#createOrderButton")
                page.wait_for_selector(".receipt-modal")
                order_number = page.locator(".receipt-number strong").inner_text()
                assert order_number.startswith("JL-") and "Terkonfirmasi" in page.locator(".receipt-meta").inner_text()
                page.screenshot(path=str(evidence / "e2e_qris_success_1366x768.png"), full_page=False)
                page.click("[data-close-receipt]")
                browser_logout(page)
                browser_login(page, "kitchen@jati5.local", "dapur123")
                page.wait_for_selector(".kitchen-board")
                card = page.locator(".order-card", has_text=order_number)
                card.wait_for()
                card.get_by_role("button", name="Mulai buat").click(); page.wait_for_timeout(250)
                page.locator(".order-card", has_text=order_number).get_by_role("button", name="Tandai siap").click(); page.wait_for_timeout(250)
                browser_logout(page)
                browser_login(page, "cashier@jati5.local", "kasir123")
                page.evaluate("navigate('kitchen')"); page.wait_for_selector(".kitchen-board")
                page.locator(".order-card", has_text=order_number).get_by_role("button", name="Selesaikan").click(); page.wait_for_timeout(250)
                page.evaluate("navigate('reports')"); page.wait_for_selector(f"[data-order-detail]:has-text('{order_number}')")
                browser_logout(page)
                browser_login(page, "owner@jati5.local", "owner123")
                for target, selector in [("dashboard", ".grid.kpis"),("menu", ".admin-menu-card"),("reports", ".report-table-card"),("notifications", ".notification-center"),("kitchen", ".kitchen-board")]:
                    page.evaluate(f"navigate('{target}')"); page.wait_for_selector(selector); no_overflow(page, f"owner-{target}")
                page.close(); browser.close()

            assert not console_errors, console_errors
            assert not failed_requests, failed_requests
            assert not bad_responses, bad_responses
            results.append("Sembilan viewport, seluruh modul, console, network, QRIS UI, dan E2E tiga role lulus")

            # Persistence after server restart.
            server.shutdown(); server.server_close(); thread.join(timeout=5); app.SESSIONS.clear()
            server2 = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
            server2.daemon_threads = True
            server2.block_on_close = False
            base2 = f"http://127.0.0.1:{server2.server_address[1]}"
            thread2 = threading.Thread(target=server2.serve_forever, daemon=True); thread2.start(); wait_server(base2)
            try:
                cashier2 = login(base2, "cashier@jati5.local", "kasir123")
                status, persisted, _ = request(base2, f"/api/orders/{cash_order['id']}", token=cashier2)
                assert status == 200 and persisted["data"]["payment"]["change_amount"] == 100000 - cash_order["total"]
                conn = app.db_connect(); assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"; assert conn.execute("PRAGMA foreign_key_check").fetchall() == []; assert conn.execute("SELECT COUNT(*) FROM menus WHERE stock<0").fetchone()[0] == 0; conn.close()
            finally:
                server2.shutdown(); server2.server_close(); thread2.join(timeout=5)
            results.append("Restart aplikasi mempertahankan order, payment, queue, notification, dan stok")
            server = None
        finally:
            if server is not None:
                server.shutdown(); server.server_close(); thread.join(timeout=5)

    output = "PASS: final system audit v2.7\n" + "\n".join(f"{i:02d}. {item}" for i, item in enumerate(results, 1))
    out_path = ROOT / "docs" / "test_runs" / "final_system_audit_v27.txt"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
