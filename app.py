#!/usr/bin/env python3
"""Jati Lima OS - zero dependency web app with SQLite backend."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import logging
import mimetypes
import os
import secrets
import sqlite3
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from logging.handlers import RotatingFileHandler
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "warkop.db"
LOG_DIR = BASE_DIR / "logs"
LOG_PATH = LOG_DIR / "jati_lima.log"
HOST = os.environ.get("JATI_HOST", "127.0.0.1")
PORT = int(os.environ.get("JATI_PORT", "8000"))
SESSIONS: dict[str, dict] = {}
SESSION_TTL_HOURS = max(1, int(os.environ.get("JATI_SESSION_TTL_HOURS", "8")))
CORS_ORIGINS = {
    origin.strip().rstrip("/")
    for origin in os.environ.get(
        "JATI_CORS_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500,http://127.0.0.1:5501,http://localhost:5501",
    ).split(",")
    if origin.strip()
}

STATUS_LABELS = {
    "new": "Pesanan Baru",
    "preparing": "Sedang Dibuat",
    "ready": "Siap Diambil",
    "completed": "Selesai",
    "cancelled": "Dibatalkan",
}
ALLOWED_ACCENTS = {
    "amber", "brown", "cream", "green", "rose", "lime",
    "red", "orange", "navy", "yellow", "gold", "purple",
}
STATUS_TRANSITIONS = {
    "new": {"preparing", "cancelled"},
    "preparing": {"ready"},
    "ready": {"completed"},
    "completed": set(),
    "cancelled": set(),
}
MAX_JSON_BYTES = 1_000_000
SCHEMA_VERSION = 6


def configure_logging() -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    app_logger = logging.getLogger("jati_lima")
    if not app_logger.handlers:
        handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        app_logger.addHandler(handler)
        app_logger.setLevel(logging.INFO)
    return app_logger


logger = configure_logging()


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


def db_connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120000)
        return hmac.compare_digest(candidate.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def apply_migrations(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)")}
    if "client_request_id" not in columns:
        conn.execute("ALTER TABLE orders ADD COLUMN client_request_id TEXT")
    if "subtotal" not in columns:
        conn.execute("ALTER TABLE orders ADD COLUMN subtotal INTEGER NOT NULL DEFAULT 0")
    if "total" in columns:
        conn.execute("UPDATE orders SET subtotal=total WHERE subtotal=0 AND total>0")
    if "service_fee" not in columns:
        conn.execute("ALTER TABLE orders ADD COLUMN service_fee INTEGER NOT NULL DEFAULT 0")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL UNIQUE,
            method TEXT NOT NULL CHECK(method IN ('cash','qris')),
            amount INTEGER NOT NULL CHECK(amount >= 0),
            amount_received INTEGER NOT NULL CHECK(amount_received >= 0),
            change_amount INTEGER NOT NULL DEFAULT 0 CHECK(change_amount >= 0),
            status TEXT NOT NULL CHECK(status IN ('pending','paid','cancelled')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS kitchen_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL UNIQUE,
            queue_number TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL CHECK(status IN ('waiting','preparing','ready','completed','cancelled')),
            priority TEXT NOT NULL DEFAULT 'normal' CHECK(priority IN ('normal','urgent')),
            started_at TEXT,
            completed_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT,
            status TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        """
    )
    notification_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(notifications)")
    }
    if "type" not in notification_columns:
        conn.execute(
            "ALTER TABLE notifications ADD COLUMN type TEXT NOT NULL DEFAULT 'system_info'"
        )

    # Schema v6: databases upgraded from early releases could have an audit_logs
    # table without the intended foreign key. The guards also keep this helper
    # safe for partial legacy fixtures used by migration tests.
    table_names = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    if "audit_logs" in table_names and "users" in table_names:
        audit_foreign_keys = {
            row["table"] for row in conn.execute("PRAGMA foreign_key_list(audit_logs)")
        }
        if "users" not in audit_foreign_keys:
            conn.executescript(
                """
                CREATE TABLE audit_logs_v6 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    role TEXT,
                    action TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT,
                    status TEXT NOT NULL,
                    details TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
                );
                INSERT INTO audit_logs_v6(
                    id,user_id,role,action,entity_type,entity_id,status,details,created_at
                )
                SELECT a.id,
                       CASE WHEN u.id IS NULL THEN NULL ELSE a.user_id END,
                       a.role,a.action,a.entity_type,a.entity_id,a.status,a.details,a.created_at
                FROM audit_logs a
                LEFT JOIN users u ON u.id=a.user_id;
                DROP TABLE audit_logs;
                ALTER TABLE audit_logs_v6 RENAME TO audit_logs;
                """
            )

    if "orders" in table_names:
        order_columns_v6 = {
            row["name"] for row in conn.execute("PRAGMA table_info(orders)")
        }
        if {"status", "created_at"}.issubset(order_columns_v6):
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_orders_status_created "
                "ON orders(status,created_at)"
            )
        conn.executescript(
            """
            CREATE TRIGGER IF NOT EXISTS trg_orders_components_insert
            BEFORE INSERT ON orders
            WHEN NEW.subtotal < 0 OR NEW.service_fee < 0
            BEGIN
                SELECT RAISE(ABORT,'Komponen total pesanan tidak boleh negatif');
            END;
            CREATE TRIGGER IF NOT EXISTS trg_orders_components_update
            BEFORE UPDATE OF subtotal,service_fee ON orders
            WHEN NEW.subtotal < 0 OR NEW.service_fee < 0
            BEGIN
                SELECT RAISE(ABORT,'Komponen total pesanan tidak boleh negatif');
            END;
            """
        )
    if "order_items" in table_names:
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_order_items_menu ON order_items(menu_id)"
        )
    if "menus" in table_names:
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_menus_category_available "
            "ON menus(category_id,is_available)"
        )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_idempotency "
        "ON orders(created_by,client_request_id) WHERE client_request_id IS NOT NULL"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_notifications_user_unread "
        "ON notifications(user_id,read_at,created_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_kitchen_queue_status_created "
        "ON kitchen_queue(status,created_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_audit_logs_actor_created "
        "ON audit_logs(user_id,created_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_payments_order_status "
        "ON payments(order_id,status)"
    )
    # Backfill operational records for databases created before v2.6.
    order_columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)")}
    required_backfill = {
        "id", "order_number", "payment_method", "total", "status", "created_at", "updated_at"
    }
    if required_backfill.issubset(order_columns):
        conn.execute(
            """
            INSERT OR IGNORE INTO payments(
                order_id,method,amount,amount_received,change_amount,status,created_at,updated_at
            )
            SELECT id,payment_method,total,total,0,
                   CASE WHEN status='cancelled' THEN 'cancelled' ELSE 'paid' END,
                   created_at,updated_at
            FROM orders
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO kitchen_queue(
                order_id,queue_number,status,priority,started_at,completed_at,created_at,updated_at
            )
            SELECT id,order_number,
                   CASE status
                     WHEN 'new' THEN 'waiting'
                     WHEN 'preparing' THEN 'preparing'
                     WHEN 'ready' THEN 'ready'
                     WHEN 'completed' THEN 'completed'
                     ELSE 'cancelled'
                   END,
                   'normal',
                   CASE WHEN status IN ('preparing','ready','completed') THEN updated_at END,
                   CASE WHEN status IN ('completed','cancelled') THEN updated_at END,
                   created_at,updated_at
            FROM orders
            """
        )
    migrations = [
        (1, "baseline_schema"),
        (2, "order_idempotency_key"),
        (3, "user_notifications_read_at"),
        (4, "notification_categories"),
        (5, "payments_kitchen_queue_audit_logs"),
        (6, "audit_log_fk_indexes_and_order_component_guards"),
    ]
    for version, name in migrations:
        conn.execute(
            "INSERT OR IGNORE INTO schema_migrations(version,name,applied_at) VALUES (?,?,?)",
            (version, name, now_iso()),
        )
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def create_notification(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    title: str,
    message: str,
    target_page: str = "notifications",
    order_id: int | None = None,
    notification_type: str = "system_info",
) -> int:
    cur = conn.execute(
        """
        INSERT INTO notifications(user_id,order_id,type,title,message,target_page,read_at,created_at)
        VALUES (?,?,?,?,?,?,NULL,?)
        """,
        (
            user_id,
            order_id,
            notification_type,
            title,
            message,
            target_page,
            now_iso(),
        ),
    )
    return int(cur.lastrowid)


def create_audit_log(
    conn: sqlite3.Connection,
    *,
    user_id: int | None,
    role: str | None,
    action: str,
    entity_type: str,
    entity_id: int | str | None = None,
    status: str = "success",
    details: dict | None = None,
) -> int:
    safe_details = json.dumps(details or {}, ensure_ascii=False, separators=(",", ":"))
    cur = conn.execute(
        """
        INSERT INTO audit_logs(user_id,role,action,entity_type,entity_id,status,details,created_at)
        VALUES (?,?,?,?,?,?,?,?)
        """,
        (user_id, role, action, entity_type, str(entity_id) if entity_id is not None else None, status, safe_details, now_iso()),
    )
    return int(cur.lastrowid)


def database_health() -> dict:
    conn = db_connect()
    try:
        version = conn.execute("SELECT sqlite_version()").fetchone()[0]
        schema_version = conn.execute("SELECT COALESCE(MAX(version),0) FROM schema_migrations").fetchone()[0]
        conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
        conn.execute("BEGIN IMMEDIATE")
        create_audit_log(
            conn,
            user_id=None,
            role="system",
            action="HEALTH_CHECK",
            entity_type="database",
            status="probe",
        )
        conn.rollback()
        return {
            "connected": True,
            "engine": "SQLite",
            "version": version,
            "schema_version": schema_version,
            "writable": True,
            "database": DB_PATH.name,
        }
    finally:
        conn.close()


def seed_notifications(conn: sqlite3.Connection) -> None:
    kitchen_users = [row["id"] for row in conn.execute("SELECT id FROM users WHERE role='kitchen'")]
    active_orders = conn.execute(
        "SELECT id,order_number,status FROM orders WHERE status IN ('new','preparing','ready') "
        "ORDER BY datetime(created_at) DESC LIMIT 5"
    ).fetchall()
    for order in active_orders:
        for user_id in kitchen_users:
            create_notification(
                conn,
                user_id=user_id,
                order_id=order["id"],
                title="Antrean pesanan",
                message=f"{order['order_number']} berstatus {STATUS_LABELS[order['status']]}",
                target_page="kitchen",
                notification_type="order_status",
            )


def init_database() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = db_connect()
    conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('owner','cashier','kitchen')),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            sort_order INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS menus (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price INTEGER NOT NULL CHECK(price >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            is_available INTEGER NOT NULL DEFAULT 1,
            accent TEXT NOT NULL DEFAULT 'amber',
            initials TEXT NOT NULL DEFAULT 'JL',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT NOT NULL UNIQUE,
            customer_name TEXT NOT NULL DEFAULT 'Pelanggan',
            order_type TEXT NOT NULL CHECK(order_type IN ('dine_in','takeaway')),
            table_number TEXT,
            status TEXT NOT NULL CHECK(status IN ('new','preparing','ready','completed','cancelled')),
            payment_method TEXT NOT NULL CHECK(payment_method IN ('cash','qris')),
            payment_status TEXT NOT NULL CHECK(payment_status IN ('paid','unpaid')),
            total INTEGER NOT NULL CHECK(total >= 0),
            notes TEXT NOT NULL DEFAULT '',
            created_by INTEGER,
            client_request_id TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(created_by) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            menu_id INTEGER NOT NULL,
            menu_name TEXT NOT NULL,
            qty INTEGER NOT NULL CHECK(qty > 0),
            price INTEGER NOT NULL CHECK(price >= 0),
            subtotal INTEGER NOT NULL CHECK(subtotal >= 0),
            notes TEXT NOT NULL DEFAULT '',
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY(menu_id) REFERENCES menus(id)
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            order_id INTEGER,
            type TEXT NOT NULL DEFAULT 'system_info',
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            target_page TEXT NOT NULL DEFAULT 'notifications',
            read_at TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL UNIQUE,
            method TEXT NOT NULL CHECK(method IN ('cash','qris')),
            amount INTEGER NOT NULL CHECK(amount >= 0),
            amount_received INTEGER NOT NULL CHECK(amount_received >= 0),
            change_amount INTEGER NOT NULL DEFAULT 0 CHECK(change_amount >= 0),
            status TEXT NOT NULL CHECK(status IN ('pending','paid','cancelled')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS kitchen_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL UNIQUE,
            queue_number TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL CHECK(status IN ('waiting','preparing','ready','completed','cancelled')),
            priority TEXT NOT NULL DEFAULT 'normal' CHECK(priority IN ('normal','urgent')),
            started_at TEXT,
            completed_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT,
            status TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL
        );
        """
    )
    apply_migrations(conn)

    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        users = [
            ("Jordy - Pemilik", "owner@jati5.local", hash_password("owner123"), "owner", now_iso()),
            ("Kasir Jati Lima", "cashier@jati5.local", hash_password("kasir123"), "cashier", now_iso()),
            ("Dapur Jati Lima", "kitchen@jati5.local", hash_password("dapur123"), "kitchen", now_iso()),
        ]
        conn.executemany(
            "INSERT INTO users(name,email,password_hash,role,created_at) VALUES (?,?,?,?,?)", users
        )

    if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO categories(name,sort_order) VALUES (?,?)",
            [("Kopi", 1), ("Non Kopi", 2), ("Makanan", 3), ("Camilan", 4)],
        )

    if conn.execute("SELECT COUNT(*) FROM menus").fetchone()[0] == 0:
        cat = {row["name"]: row["id"] for row in conn.execute("SELECT * FROM categories")}
        menu_rows = [
            (cat["Kopi"], "Kopi Susu Jati", "Espresso, susu segar, dan gula aren.", 18000, 40, 1, "amber", "KS"),
            (cat["Kopi"], "Americano Lima", "Espresso dengan air panas, ringan dan clean.", 15000, 35, 1, "brown", "AM"),
            (cat["Kopi"], "Caramel Latte", "Latte lembut dengan sentuhan karamel.", 22000, 24, 1, "cream", "CL"),
            (cat["Non Kopi"], "Matcha Cloud", "Matcha creamy dengan foam susu.", 23000, 20, 1, "green", "MC"),
            (cat["Non Kopi"], "Cokelat Rasuna", "Cokelat pekat dengan susu segar.", 21000, 28, 1, "rose", "CR"),
            (cat["Non Kopi"], "Lemon Tea", "Teh lemon segar dengan irisan lemon.", 15000, 30, 1, "lime", "LT"),
            (cat["Makanan"], "Nasi Ayam Sambal Jati", "Ayam gurih, nasi hangat, dan sambal khas.", 32000, 18, 1, "red", "NA"),
            (cat["Makanan"], "Mie Tek-Tek Rasuna", "Mie kuah gurih dengan telur dan sayuran.", 28000, 15, 1, "orange", "MT"),
            (cat["Makanan"], "Rice Bowl Teriyaki", "Ayam teriyaki, telur, dan wijen.", 30000, 16, 1, "navy", "RB"),
            (cat["Camilan"], "Pisang Cokelat", "Pisang renyah dengan cokelat lumer.", 18000, 22, 1, "yellow", "PC"),
            (cat["Camilan"], "Kentang Bumbu Jati", "Kentang goreng dengan bumbu spesial.", 20000, 25, 1, "gold", "KB"),
            (cat["Camilan"], "Roti Bakar Keju", "Roti bakar dengan keju dan susu.", 20000, 20, 1, "purple", "RK"),
        ]
        conn.executemany(
            """
            INSERT INTO menus(category_id,name,description,price,stock,is_available,accent,initials,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            [row + (now_iso(), now_iso()) for row in menu_rows],
        )

    if conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        seed_orders(conn)

    if conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 0:
        seed_notifications(conn)

    # Re-run idempotent backfills after seed data is inserted.
    apply_migrations(conn)
    conn.commit()
    conn.close()


def seed_orders(conn: sqlite3.Connection) -> None:
    menus = {row["name"]: row for row in conn.execute("SELECT * FROM menus")}
    cashier_id = conn.execute("SELECT id FROM users WHERE role='cashier'").fetchone()[0]
    patterns = [
        (["Kopi Susu Jati", "Pisang Cokelat"], [2, 1], "qris"),
        (["Nasi Ayam Sambal Jati", "Lemon Tea"], [1, 1], "cash"),
        (["Matcha Cloud", "Kentang Bumbu Jati"], [1, 1], "qris"),
        (["Americano Lima", "Roti Bakar Keju"], [2, 1], "cash"),
        (["Rice Bowl Teriyaki", "Cokelat Rasuna"], [1, 1], "qris"),
        (["Mie Tek-Tek Rasuna", "Kopi Susu Jati"], [1, 1], "cash"),
    ]
    index = 1
    for days_ago in range(13, -1, -1):
        count = 2 + (days_ago % 4)
        for j in range(count):
            names, qtys, payment = patterns[(days_ago + j) % len(patterns)]
            created = (datetime.now() - timedelta(days=days_ago)).replace(
                hour=9 + (j * 2) % 10, minute=(j * 11) % 60, second=0, microsecond=0
            )
            status = "completed"
            if days_ago == 0:
                status = ["completed", "preparing", "ready", "new"][j % 4]
            order_number = f"JL-{created:%y%m%d}-{index:03d}"
            total = sum(menus[n]["price"] * q for n, q in zip(names, qtys))
            cur = conn.execute(
                """
                INSERT INTO orders(order_number,customer_name,order_type,table_number,status,payment_method,payment_status,total,notes,created_by,client_request_id,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    order_number,
                    ["Dina", "Raka", "Salsa", "Bimo", "Naya"][index % 5],
                    "dine_in" if index % 3 else "takeaway",
                    str((index % 8) + 1) if index % 3 else None,
                    status,
                    payment,
                    "paid",
                    total,
                    "",
                    cashier_id,
                    None,
                    created.isoformat(sep=" "),
                    created.isoformat(sep=" "),
                ),
            )
            order_id = cur.lastrowid
            for name, qty in zip(names, qtys):
                menu = menus[name]
                conn.execute(
                    "INSERT INTO order_items(order_id,menu_id,menu_name,qty,price,subtotal,notes) VALUES (?,?,?,?,?,?,?)",
                    (order_id, menu["id"], name, qty, menu["price"], menu["price"] * qty, ""),
                )
            index += 1


def rows_to_dicts(rows) -> list[dict]:
    return [dict(row) for row in rows]


def parse_json(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", "0") or 0)
    if length < 0 or length > MAX_JSON_BYTES:
        raise ValueError("Ukuran data terlalu besar")
    raw = handler.rfile.read(length) if length else b"{}"
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("Format JSON tidak valid") from exc
    if not isinstance(payload, dict):
        raise ValueError("Data JSON harus berupa objek")
    return payload


def validate_date_range(start: str, end: str) -> tuple[str, str]:
    try:
        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Format tanggal harus YYYY-MM-DD") from exc
    if start_date > end_date:
        raise ValueError("Tanggal mulai tidak boleh melewati tanggal akhir")
    if (end_date - start_date).days > 366:
        raise ValueError("Rentang laporan maksimal 366 hari")
    return start, end


def clean_text(value, *, field: str, max_length: int, required: bool = False) -> str:
    text = str(value or "").strip()
    if required and not text:
        raise ValueError(f"{field} wajib diisi")
    if len(text) > max_length:
        raise ValueError(f"{field} maksimal {max_length} karakter")
    return text


def safe_csv_cell(value):
    """Prevent spreadsheet formula execution for exported user-controlled text."""
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return value
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def validate_menu_payload(body: dict, current: sqlite3.Row | None = None) -> dict:
    category_id = int(body.get("category_id", current["category_id"] if current else 0))
    name = clean_text(
        body.get("name", current["name"] if current else ""),
        field="Nama menu",
        max_length=80,
        required=True,
    )
    description = clean_text(
        body.get("description", current["description"] if current else ""),
        field="Deskripsi",
        max_length=240,
    )
    price = int(body.get("price", current["price"] if current else 0))
    stock = int(body.get("stock", current["stock"] if current else 0))
    if price < 0 or price > 10_000_000:
        raise ValueError("Harga harus berada antara 0 dan 10.000.000")
    if stock < 0 or stock > 9_999:
        raise ValueError("Stok harus berada antara 0 dan 9.999")
    accent = str(body.get("accent", current["accent"] if current else "amber"))
    if accent not in ALLOWED_ACCENTS:
        raise ValueError("Warna kartu tidak valid")
    initials = clean_text(
        body.get("initials", current["initials"] if current else "JL"),
        field="Inisial",
        max_length=3,
    ).upper() or "JL"
    is_available = 1 if body.get(
        "is_available", bool(current["is_available"]) if current else True
    ) else 0
    return {
        "category_id": category_id,
        "name": name,
        "description": description,
        "price": price,
        "stock": stock,
        "is_available": is_available,
        "accent": accent,
        "initials": initials,
    }


def make_order_number(conn: sqlite3.Connection) -> str:
    prefix = datetime.now().strftime("JL-%y%m%d-")
    row = conn.execute(
        "SELECT order_number FROM orders WHERE order_number LIKE ? ORDER BY id DESC LIMIT 1", (prefix + "%",)
    ).fetchone()
    sequence = int(row["order_number"].split("-")[-1]) + 1 if row else 1
    return f"{prefix}{sequence:03d}"


def require_roles(user: dict | None, roles: tuple[str, ...]) -> None:
    if not user:
        raise PermissionError("Sesi tidak valid. Silakan login kembali.")
    if user["role"] not in roles:
        raise PermissionError("Akun ini tidak memiliki akses ke fitur tersebut.")


def get_dashboard(conn: sqlite3.Connection) -> dict:
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    metrics = conn.execute(
        """
        SELECT
          COALESCE(SUM(CASE WHEN date(created_at)=? AND status!='cancelled' THEN total END),0) revenue_today,
          COALESCE(SUM(CASE WHEN date(created_at)=? AND status!='cancelled' THEN 1 END),0) orders_today,
          COALESCE(AVG(CASE WHEN date(created_at)=? AND status!='cancelled' THEN total END),0) avg_today,
          COALESCE(SUM(CASE WHEN date(created_at)=? AND payment_method='qris' AND status!='cancelled' THEN 1 END),0) qris_today,
          COALESCE(SUM(CASE WHEN date(created_at)=? AND status!='cancelled' THEN total END),0) revenue_yesterday,
          COALESCE(SUM(CASE WHEN date(created_at)=? AND status!='cancelled' THEN 1 END),0) orders_yesterday
        FROM orders
        """,
        (today, today, today, today, yesterday, yesterday),
    ).fetchone()
    orders_today = metrics["orders_today"] or 0
    qris_share = round((metrics["qris_today"] / orders_today * 100), 1) if orders_today else 0
    revenue_change = (
        round((metrics["revenue_today"] - metrics["revenue_yesterday"]) / metrics["revenue_yesterday"] * 100, 1)
        if metrics["revenue_yesterday"]
        else 0
    )
    orders_change = (
        round((metrics["orders_today"] - metrics["orders_yesterday"]) / metrics["orders_yesterday"] * 100, 1)
        if metrics["orders_yesterday"]
        else 0
    )

    trend = []
    for days_ago in range(6, -1, -1):
        day = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        row = conn.execute(
            "SELECT COALESCE(SUM(total),0) revenue, COUNT(*) orders FROM orders WHERE date(created_at)=? AND status!='cancelled'",
            (day,),
        ).fetchone()
        trend.append({"date": day, "label": datetime.strptime(day, "%Y-%m-%d").strftime("%a"), "revenue": row["revenue"], "orders": row["orders"]})

    status_counts = {
        row["status"]: row["count"]
        for row in conn.execute(
            "SELECT status, COUNT(*) count FROM orders WHERE date(created_at)=? GROUP BY status", (today,)
        )
    }
    top_menus = rows_to_dicts(
        conn.execute(
            """
            SELECT oi.menu_name name, SUM(oi.qty) qty, SUM(oi.subtotal) revenue
            FROM order_items oi JOIN orders o ON o.id=oi.order_id
            WHERE date(o.created_at) >= date('now','-6 day') AND o.status!='cancelled'
            GROUP BY oi.menu_name ORDER BY qty DESC, revenue DESC LIMIT 5
            """
        )
    )
    recent = rows_to_dicts(
        conn.execute(
            """
            SELECT id,order_number,customer_name,order_type,table_number,status,payment_method,total,created_at
            FROM orders ORDER BY datetime(created_at) DESC LIMIT 7
            """
        )
    )
    low_stock = rows_to_dicts(
        conn.execute(
            """
            SELECT m.id,m.name,m.stock,c.name category
            FROM menus m JOIN categories c ON c.id=m.category_id
            WHERE m.stock <= 8 ORDER BY m.stock ASC LIMIT 5
            """
        )
    )
    return {
        "metrics": {
            "revenue_today": metrics["revenue_today"],
            "orders_today": metrics["orders_today"],
            "avg_today": round(metrics["avg_today"] or 0),
            "qris_share": qris_share,
            "revenue_change": revenue_change,
            "orders_change": orders_change,
        },
        "trend": trend,
        "status_counts": status_counts,
        "top_menus": top_menus,
        "recent_orders": recent,
        "low_stock": low_stock,
    }


def get_order(conn: sqlite3.Connection, order_id: int) -> dict | None:
    order = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not order:
        return None
    result = dict(order)
    result["items"] = rows_to_dicts(conn.execute("SELECT * FROM order_items WHERE order_id=?", (order_id,)))
    payment = conn.execute("SELECT * FROM payments WHERE order_id=?", (order_id,)).fetchone()
    queue = conn.execute("SELECT * FROM kitchen_queue WHERE order_id=?", (order_id,)).fetchone()
    result["payment"] = dict(payment) if payment else None
    result["kitchen_queue"] = dict(queue) if queue else None
    return result


class AppHandler(BaseHTTPRequestHandler):
    server_version = "JatiLimaOS/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def request_origin(self) -> str:
        return self.headers.get("Origin", "").rstrip("/")

    def send_cors_headers(self) -> None:
        origin = self.request_origin()
        if origin and origin in CORS_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, Accept")
            self.send_header("Access-Control-Max-Age", "600")

    def send_security_headers(self, *, html: bool = False) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        if html:
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; connect-src 'self'; base-uri 'self'; "
                "form-action 'self'; frame-ancestors 'none'",
            )

    def send_json(self, payload: dict | list, status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_cors_headers()
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(data)

    def send_error_json(self, message: str, status: int) -> None:
        self.send_json({"ok": False, "message": message}, status)

    def current_user(self) -> dict | None:
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return None
        token = auth[7:]
        session = SESSIONS.get(token)
        if not session:
            return None
        expires_at = session.get("expires_at")
        if not expires_at:
            SESSIONS.pop(token, None)
            return None
        try:
            expired = datetime.fromisoformat(expires_at) <= datetime.now()
        except (TypeError, ValueError):
            expired = True
        if expired:
            SESSIONS.pop(token, None)
            logger.info("session_expired token_prefix=%s", token[:8])
            return None
        return session.get("user")

    def do_OPTIONS(self) -> None:
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/"):
            return self.send_static_error(404, "Endpoint tidak ditemukan")
        origin = self.request_origin()
        if origin and origin not in CORS_ORIGINS:
            return self.send_error_json("Origin frontend tidak diizinkan", 403)
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.send_cors_headers()
        self.send_security_headers()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self.handle_api_get(parsed)
        else:
            self.serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        self.handle_api_write("POST", parsed)

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        self.handle_api_write("PUT", parsed)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        self.handle_api_write("DELETE", parsed)

    def serve_static(self, path: str) -> None:
        relative = "index.html" if path in ("", "/") else path.lstrip("/")
        static_root = STATIC_DIR.resolve()
        candidate = (STATIC_DIR / relative).resolve()

        # Tolak path traversal dan jangan mengubah request aset yang hilang
        # menjadi index.html. Fallback HTML untuk file CSS/JS adalah penyebab
        # browser menerima MIME text/html pada resource statis.
        try:
            candidate.relative_to(static_root)
        except ValueError:
            return self.send_static_error(403, "Akses resource ditolak")

        if not candidate.exists() or not candidate.is_file():
            # Route aplikasi tanpa ekstensi boleh kembali ke shell SPA.
            # Resource dengan ekstensi harus mengembalikan 404 yang jujur.
            if Path(relative).suffix:
                return self.send_static_error(404, "Resource tidak ditemukan")
            candidate = STATIC_DIR / "index.html"

        data = candidate.read_bytes()
        mime = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") or mime in {"application/javascript", "application/json"} else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.send_security_headers(html=mime == "text/html")
        self.end_headers()
        self.wfile.write(data)

    def send_static_error(self, status: int, message: str) -> None:
        data = message.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(data)

    def handle_api_get(self, parsed) -> None:
        user = self.current_user()
        path = parsed.path
        try:
            if path == "/api/health":
                try:
                    return self.send_json({"ok": True, "service": "Jati Lima OS", "data": database_health()})
                except sqlite3.Error:
                    logger.exception("database_health_failed")
                    return self.send_json(
                        {"ok": False, "message": "Database tidak dapat diakses", "data": {"connected": False, "writable": False}},
                        503,
                    )
            require_roles(user, ("owner", "cashier", "kitchen"))
            conn = db_connect()
            try:
                if path == "/api/me":
                    return self.send_json({"ok": True, "user": user})
                if path == "/api/dashboard":
                    require_roles(user, ("owner", "cashier"))
                    return self.send_json({"ok": True, "data": get_dashboard(conn)})
                if path == "/api/categories":
                    rows = rows_to_dicts(conn.execute("SELECT * FROM categories ORDER BY sort_order,name"))
                    return self.send_json({"ok": True, "data": rows})
                if path == "/api/menus":
                    rows = rows_to_dicts(
                        conn.execute(
                            """
                            SELECT m.*,c.name category FROM menus m JOIN categories c ON c.id=m.category_id
                            ORDER BY c.sort_order,m.name
                            """
                        )
                    )
                    return self.send_json({"ok": True, "data": rows})
                if path == "/api/orders":
                    query = parse_qs(parsed.query)
                    status = query.get("status", [""])[0]
                    limit = max(1, min(int(query.get("limit", ["100"])[0]), 300))
                    params = []
                    where = ""
                    if status:
                        requested_statuses = [item.strip() for item in status.split(",") if item.strip()]
                        if not requested_statuses or any(item not in STATUS_LABELS for item in requested_statuses):
                            raise ValueError("Filter status pesanan tidak valid")
                        placeholders = ",".join("?" for _ in requested_statuses)
                        where = f"WHERE o.status IN ({placeholders})"
                        params.extend(requested_statuses)
                    params.append(limit)
                    orders = rows_to_dicts(
                        conn.execute(
                            f"""
                            SELECT o.*,u.name created_by_name FROM orders o
                            LEFT JOIN users u ON u.id=o.created_by
                            {where} ORDER BY datetime(o.created_at) DESC LIMIT ?
                            """,
                            params,
                        )
                    )
                    for order in orders:
                        order["items"] = rows_to_dicts(
                            conn.execute("SELECT * FROM order_items WHERE order_id=?", (order["id"],))
                        )
                    return self.send_json({"ok": True, "data": orders})
                if path.startswith("/api/orders/"):
                    order_id = int(path.rsplit("/", 1)[-1])
                    order = get_order(conn, order_id)
                    if not order:
                        return self.send_error_json("Pesanan tidak ditemukan", 404)
                    return self.send_json({"ok": True, "data": order})
                if path == "/api/kitchen-queue":
                    queue_rows = rows_to_dicts(
                        conn.execute(
                            """
                            SELECT q.id queue_id,q.queue_number,q.status queue_status,q.priority,
                                   q.started_at,q.completed_at,q.created_at queue_created_at,
                                   o.*,u.name created_by_name
                            FROM kitchen_queue q
                            JOIN orders o ON o.id=q.order_id
                            LEFT JOIN users u ON u.id=o.created_by
                            WHERE q.status IN ('waiting','preparing','ready')
                            ORDER BY CASE q.priority WHEN 'urgent' THEN 0 ELSE 1 END, datetime(q.created_at) ASC
                            LIMIT 150
                            """
                        )
                    )
                    for order in queue_rows:
                        order["status"] = {"waiting": "new", "preparing": "preparing", "ready": "ready"}[order["queue_status"]]
                        order["items"] = rows_to_dicts(
                            conn.execute("SELECT * FROM order_items WHERE order_id=?", (order["id"],))
                        )
                    return self.send_json({"ok": True, "data": queue_rows})
                if path == "/api/notifications/count":
                    unread = conn.execute(
                        "SELECT COUNT(*) FROM notifications WHERE user_id=? AND read_at IS NULL",
                        (user["id"],),
                    ).fetchone()[0]
                    return self.send_json({"ok": True, "unread": unread})
                if path == "/api/notifications":
                    query = parse_qs(parsed.query)
                    unread_only = query.get("unread", ["0"])[0] == "1"
                    limit = max(1, min(int(query.get("limit", ["100"])[0]), 300))
                    where = "AND n.read_at IS NULL" if unread_only else ""
                    rows = rows_to_dicts(
                        conn.execute(
                            f"""
                            SELECT n.id,n.order_id,n.type,n.title,n.message,n.target_page,n.read_at,n.created_at,
                                   o.order_number
                            FROM notifications n
                            LEFT JOIN orders o ON o.id=n.order_id
                            WHERE n.user_id=? {where}
                            ORDER BY CASE WHEN n.read_at IS NULL THEN 0 ELSE 1 END, datetime(n.created_at) DESC
                            LIMIT ?
                            """,
                            (user["id"], limit),
                        )
                    )
                    return self.send_json({"ok": True, "data": rows})
                if path == "/api/audit-logs":
                    require_roles(user, ("owner",))
                    query = parse_qs(parsed.query)
                    limit = max(1, min(int(query.get("limit", ["100"])[0]), 500))
                    rows = rows_to_dicts(
                        conn.execute(
                            """
                            SELECT a.id,a.user_id,a.role,a.action,a.entity_type,a.entity_id,a.status,a.details,a.created_at,
                                   u.name user_name
                            FROM audit_logs a
                            LEFT JOIN users u ON u.id=a.user_id
                            ORDER BY datetime(a.created_at) DESC,a.id DESC LIMIT ?
                            """,
                            (limit,),
                        )
                    )
                    return self.send_json({"ok": True, "data": rows})
                if path == "/api/reports":
                    require_roles(user, ("owner", "cashier"))
                    query = parse_qs(parsed.query)
                    start = query.get("start", [(datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d")])[0]
                    end = query.get("end", [datetime.now().strftime("%Y-%m-%d")])[0]
                    start, end = validate_date_range(start, end)
                    rows = rows_to_dicts(
                        conn.execute(
                            """
                            SELECT id,order_number,customer_name,order_type,table_number,status,payment_method,payment_status,total,created_at
                            FROM orders WHERE date(created_at) BETWEEN ? AND ?
                            ORDER BY datetime(created_at) DESC
                            """,
                            (start, end),
                        )
                    )
                    summary = conn.execute(
                        """
                        SELECT COALESCE(SUM(CASE WHEN status!='cancelled' THEN total END),0) revenue,
                               SUM(CASE WHEN status!='cancelled' THEN 1 ELSE 0 END) transactions,
                               COALESCE(AVG(CASE WHEN status!='cancelled' THEN total END),0) average,
                               SUM(CASE WHEN payment_method='qris' AND status!='cancelled' THEN 1 ELSE 0 END) qris_count,
                               SUM(CASE WHEN payment_method='cash' AND status!='cancelled' THEN 1 ELSE 0 END) cash_count
                        FROM orders WHERE date(created_at) BETWEEN ? AND ?
                        """,
                        (start, end),
                    ).fetchone()
                    return self.send_json({"ok": True, "summary": dict(summary), "data": rows})
                if path == "/api/reports.csv":
                    require_roles(user, ("owner", "cashier"))
                    query = parse_qs(parsed.query)
                    start = query.get("start", [(datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d")])[0]
                    end = query.get("end", [datetime.now().strftime("%Y-%m-%d")])[0]
                    start, end = validate_date_range(start, end)
                    rows = conn.execute(
                        """
                        SELECT order_number,customer_name,order_type,table_number,status,payment_method,payment_status,total,created_at
                        FROM orders WHERE date(created_at) BETWEEN ? AND ? ORDER BY datetime(created_at) DESC
                        """,
                        (start, end),
                    )
                    output = io.StringIO()
                    writer = csv.writer(output)
                    writer.writerow(["Nomor", "Pelanggan", "Jenis", "Meja", "Status", "Pembayaran", "Status Bayar", "Total", "Waktu"])
                    for row in rows:
                        writer.writerow([safe_csv_cell(value) for value in row])
                    data = output.getvalue().encode("utf-8-sig")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/csv; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="laporan-{start}-{end}.csv"')
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_cors_headers()
                    self.send_security_headers()
                    self.end_headers()
                    self.wfile.write(data)
                    return
                return self.send_error_json("Endpoint tidak ditemukan", 404)
            finally:
                conn.close()
        except PermissionError as exc:
            self.send_error_json(str(exc), 401 if not user else 403)
        except ValueError as exc:
            self.send_error_json(str(exc), 400)
        except sqlite3.Error:
            logger.exception("database_error method=GET path=%s", path)
            self.send_error_json("Terjadi gangguan pada penyimpanan data", 500)
        except Exception:
            logger.exception("unexpected_error method=GET path=%s", path)
            self.send_error_json("Terjadi kesalahan server yang tidak terduga", 500)

    def handle_api_write(self, method: str, parsed) -> None:
        path = parsed.path
        user = self.current_user()
        try:
            if method == "POST" and path == "/api/login":
                body = parse_json(self)
                email = clean_text(
                    body.get("email", ""), field="Email", max_length=254, required=True
                ).lower()
                password = str(body.get("password", ""))
                if not password:
                    raise ValueError("Password wajib diisi")
                if len(password) > 256:
                    raise ValueError("Password terlalu panjang")
                conn = db_connect()
                try:
                    row = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email,)).fetchone()
                    if not row or not verify_password(password, row["password_hash"]):
                        create_audit_log(
                            conn, user_id=None, role=None, action="LOGIN", entity_type="session",
                            status="failed", details={"email_domain": email.rsplit("@", 1)[-1] if "@" in email else "invalid"},
                        )
                        conn.commit()
                        return self.send_error_json("Email atau password salah", 401)
                    create_audit_log(
                        conn, user_id=row["id"], role=row["role"], action="LOGIN",
                        entity_type="session", entity_id=row["id"], status="success",
                    )
                    conn.commit()
                finally:
                    conn.close()
                token = secrets.token_urlsafe(32)
                user_data = {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}
                expires_at = (datetime.now() + timedelta(hours=SESSION_TTL_HOURS)).replace(microsecond=0).isoformat()
                SESSIONS[token] = {"user": user_data, "expires_at": expires_at}
                logger.info("login_success user_id=%s role=%s", user_data["id"], user_data["role"])
                return self.send_json(
                    {
                        "ok": True,
                        "token": token,
                        "user": user_data,
                        "expires_at": expires_at,
                        "expires_in_seconds": SESSION_TTL_HOURS * 3600,
                    }
                )

            require_roles(user, ("owner", "cashier", "kitchen"))
            body = parse_json(self) if method in ("POST", "PUT") else {}
            conn = db_connect()
            try:
                if method == "POST" and path == "/api/logout":
                    create_audit_log(
                        conn, user_id=user["id"], role=user["role"], action="LOGOUT",
                        entity_type="session", entity_id=user["id"], status="success",
                    )
                    conn.commit()
                    auth = self.headers.get("Authorization", "")
                    if auth.startswith("Bearer "):
                        SESSIONS.pop(auth[7:], None)
                    return self.send_json({"ok": True})

                if method == "POST" and path == "/api/orders":
                    require_roles(user, ("owner", "cashier"))
                    items = body.get("items") or []
                    if not isinstance(items, list) or not items:
                        raise ValueError("Keranjang pesanan masih kosong")
                    if len(items) > 50:
                        raise ValueError("Satu pesanan maksimal berisi 50 baris menu")

                    order_type = str(body.get("order_type", "dine_in"))
                    if order_type not in ("dine_in", "takeaway"):
                        raise ValueError("Jenis pesanan tidak valid")
                    payment = str(body.get("payment_method", ""))
                    if payment not in ("cash", "qris"):
                        raise ValueError("Metode pembayaran wajib dipilih")
                    payment_confirmed = body.get("payment_confirmed") is True
                    if payment == "qris" and not payment_confirmed:
                        raise ValueError(
                            "Konfirmasi bahwa pembayaran QRIS sudah diterima sebelum membuat pesanan"
                        )
                    try:
                        cash_received = int(body.get("cash_received", 0) or 0)
                    except (TypeError, ValueError) as exc:
                        raise ValueError("Nominal pembayaran tunai tidak valid") from exc
                    if cash_received < 0 or cash_received > 100_000_000:
                        raise ValueError("Nominal pembayaran tunai tidak valid")
                    customer_name = clean_text(
                        body.get("customer_name", "Pelanggan"),
                        field="Nama pelanggan",
                        max_length=60,
                    ) or "Pelanggan"
                    table_number = (
                        clean_text(
                            body.get("table_number", ""),
                            field="Nomor meja",
                            max_length=12,
                        )
                        if order_type == "dine_in"
                        else ""
                    )
                    notes = clean_text(
                        body.get("notes", ""),
                        field="Catatan pesanan",
                        max_length=180,
                    )
                    client_request_id = clean_text(
                        body.get("client_request_id", ""),
                        field="ID permintaan",
                        max_length=80,
                    ) or None
                    if order_type == "dine_in" and not table_number:
                        raise ValueError("Nomor meja wajib diisi untuk dine in")
                    if order_type == "takeaway":
                        table_number = ""

                    requested: dict[int, dict] = {}
                    for item in items:
                        if not isinstance(item, dict):
                            raise ValueError("Format item pesanan tidak valid")
                        menu_id = int(item.get("menu_id", 0))
                        qty = int(item.get("qty", 0))
                        if menu_id <= 0 or qty <= 0 or qty > 99:
                            raise ValueError("Jumlah menu harus berada antara 1 dan 99")
                        item_notes = clean_text(
                            item.get("notes", ""),
                            field="Catatan item",
                            max_length=120,
                        )
                        if menu_id not in requested:
                            requested[menu_id] = {"qty": 0, "notes": item_notes}
                        requested[menu_id]["qty"] += qty
                        if requested[menu_id]["qty"] > 99:
                            raise ValueError("Jumlah satu menu maksimal 99 item")

                    try:
                        conn.execute("BEGIN IMMEDIATE")
                        if client_request_id:
                            existing = conn.execute(
                                "SELECT id FROM orders WHERE created_by=? AND client_request_id=?",
                                (user["id"], client_request_id),
                            ).fetchone()
                            if existing:
                                conn.commit()
                                logger.info(
                                    "order_create_idempotent user_id=%s order_id=%s",
                                    user["id"], existing["id"],
                                )
                                return self.send_json(
                                    {
                                        "ok": True,
                                        "message": "Pesanan sebelumnya sudah tersimpan",
                                        "duplicate": True,
                                        "data": get_order(conn, existing["id"]),
                                    },
                                    200,
                                )
                        logger.info(
                            "order_create_started user_id=%s item_lines=%s client_request_id=%s",
                            user["id"], len(items), client_request_id or "-",
                        )
                        normalized = []
                        total = 0
                        for menu_id, request in requested.items():
                            menu = conn.execute(
                                "SELECT * FROM menus WHERE id=?", (menu_id,)
                            ).fetchone()
                            if not menu or not menu["is_available"]:
                                raise ValueError("Salah satu menu tidak tersedia")
                            if menu["stock"] < request["qty"]:
                                raise ValueError(
                                    f"Stok {menu['name']} tidak mencukupi"
                                )
                            subtotal = menu["price"] * request["qty"]
                            normalized.append(
                                (menu, request["qty"], subtotal, request["notes"])
                            )
                            total += subtotal

                        created = now_iso()
                        order_number = make_order_number(conn)
                        cur = conn.execute(
                            """
                            INSERT INTO orders(order_number,customer_name,order_type,table_number,status,payment_method,payment_status,total,notes,created_by,client_request_id,created_at,updated_at,subtotal,service_fee)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                            """,
                            (
                                order_number, customer_name, order_type,
                                table_number or None, "new", payment, "paid", total,
                                notes, user["id"], client_request_id, created, created, total, 0,
                            ),
                        )
                        order_id = cur.lastrowid
                        amount_received = total if payment == "qris" else cash_received
                        if payment == "cash" and amount_received < total:
                            raise ValueError(f"Uang diterima kurang {total - amount_received}")
                        conn.execute(
                            """
                            INSERT INTO payments(order_id,method,amount,amount_received,change_amount,status,created_at,updated_at)
                            VALUES (?,?,?,?,?,'paid',?,?)
                            """,
                            (order_id, payment, total, amount_received, max(0, amount_received - total), created, created),
                        )
                        conn.execute(
                            """
                            INSERT INTO kitchen_queue(order_id,queue_number,status,priority,created_at,updated_at)
                            VALUES (?,?,'waiting','normal',?,?)
                            """,
                            (order_id, order_number, created, created),
                        )
                        low_stock_items: list[tuple[str, int]] = []
                        for menu, qty, subtotal, item_notes in normalized:
                            conn.execute(
                                "INSERT INTO order_items(order_id,menu_id,menu_name,qty,price,subtotal,notes) VALUES (?,?,?,?,?,?,?)",
                                (order_id, menu["id"], menu["name"], qty, menu["price"], subtotal, item_notes),
                            )
                            updated = conn.execute(
                                "UPDATE menus SET stock=stock-?,updated_at=? WHERE id=? AND stock>=?",
                                (qty, created, menu["id"], qty),
                            )
                            if updated.rowcount != 1:
                                raise ValueError(f"Stok {menu['name']} baru saja berubah")
                            remaining_stock = int(menu["stock"]) - qty
                            if int(menu["stock"]) > 5 and remaining_stock <= 5:
                                low_stock_items.append((menu["name"], remaining_stock))

                        kitchen_user_ids = [
                            row["id"] for row in conn.execute("SELECT id FROM users WHERE role='kitchen'")
                        ]
                        for kitchen_user_id in kitchen_user_ids:
                            create_notification(
                                conn,
                                user_id=kitchen_user_id,
                                order_id=order_id,
                                title="Pesanan baru masuk",
                                message=f"{order_number} telah masuk ke antrean dapur",
                                target_page="kitchen",
                                notification_type="order_new",
                            )

                        create_notification(
                            conn,
                            user_id=user["id"],
                            order_id=order_id,
                            title="Pesanan berhasil dibuat",
                            message=f"{order_number} tersimpan dan masuk ke antrean dapur",
                            target_page="reports",
                            notification_type="order_created",
                        )

                        create_notification(
                            conn,
                            user_id=user["id"],
                            order_id=order_id,
                            title="Pembayaran diterima",
                            message=f"Pembayaran {payment.upper()} untuk {order_number} telah dicatat",
                            target_page="reports",
                            notification_type="payment_received",
                        )

                        if low_stock_items:
                            owner_user_ids = [
                                row["id"] for row in conn.execute("SELECT id FROM users WHERE role='owner'")
                            ]
                            for menu_name, remaining_stock in low_stock_items:
                                for owner_user_id in owner_user_ids:
                                    create_notification(
                                        conn,
                                        user_id=owner_user_id,
                                        title="Stok hampir habis",
                                        message=f"Stok {menu_name} tersisa {remaining_stock}",
                                        target_page="menu",
                                        notification_type="stock_low",
                                    )
                        create_audit_log(
                            conn, user_id=user["id"], role=user["role"], action="CREATE_ORDER",
                            entity_type="order", entity_id=order_id, status="success",
                            details={
                                "order_number": order_number,
                                "total": total,
                                "payment_method": payment,
                                "payment_confirmed": payment == "cash" or payment_confirmed,
                            },
                        )
                        conn.commit()
                        logger.info(
                            "order_create_success user_id=%s order_id=%s order_number=%s total=%s",
                            user["id"], order_id, order_number, total,
                        )
                    except Exception as exc:
                        conn.rollback()
                        try:
                            audit_conn = db_connect()
                            create_audit_log(
                                audit_conn, user_id=user["id"], role=user["role"], action="CREATE_ORDER",
                                entity_type="order", status="failed", details={"reason": str(exc)[:180]},
                            )
                            audit_conn.commit()
                            audit_conn.close()
                        except sqlite3.Error:
                            logger.exception("order_create_audit_log_failed user_id=%s", user["id"])
                        if isinstance(exc, ValueError):
                            logger.warning(
                                "order_create_rejected user_id=%s reason=%s",
                                user["id"], str(exc)[:180],
                            )
                        else:
                            logger.exception("order_create_failed user_id=%s", user["id"])
                        raise
                    return self.send_json(
                        {"ok": True, "message": "Pesanan berhasil dibuat", "data": get_order(conn, order_id)},
                        201,
                    )

                if method == "PUT" and path.startswith("/api/notifications/") and path.endswith("/read"):
                    notification_id = int(path.split("/")[3])
                    notification = conn.execute(
                        "SELECT * FROM notifications WHERE id=? AND user_id=?",
                        (notification_id, user["id"]),
                    ).fetchone()
                    if not notification:
                        return self.send_error_json("Notifikasi tidak ditemukan", 404)
                    read_at = notification["read_at"] or now_iso()
                    if notification["read_at"] is None:
                        conn.execute(
                            "UPDATE notifications SET read_at=? WHERE id=? AND user_id=?",
                            (read_at, notification_id, user["id"]),
                        )
                        create_audit_log(
                            conn, user_id=user["id"], role=user["role"], action="READ_NOTIFICATION",
                            entity_type="notification", entity_id=notification_id, status="success",
                        )
                        conn.commit()
                        logger.info(
                            "notification_read user_id=%s notification_id=%s",
                            user["id"], notification_id,
                        )
                    return self.send_json(
                        {
                            "ok": True,
                            "message": "Notifikasi ditandai sudah dibaca",
                            "data": {"id": notification_id, "read_at": read_at},
                        }
                    )

                if method == "PUT" and path == "/api/notifications/read-all":
                    read_at = now_iso()
                    updated = conn.execute(
                        "UPDATE notifications SET read_at=? WHERE user_id=? AND read_at IS NULL",
                        (read_at, user["id"]),
                    ).rowcount
                    create_audit_log(
                        conn, user_id=user["id"], role=user["role"], action="READ_ALL_NOTIFICATIONS",
                        entity_type="notification", status="success", details={"updated": updated},
                    )
                    conn.commit()
                    return self.send_json(
                        {"ok": True, "message": f"{updated} notifikasi ditandai sudah dibaca", "updated": updated}
                    )

                if method == "PUT" and path.startswith("/api/orders/") and path.endswith("/status"):
                    order_id = int(path.split("/")[3])
                    status = str(body.get("status", ""))
                    if status not in STATUS_LABELS:
                        raise ValueError("Status pesanan tidak valid")
                    try:
                        # Lock before reading the current status. This prevents two
                        # concurrent cancellation requests from restoring stock twice.
                        conn.execute("BEGIN IMMEDIATE")
                        order = conn.execute(
                            "SELECT * FROM orders WHERE id=?", (order_id,)
                        ).fetchone()
                        if not order:
                            conn.rollback()
                            return self.send_error_json("Pesanan tidak ditemukan", 404)
                        current_status = order["status"]
                        if status == current_status:
                            raise ValueError(
                                f"Pesanan sudah berstatus {STATUS_LABELS[status]}"
                            )
                        if status not in STATUS_TRANSITIONS[current_status]:
                            raise ValueError(
                                f"Status {STATUS_LABELS[current_status]} tidak dapat diubah langsung menjadi {STATUS_LABELS[status]}"
                            )
                        allowed_by_role = {
                            "owner": {"preparing", "ready", "completed", "cancelled"},
                            "cashier": {"completed", "cancelled"},
                            "kitchen": {"preparing", "ready"},
                        }
                        if status not in allowed_by_role[user["role"]]:
                            raise PermissionError(
                                "Peran Anda tidak dapat memilih status tersebut"
                            )
                        if status == "cancelled":
                            items = conn.execute(
                                "SELECT menu_id,qty FROM order_items WHERE order_id=?",
                                (order_id,),
                            )
                            for item in items:
                                conn.execute(
                                    "UPDATE menus SET stock=stock+?,updated_at=? WHERE id=?",
                                    (item["qty"], now_iso(), item["menu_id"]),
                                )
                        changed_at = now_iso()
                        updated = conn.execute(
                            "UPDATE orders SET status=?,updated_at=? WHERE id=? AND status=?",
                            (status, changed_at, order_id, current_status),
                        )
                        if updated.rowcount != 1:
                            raise ValueError(
                                "Status pesanan baru saja berubah. Muat ulang data lalu coba kembali."
                            )
                        queue_status = {
                            "preparing": "preparing",
                            "ready": "ready",
                            "completed": "completed",
                            "cancelled": "cancelled",
                        }[status]
                        conn.execute(
                            """
                            UPDATE kitchen_queue
                            SET status=?,
                                started_at=CASE WHEN ?='preparing' AND started_at IS NULL THEN ? ELSE started_at END,
                                completed_at=CASE WHEN ? IN ('completed','cancelled') THEN ? ELSE completed_at END,
                                updated_at=?
                            WHERE order_id=?
                            """,
                            (queue_status, queue_status, changed_at, queue_status, changed_at, changed_at, order_id),
                        )
                        if status == "cancelled":
                            conn.execute(
                                "UPDATE payments SET status='cancelled',updated_at=? WHERE order_id=?",
                                (changed_at, order_id),
                            )
                        create_audit_log(
                            conn, user_id=user["id"], role=user["role"], action="CHANGE_ORDER_STATUS",
                            entity_type="order", entity_id=order_id, status="success",
                            details={"from": current_status, "to": status},
                        )
                        status_notifications = {
                            "preparing": ("Pesanan sedang diproses", "order_processing"),
                            "ready": ("Pesanan siap disajikan", "order_ready"),
                            "completed": ("Pesanan telah selesai", "order_completed"),
                            "cancelled": ("Pesanan dibatalkan", "order_cancelled"),
                        }
                        title, notification_type = status_notifications[status]
                        notified_users: set[int] = set()
                        if order["created_by"]:
                            create_notification(
                                conn,
                                user_id=order["created_by"],
                                order_id=order_id,
                                title=title,
                                message=f"{order['order_number']} berstatus {STATUS_LABELS[status]}",
                                target_page="reports",
                                notification_type=notification_type,
                            )
                            notified_users.add(int(order["created_by"]))
                        if status == "cancelled":
                            recipients = conn.execute(
                                "SELECT id,role FROM users WHERE role IN ('owner','kitchen')"
                            ).fetchall()
                            for recipient in recipients:
                                if int(recipient["id"]) in notified_users or int(recipient["id"]) == int(user["id"]):
                                    continue
                                create_notification(
                                    conn,
                                    user_id=recipient["id"],
                                    order_id=order_id,
                                    title="Pesanan dibatalkan",
                                    message=f"{order['order_number']} telah dibatalkan",
                                    target_page="kitchen" if recipient["role"] == "kitchen" else "reports",
                                    notification_type="order_cancelled",
                                )
                        conn.commit()
                        logger.info(
                            "order_status_changed actor_id=%s order_id=%s from=%s to=%s",
                            user["id"], order_id, current_status, status,
                        )
                    except Exception:
                        conn.rollback()
                        raise
                    return self.send_json(
                        {
                            "ok": True,
                            "message": f"Status diubah menjadi {STATUS_LABELS[status]}",
                            "data": get_order(conn, order_id),
                        }
                    )

                if method == "POST" and path == "/api/menus":
                    require_roles(user, ("owner",))
                    fields = validate_menu_payload(body)
                    try:
                        conn.execute("BEGIN IMMEDIATE")
                        category = conn.execute(
                            "SELECT id FROM categories WHERE id=?",
                            (fields["category_id"],),
                        ).fetchone()
                        if not category:
                            raise ValueError("Kategori menu tidak ditemukan")
                        duplicate = conn.execute(
                            "SELECT id FROM menus WHERE lower(name)=lower(?)",
                            (fields["name"],),
                        ).fetchone()
                        if duplicate:
                            raise ValueError("Nama menu sudah digunakan")
                        created = now_iso()
                        cur = conn.execute(
                            """
                            INSERT INTO menus(category_id,name,description,price,stock,is_available,accent,initials,created_at,updated_at)
                            VALUES (?,?,?,?,?,?,?,?,?,?)
                            """,
                            (*fields.values(), created, created),
                        )
                        create_audit_log(
                            conn, user_id=user["id"], role=user["role"], action="CREATE_MENU",
                            entity_type="menu", entity_id=cur.lastrowid, status="success",
                            details={"name": fields["name"], "stock": fields["stock"]},
                        )
                        conn.commit()
                    except Exception:
                        conn.rollback()
                        raise
                    row = conn.execute(
                        "SELECT m.*,c.name category FROM menus m JOIN categories c ON c.id=m.category_id WHERE m.id=?",
                        (cur.lastrowid,),
                    ).fetchone()
                    return self.send_json(
                        {
                            "ok": True,
                            "message": "Menu berhasil ditambahkan",
                            "data": dict(row),
                        },
                        201,
                    )

                if method == "PUT" and path.startswith("/api/menus/"):
                    require_roles(user, ("owner",))
                    menu_id = int(path.rsplit("/", 1)[-1])
                    try:
                        conn.execute("BEGIN IMMEDIATE")
                        menu = conn.execute(
                            "SELECT * FROM menus WHERE id=?", (menu_id,)
                        ).fetchone()
                        if not menu:
                            conn.rollback()
                            return self.send_error_json("Menu tidak ditemukan", 404)
                        fields = validate_menu_payload(body, menu)
                        category = conn.execute(
                            "SELECT id FROM categories WHERE id=?",
                            (fields["category_id"],),
                        ).fetchone()
                        if not category:
                            raise ValueError("Kategori menu tidak ditemukan")
                        duplicate = conn.execute(
                            "SELECT id FROM menus WHERE lower(name)=lower(?) AND id!=?",
                            (fields["name"], menu_id),
                        ).fetchone()
                        if duplicate:
                            raise ValueError("Nama menu sudah digunakan")
                        conn.execute(
                            """
                            UPDATE menus SET category_id=?,name=?,description=?,price=?,stock=?,is_available=?,accent=?,initials=?,updated_at=? WHERE id=?
                            """,
                            (*fields.values(), now_iso(), menu_id),
                        )
                        create_audit_log(
                            conn, user_id=user["id"], role=user["role"], action="UPDATE_MENU",
                            entity_type="menu", entity_id=menu_id, status="success",
                            details={"name": fields["name"], "stock": fields["stock"]},
                        )
                        conn.commit()
                    except Exception:
                        conn.rollback()
                        raise
                    row = conn.execute(
                        "SELECT m.*,c.name category FROM menus m JOIN categories c ON c.id=m.category_id WHERE m.id=?",
                        (menu_id,),
                    ).fetchone()
                    return self.send_json(
                        {
                            "ok": True,
                            "message": "Menu berhasil diperbarui",
                            "data": dict(row),
                        }
                    )

                if method == "DELETE" and path.startswith("/api/menus/"):
                    require_roles(user, ("owner",))
                    menu_id = int(path.rsplit("/", 1)[-1])
                    try:
                        conn.execute("BEGIN IMMEDIATE")
                        menu = conn.execute(
                            "SELECT * FROM menus WHERE id=?", (menu_id,)
                        ).fetchone()
                        if not menu:
                            conn.rollback()
                            return self.send_error_json("Menu tidak ditemukan", 404)
                        used = conn.execute(
                            "SELECT COUNT(*) FROM order_items WHERE menu_id=?",
                            (menu_id,),
                        ).fetchone()[0]
                        if used:
                            conn.execute(
                                "UPDATE menus SET is_available=0,updated_at=? WHERE id=?",
                                (now_iso(), menu_id),
                            )
                            message = (
                                "Menu pernah digunakan, sehingga dinonaktifkan agar riwayat tetap aman"
                            )
                        else:
                            conn.execute("DELETE FROM menus WHERE id=?", (menu_id,))
                            message = "Menu berhasil dihapus"
                        create_audit_log(
                            conn, user_id=user["id"], role=user["role"], action="DELETE_MENU",
                            entity_type="menu", entity_id=menu_id, status="success",
                            details={"soft_delete": bool(used)},
                        )
                        conn.commit()
                    except Exception:
                        conn.rollback()
                        raise
                    return self.send_json({"ok": True, "message": message})

                return self.send_error_json("Endpoint tidak ditemukan", 404)
            finally:
                conn.close()
        except PermissionError as exc:
            self.send_error_json(str(exc), 401 if not user else 403)
        except ValueError as exc:
            self.send_error_json(str(exc), 400)
        except sqlite3.Error:
            logger.exception("database_error method=%s path=%s", method, path)
            self.send_error_json("Terjadi gangguan pada penyimpanan data", 500)
        except Exception:
            logger.exception("unexpected_error method=%s path=%s", method, path)
            self.send_error_json("Terjadi kesalahan server yang tidak terduga", 500)


def main() -> None:
    init_database()
    logger.info("application_started host=%s port=%s database=%s", HOST, PORT, DB_PATH)
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    print("=" * 58)
    print("Jati Lima OS berjalan")
    print(f"Buka: http://{HOST}:{PORT}")
    print("Login demo: owner@jati5.local / owner123")
    print("Tekan Ctrl+C untuk berhenti")
    print("=" * 58)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
