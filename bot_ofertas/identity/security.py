import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from bot_ofertas.storage.migrations import migrate


_ITERATIONS = 600_000


def hash_password(password: str) -> tuple[str, str]:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, digest_hex: str) -> bool:
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), _ITERATIONS)
    return hmac.compare_digest(candidate.hex(), digest_hex)


class AuthStore:
    def __init__(self, database: str = ":memory:", session_minutes: int = 60):
        self.connection = sqlite3.connect(database)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.session_minutes = session_minutes
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                csrf_token_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS affiliate_secrets (
                user_id INTEGER PRIMARY KEY REFERENCES users(id),
                code TEXT NOT NULL
            );
        """)
        self.connection.commit()
        migrate(self.connection)

    def create_user(self, email: str, password: str, affiliate_code: str = "") -> int:
        salt, digest = hash_password(password)
        cursor = self.connection.execute(
            "INSERT INTO users(email, password_salt, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (email.strip().lower(), salt, digest, datetime.now(timezone.utc).isoformat()),
        )
        user_id = cursor.lastrowid
        self.connection.execute("INSERT INTO affiliate_secrets VALUES (?, ?)", (user_id, affiliate_code))
        now = datetime.now(timezone.utc).isoformat()
        tenant_cursor = self.connection.execute(
            "INSERT INTO tenants(name, slug, created_at) VALUES (?, ?, ?)",
            (email.strip().lower(), f"tenant-{user_id}", now),
        )
        self.connection.execute(
            "INSERT INTO tenant_memberships(tenant_id, user_id, role, created_at) VALUES (?, ?, 'OWNER', ?)",
            (tenant_cursor.lastrowid, user_id, now),
        )
        self.connection.commit()
        return user_id

    def authenticate(self, email: str, password: str) -> int | None:
        row = self.connection.execute(
            "SELECT id, password_salt, password_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
        if not row or not verify_password(password, row[1], row[2]):
            return None
        user_id = row[0]
        profile = self.connection.execute(
            "SELECT status, payment_status, access_valid_from, access_valid_until FROM user_profiles WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if profile:
            status, payment_status, valid_from, valid_until = profile
            today = datetime.now(timezone.utc).date().isoformat()
            if status != "ACTIVE" or payment_status != "ACTIVE":
                return None
            if valid_from and today < valid_from:
                return None
            if valid_until and today >= valid_until:
                return None
        return user_id

    def create_session(self, user_id: int) -> tuple[str, str]:
        token = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(24)
        expires = datetime.now(timezone.utc) + timedelta(minutes=self.session_minutes)
        self.connection.execute(
            "INSERT INTO sessions VALUES (?, ?, ?, ?)",
            (self._digest(token), user_id, self._digest(csrf), expires.isoformat()),
        )
        self.connection.commit()
        return token, csrf

    def get_session_user(self, token: str, csrf: str | None = None) -> int | None:
        row = self.connection.execute(
            "SELECT user_id, csrf_token_hash, expires_at FROM sessions WHERE token_hash = ?",
            (self._digest(token),),
        ).fetchone()
        if not row or datetime.fromisoformat(row[2]) <= datetime.now(timezone.utc):
            return None
        if csrf is not None and not hmac.compare_digest(row[1], self._digest(csrf)):
            return None
        return row[0]

    def get_csrf_token(self, token: str) -> str | None:
        row = self.connection.execute(
            "SELECT csrf_token_hash FROM sessions WHERE token_hash = ?", (self._digest(token),)
        ).fetchone()
        return None if not row else row[0]

    def rotate_csrf(self, token: str) -> str:
        csrf = secrets.token_urlsafe(24)
        self.connection.execute(
            "UPDATE sessions SET csrf_token_hash = ? WHERE token_hash = ?",
            (self._digest(csrf), self._digest(token)),
        )
        self.connection.commit()
        return csrf

    def set_affiliate_code(self, user_id: int, code: str) -> None:
        self.connection.execute(
            "INSERT INTO affiliate_secrets(user_id, code) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET code = excluded.code",
            (user_id, code.strip()),
        )
        self.connection.commit()

    def update_password(self, user_id: int, new_password: str) -> None:
        salt, digest = hash_password(new_password)
        self.connection.execute(
            "UPDATE users SET password_salt = ?, password_hash = ? WHERE id = ?",
            (salt, digest, user_id),
        )
        self.connection.commit()

    def revoke_session(self, token: str) -> None:
        self.connection.execute("DELETE FROM sessions WHERE token_hash = ?", (self._digest(token),))
        self.connection.commit()

    def get_affiliate_code(self, user_id: int) -> str:
        row = self.connection.execute("SELECT code FROM affiliate_secrets WHERE user_id = ?", (user_id,)).fetchone()
        return row[0] if row else ""

    @staticmethod
    def _digest(value: str) -> str:
        return hashlib.sha256(value.encode()).hexdigest()
