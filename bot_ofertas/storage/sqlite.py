import sqlite3
from datetime import datetime

from bot_ofertas.core.models import Product


class SQLiteOfferStorage:
    def __init__(self, database: str = ":memory:"):
        self.connection = sqlite3.connect(database)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id TEXT NOT NULL,
                marketplace TEXT NOT NULL,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                image_url TEXT,
                source_url TEXT NOT NULL,
                affiliate_url TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (product_id, marketplace, user_id)
            )
        """)
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS price_captures (
                product_id TEXT NOT NULL,
                marketplace TEXT NOT NULL,
                user_id TEXT NOT NULL,
                price REAL NOT NULL,
                captured_at TEXT NOT NULL
            )
        """)
        self.connection.commit()

    def save_product_capture(self, product: Product, user_id: str, captured_at: datetime) -> bool:
        timestamp = captured_at.isoformat()
        previous = self.connection.execute(
            "SELECT price FROM price_captures WHERE product_id = ? AND marketplace = ? AND user_id = ? ORDER BY captured_at DESC LIMIT 1",
            (product.product_id, product.marketplace, user_id),
        ).fetchone()
        if previous and previous[0] == product.current_price:
            self.record_status(product, user_id, "available")
            return False
        self.connection.execute(
            """INSERT OR IGNORE INTO products
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (product.product_id, product.marketplace, user_id, product.title, product.image_url,
             product.source_url, product.affiliate_url, timestamp),
        )
        self.connection.execute(
            """INSERT INTO price_captures VALUES (?, ?, ?, ?, ?)""",
            (product.product_id, product.marketplace, user_id, product.current_price, timestamp),
        )
        self.connection.commit()
        return True

    def latest_capture(self, product_id: str, user_id: str):
        return self.connection.execute(
            "SELECT price, captured_at FROM price_captures WHERE product_id = ? AND user_id = ? ORDER BY captured_at DESC LIMIT 1",
            (product_id, user_id),
        ).fetchone()

    def record_status(self, product: Product, user_id: str, status: str) -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (product.product_id, product.marketplace, user_id, product.title, product.image_url,
             product.source_url, product.affiliate_url, datetime.now().isoformat()),
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS offer_status (product_id TEXT, marketplace TEXT, user_id TEXT, status TEXT, recorded_at TEXT)"
        )
        self.connection.execute("INSERT INTO offer_status VALUES (?, ?, ?, ?, ?)",
                                (product.product_id, product.marketplace, user_id, status, datetime.now().isoformat()))
        self.connection.commit()

    def latest_status(self, product_id: str, user_id: str):
        return self.connection.execute(
            "SELECT status FROM offer_status WHERE product_id = ? AND user_id = ? ORDER BY recorded_at DESC LIMIT 1",
            (product_id, user_id),
        ).fetchone()[0]

    def count_captures(self) -> int:
        return self.connection.execute("SELECT COUNT(*) FROM price_captures").fetchone()[0]
