import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "trailgear.db"


def get_db_path() -> str:
    return os.getenv("TRAILGEAR_DB_PATH", str(DEFAULT_DB_PATH))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS shop_assistants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                staff_code TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS equipment_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                daily_price REAL NOT NULL,
                deposit_amount REAL NOT NULL,
                total_stock INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS rentals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL REFERENCES customers(id),
                shop_assistant_id INTEGER REFERENCES shop_assistants(id),
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                status TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS rental_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rental_id INTEGER NOT NULL REFERENCES rentals(id),
                equipment_item_id INTEGER NOT NULL REFERENCES equipment_items(id),
                quantity INTEGER NOT NULL,
                unit_daily_price REAL NOT NULL,
                unit_deposit_amount REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rental_id INTEGER NOT NULL UNIQUE REFERENCES rentals(id),
                amount REAL NOT NULL,
                provider_reference TEXT NOT NULL UNIQUE,
                paid_at TEXT NOT NULL,
                is_confirmed INTEGER NOT NULL
            );
            """
        )

        cur = conn.execute("SELECT COUNT(*) FROM customers")
        if cur.fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO customers (id, full_name, email, phone) VALUES (1, 'Olena Kovalenko', 'olena@example.com', '+380501112233')"
            )
            conn.execute(
                "INSERT INTO shop_assistants (id, full_name, staff_code) VALUES (1, 'Taras Melnyk', 'STAFF-01')"
            )
            conn.executemany(
                """
                INSERT INTO equipment_items (id, name, category, daily_price, deposit_amount, total_stock)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (1, "MSR Hubba Hubba NX 2 Tent", "Tents", 15.0, 100.0, 2),
                    (2, "Osprey Atmos AG 65 Backpack", "Backpacks", 10.0, 60.0, 3),
                ],
            )