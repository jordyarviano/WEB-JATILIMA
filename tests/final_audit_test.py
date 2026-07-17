#!/usr/bin/env python3
"""Extended final audit for concurrency, security, storage resilience, and real Live Server integration."""
from __future__ import annotations

import csv
import functools
import http.client
import importlib.util
import io
import json
import shutil
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

try:
    from playwright.sync_api import sync_playwright
except ImportError as exc:
    raise SystemExit("Playwright belum tersedia.") from exc

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
spec = importlib.util.spec_from_file_location("jati_final_app", ROOT / "app.py")
app = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(app)


class QuietAPI(app.AppHandler):
    def log_message(self, fmt, *args):
        pass


class QuietStatic(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def request(base: str, path: str, method: str = "GET", token: str | None = None, body=None, origin: str | None = None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if origin:
        headers["Origin"] = origin
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read()
            content_type = response.headers.get("Content-Type", "")
            payload = json.loads(raw) if "json" in content_type else raw
            return response.status, payload, dict(response.headers)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        content_type = exc.headers.get("Content-Type", "")
        payload = json.loads(raw) if "json" in content_type else raw
        return exc.code, payload, dict(exc.headers)


def login(base: str, email: str, password: str) -> str:
    status, payload, _ = request(base, "/api/login", "POST", body={"email": email, "password": password})
    assert status == 200, (email, status, payload)
    return payload["token"]


def wait_server(url: str, attempts: int = 50) -> None:
    for _ in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=1):
                return
        except Exception:
            time.sleep(0.1)
    raise AssertionError(f"Server tidak siap: {url}")


def main() -> None:
    results: list[str] = []
    with tempfile.TemporaryDirectory(prefix="jati-final-audit-") as tmp:
        app.DATA_DIR = Path(tmp)
        app.DB_PATH = Path(tmp) / "final-audit.db"
        app.SESSIONS.clear()
        app.init_database()

        api_server = ThreadingHTTPServer(("127.0.0.1", 8000), QuietAPI)
        api_thread = threading.Thread(target=api_server.serve_forever, daemon=True)
        api_thread.start()

        static_handler = functools.partial(QuietStatic, directory=str(STATIC))
        static_server = ThreadingHTTPServer(("127.0.0.1", 5501), static_handler)
        static_thread = threading.Thread(target=static_server.serve_forever, daemon=True)
        static_thread.start()

        base = "http://127.0.0.1:8000"
        frontend = "http://127.0.0.1:5501"
        wait_server(base + "/api/health")
        wait_server(frontend + "/")

        try:
            cashier = login(base, "cashier@jati5.local", "kasir123")
            owner = login(base, "owner@jati5.local", "owner123")

            # 1. Concurrent cancellation must restore stock only once.
            _, menu_payload, _ = request(base, "/api/menus", token=cashier)
            menu = next(item for item in menu_payload["data"] if item["stock"] >= 2)
            stock_before = menu["stock"]
            status, order_payload, _ = request(
                base,
                "/api/orders",
                "POST",
                token=cashier,
                body={
                    "customer_name": "Audit Race",
                    "order_type": "takeaway",
                    "payment_method": "cash",
                    "cash_received": 100000,
                    "client_request_id": "final-race-cancel",
                    "items": [{"menu_id": menu["id"], "qty": 1}],
                },
            )
            assert status == 201, order_payload
            order_id = order_payload["data"]["id"]
            barrier = threading.Barrier(3)
            responses: list[tuple[int, object, dict]] = []

            def cancel() -> None:
                barrier.wait()
                responses.append(
                    request(base, f"/api/orders/{order_id}/status", "PUT", token=cashier, body={"status": "cancelled"})
                )

            workers = [threading.Thread(target=cancel) for _ in range(2)]
            for worker in workers:
                worker.start()
            barrier.wait()
            for worker in workers:
                worker.join()
            statuses = sorted(item[0] for item in responses)
            assert statuses == [200, 400], responses
            _, menus_after, _ = request(base, "/api/menus", token=cashier)
            stock_after = next(item for item in menus_after["data"] if item["id"] == menu["id"])["stock"]
            assert stock_after == stock_before, (stock_before, stock_after, responses)
            results.append("Race condition pembatalan: stok kembali tepat satu kali")

            # 2. Concurrent duplicate menu creation must create one row only.
            _, categories, _ = request(base, "/api/categories", token=owner)
            category_id = categories["data"][0]["id"]
            duplicate_body = {
                "category_id": category_id,
                "name": "Menu Audit Paralel",
                "description": "Pengujian transaksi paralel",
                "price": 12000,
                "stock": 5,
                "is_available": True,
                "accent": "amber",
                "initials": "AP",
            }
            barrier = threading.Barrier(3)
            menu_responses: list[tuple[int, object, dict]] = []

            def create_menu() -> None:
                barrier.wait()
                menu_responses.append(request(base, "/api/menus", "POST", token=owner, body=duplicate_body))

            workers = [threading.Thread(target=create_menu) for _ in range(2)]
            for worker in workers:
                worker.start()
            barrier.wait()
            for worker in workers:
                worker.join()
            assert sorted(item[0] for item in menu_responses) == [201, 400], menu_responses
            _, menu_rows, _ = request(base, "/api/menus", token=owner)
            assert sum(item["name"].lower() == "menu audit paralel" for item in menu_rows["data"]) == 1
            results.append("CRUD menu paralel: nama duplikat tetap satu data")

            # 3. CSV formula injection protection.
            formula_name = '=HYPERLINK("https://example.invalid","klik")'
            status, csv_order, _ = request(
                base,
                "/api/orders",
                "POST",
                token=cashier,
                body={
                    "customer_name": formula_name,
                    "order_type": "takeaway",
                    "payment_method": "qris",
                    "payment_confirmed": True,
                    "client_request_id": "final-csv-injection",
                    "items": [{"menu_id": menu["id"], "qty": 1}],
                },
            )
            assert status == 201, csv_order
            today = app.datetime.now().strftime("%Y-%m-%d")
            headers = {"Authorization": f"Bearer {owner}", "Accept": "text/csv"}
            with urllib.request.urlopen(
                urllib.request.Request(base + f"/api/reports.csv?start={today}&end={today}", headers=headers), timeout=15
            ) as response:
                csv_text = response.read().decode("utf-8-sig")
            rows = list(csv.reader(io.StringIO(csv_text)))
            matching = [row for row in rows[1:] if "HYPERLINK" in row[1]]
            assert matching and matching[0][1].startswith("'="), matching
            results.append("Ekspor CSV: formula dari input pengguna dinonaktifkan")

            # 4. Static traversal must remain blocked even for a sibling with the same prefix.
            evil_dir = ROOT / "static_evil"
            evil_dir.mkdir(exist_ok=True)
            (evil_dir / "secret.txt").write_text("SECRET", encoding="utf-8")
            try:
                connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=10)
                connection.request("GET", "/../static_evil/secret.txt")
                response = connection.getresponse()
                body = response.read()
                assert response.status == 403, (response.status, body)
                connection.close()
            finally:
                shutil.rmtree(evil_dir, ignore_errors=True)
            results.append("Resource statis: traversal sibling-prefix ditolak 403")

            # 5. Security headers and database integrity.
            with urllib.request.urlopen(base + "/", timeout=10) as response:
                assert response.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
                assert response.headers.get("Cross-Origin-Resource-Policy") == "same-origin"
                assert "frame-ancestors 'none'" in response.headers.get("Content-Security-Policy", "")
            conn = app.db_connect()
            try:
                assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            finally:
                conn.close()
            results.append("Security header, integrity_check, dan foreign_key_check lulus")

            # 6. Validate Live Server assets/CORS and run the browser through a
            # Playwright bridge. Direct loopback navigation is blocked by this
            # execution environment, so HTTP availability is checked separately.
            for asset, mime in (("/styles.css", "text/css"), ("/app.js", "javascript"), ("/favicon.ico", "image/")):
                with urllib.request.urlopen(frontend + asset, timeout=10) as response:
                    assert response.status == 200
                    assert mime in response.headers.get("Content-Type", "").lower()
                    assert response.read()
            preflight = urllib.request.Request(
                base + "/api/login",
                method="OPTIONS",
                headers={
                    "Origin": frontend,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type",
                },
            )
            with urllib.request.urlopen(preflight, timeout=10) as response:
                assert response.status == 204
                assert response.headers.get("Access-Control-Allow-Origin") == frontend

            index_html = (STATIC / "index.html").read_text(encoding="utf-8")
            styles = (STATIC / "styles.css").read_text(encoding="utf-8")
            app_js = (STATIC / "app.js").read_text(encoding="utf-8")
            html = index_html.replace(
                '<link rel="stylesheet" href="./styles.css" />', f"<style>{styles}</style>"
            ).replace('<script src="./app.js" defer></script>', '')
            html = html.replace(
                "</body>",
                "<script>window.JATI_API_BASE_URL='https://jati.local';</script>"
                + f"<script>{app_js}</script></body>",
            )

            def proxy_api(route) -> None:
                req = route.request
                parsed = urlsplit(req.url)
                target = base + parsed.path + (("?" + parsed.query) if parsed.query else "")
                headers = {}
                for name in ("Authorization", "Content-Type", "Accept"):
                    value = req.headers.get(name.lower())
                    if value:
                        headers[name] = value
                data = req.post_data_buffer if req.method in {"POST", "PUT", "DELETE"} else None
                upstream = urllib.request.Request(target, data=data, headers=headers, method=req.method)
                try:
                    with urllib.request.urlopen(upstream, timeout=15) as response:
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

            executable = shutil.which("chromium") or shutil.which("google-chrome")
            browser_errors: list[str] = []
            failed_requests: list[str] = []
            with sync_playwright() as playwright:
                browser = (
                    playwright.chromium.launch(headless=True, executable_path=executable, args=["--no-sandbox"])
                    if executable
                    else playwright.chromium.launch(headless=True)
                )
                page = browser.new_page(viewport={"width": 320, "height": 700})
                page.set_default_timeout(15000)
                page.route("https://jati.local/**", proxy_api)
                page.on("console", lambda msg: browser_errors.append(f"console:{msg.type}:{msg.text}") if msg.type == "error" else None)
                page.on("pageerror", lambda exc: browser_errors.append(f"pageerror:{exc}"))
                page.on("requestfailed", lambda req: failed_requests.append(f"{req.method} {req.url}: {req.failure}"))
                page.evaluate("Object.defineProperty(window, 'localStorage', {value: {data:{}, getItem(k){return this.data[k] ?? null}, setItem(k,v){this.data[k]=String(v)}, removeItem(k){delete this.data[k]}}, configurable: true})")
                page.set_content(html, wait_until="domcontentloaded")
                page.fill("#login-email", "cashier@jati5.local")
                page.fill("#login-password", "kasir123")
                page.click("#login-button")
                page.wait_for_selector("#app-shell:not(.hidden)")
                assert page.evaluate("API_BASE_URL") == "https://jati.local"
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
                for target in ("dashboard", "orders", "kitchen", "notifications", "reports"):
                    page.evaluate("target => navigate(target)", target)
                    page.wait_for_timeout(350)
                    fits = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
                    if not fits:
                        overflow = page.evaluate("""() => [...document.querySelectorAll('body *')].map(el => { const r=el.getBoundingClientRect(); const s=getComputedStyle(el); return {tag:el.tagName, id:el.id, cls:el.className, left:Math.round(r.left), right:Math.round(r.right), width:Math.round(r.width), display:s.display, overflowX:s.overflowX}; }).filter(x => x.display !== 'none' && x.right > innerWidth + 1).slice(0,30)""")
                        raise AssertionError((target, page.evaluate("document.documentElement.scrollWidth"), overflow))
                page.evaluate("logout(false)")
                page.wait_for_selector("#login-screen:not(.hidden)")
                page.fill("#login-email", "owner@jati5.local")
                page.fill("#login-password", "owner123")
                page.click("#login-button")
                page.wait_for_selector("#app-shell:not(.hidden)")
                page.evaluate("navigate('menu')")
                page.wait_for_selector(".admin-menu-card")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
                page.click("#add-menu")
                page.wait_for_selector("#menu-form")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
                page.click("[data-close]")
                page.close()

                # Corrupted localStorage must not stop app.js initialization.
                corrupt = browser.new_page(viewport={"width": 390, "height": 844})
                corrupt_errors: list[str] = []
                corrupt.on("console", lambda msg: corrupt_errors.append(f"console:{msg.type}:{msg.text}") if msg.type == "error" else None)
                corrupt.on("pageerror", lambda exc: corrupt_errors.append(f"pageerror:{exc}"))
                corrupt.evaluate("Object.defineProperty(window, 'localStorage', {value: {data:{jati_token:'old-token', jati_user:'{invalid-json'}, getItem(k){return this.data[k] ?? null}, setItem(k,v){this.data[k]=String(v)}, removeItem(k){delete this.data[k]}}, configurable: true})")
                corrupt.set_content(html, wait_until="domcontentloaded")
                corrupt.wait_for_selector("#login-screen:not(.hidden)")
                assert corrupt.evaluate("localStorage.getItem('jati_token')") is None
                assert corrupt.evaluate("localStorage.getItem('jati_user')") is None
                assert not corrupt_errors, corrupt_errors
                corrupt.close()
                browser.close()

            assert not browser_errors, browser_errors
            assert not failed_requests, failed_requests
            results.append("Live Server assets dan CORS 5501 ke backend 8000 lulus")
            results.append("Browser bridge: login, navigasi, responsif, dan console lulus")
            results.append("LocalStorage rusak: dipulihkan tanpa JavaScript crash")

        finally:
            static_server.shutdown()
            static_server.server_close()
            static_thread.join(timeout=3)
            api_server.shutdown()
            api_server.server_close()
            api_thread.join(timeout=3)

    print(f"PASS: {len(results)} audit lanjutan")
    for index, result in enumerate(results, 1):
        print(f"{index:02d}. {result}")


if __name__ == "__main__":
    main()
