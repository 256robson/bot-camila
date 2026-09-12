import sqlite3
import unittest

from bot_ofertas.identity import AuthStore
from bot_ofertas.storage.migrations import LATEST_SCHEMA_VERSION, migrate


class MigrationTests(unittest.TestCase):
    def test_auth_store_applies_schema_automatically(self):
        auth = AuthStore()
        self.assertEqual(auth.connection.execute("PRAGMA user_version").fetchone()[0], LATEST_SCHEMA_VERSION)
        self.assertEqual(auth.connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_migration_preserves_legacy_tables_and_is_idempotent(self):
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, password_salt TEXT NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL)")
        connection.execute("INSERT INTO users VALUES (1, 'legacy@example.com', 'salt', 'hash', '2026-09-04T00:00:00+00:00')")
        connection.commit()

        self.assertEqual(migrate(connection), LATEST_SCHEMA_VERSION)
        self.assertEqual(migrate(connection), LATEST_SCHEMA_VERSION)
        self.assertEqual(connection.execute("SELECT email FROM users WHERE id = 1").fetchone()[0], "legacy@example.com")
        self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], LATEST_SCHEMA_VERSION)
        self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_constraints_reject_invalid_profile_and_duplicate_cpf(self):
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        migrate(connection)
        profile = (1, "Pessoa Teste", "pessoa@example.com", b"encrypted", b"cpf-hash", "CLIENT", "ACTIVE", "ACTIVE", "1990-01-01", "2026-09-04T00:00:00+00:00", "2026-10-04T00:00:00+00:00", 0, "2026-09-04T00:00:00+00:00", "2026-09-04T00:00:00+00:00", None)
        connection.execute("INSERT INTO users VALUES (1)")
        connection.execute("INSERT INTO user_profiles VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", profile)
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO user_profiles VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (2, "Outra Pessoa", "outra@example.com", b"encrypted", b"cpf-hash", "CLIENT", "ACTIVE", "ACTIVE", "1990-01-01", "2026-09-04T00:00:00+00:00", "2026-10-04T00:00:00+00:00", 0, "2026-09-04T00:00:00+00:00", "2026-09-04T00:00:00+00:00", None))

    def test_foreign_key_rejects_unknown_user(self):
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        migrate(connection)
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO user_profiles VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (9, "Pessoa", "pessoa@example.com", b"encrypted", b"hash", "CLIENT", "ACTIVE", "ACTIVE", "1990-01-01", "2026-09-04T00:00:00+00:00", "2026-10-04T00:00:00+00:00", 0, "2026-09-04T00:00:00+00:00", "2026-09-04T00:00:00+00:00", None))


if __name__ == "__main__":
    unittest.main()
