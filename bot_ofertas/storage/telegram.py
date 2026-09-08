import re
import sqlite3
from datetime import datetime, timezone


class SQLiteTelegramDeliveryStore:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS telegram_deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                chat_id TEXT NOT NULL,
                status TEXT NOT NULL,
                message_id INTEGER,
                error TEXT,
                created_at TEXT NOT NULL
            )
        """)
        self.connection.commit()

    def record_telegram_delivery(self, **record):
        error = re.sub(r"(?i)(token|secret|password)\s*=[^\s]+", r"\1=[redacted]", record.get("error", ""))
        self.connection.execute(
            "INSERT INTO telegram_deliveries(user_id, chat_id, status, message_id, error, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (record["user_id"], record["chat_id"], record["status"], record.get("message_id"), error, datetime.now(timezone.utc).isoformat()),
        )
        self.connection.commit()
