import sqlite3


LATEST_SCHEMA_VERSION = 2


class MigrationError(RuntimeError):
    pass


def migrate(connection: sqlite3.Connection) -> int:
    connection.execute("PRAGMA foreign_keys = ON")
    current_version = connection.execute("PRAGMA user_version").fetchone()[0]
    if current_version > LATEST_SCHEMA_VERSION:
        raise MigrationError(f"Schema incompatível: {current_version}.")
    if current_version == LATEST_SCHEMA_VERSION:
        return current_version

    try:
        connection.execute("BEGIN IMMEDIATE")
        if current_version < 1:
            connection.execute("""
                CREATE TABLE user_profiles (
                    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE RESTRICT,
                    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
                    email_normalized TEXT NOT NULL UNIQUE,
                    cpf_encrypted BLOB NOT NULL,
                    cpf_hash BLOB NOT NULL UNIQUE,
                    account_type TEXT NOT NULL CHECK (account_type IN ('CLIENT', 'ADMINISTRATOR')),
                    status TEXT NOT NULL DEFAULT 'ACTIVE'
                        CHECK (status IN ('ACTIVE', 'SUSPENDED', 'REVOKED')),
                    access_valid_from TEXT NOT NULL,
                    access_valid_until TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    revoked_at TEXT,
                    CHECK (access_valid_until > access_valid_from)
                )
            """)
            connection.execute("""
                CREATE TABLE audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    subject_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    action TEXT NOT NULL CHECK (length(trim(action)) > 0),
                    result TEXT NOT NULL CHECK (result IN ('SUCCESS', 'FAILURE')),
                    occurred_at TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}'
                )
            """)
            connection.execute("CREATE INDEX idx_user_profiles_access ON user_profiles(status, access_valid_from, access_valid_until)")
            connection.execute("CREATE INDEX idx_audit_events_subject ON audit_events(subject_user_id, occurred_at)")
            connection.execute("CREATE INDEX idx_audit_events_actor ON audit_events(actor_user_id, occurred_at)")
            connection.execute("PRAGMA user_version = 1")
        if current_version < 2:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tenants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    slug TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL DEFAULT 'ACTIVE'
                        CHECK (status IN ('ACTIVE', 'SUSPENDED')),
                    created_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tenant_memberships (
                    tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK (role IN ('OWNER', 'ADMINISTRATOR', 'CLIENT')),
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (tenant_id, user_id)
                )
            """)
            connection.execute("CREATE INDEX IF NOT EXISTS idx_tenant_memberships_user ON tenant_memberships(user_id)")
            connection.execute("""
                INSERT INTO tenants(name, slug, created_at)
                SELECT 'Workspace local ' || id, 'local-' || id, CURRENT_TIMESTAMP
                FROM users
                WHERE NOT EXISTS (SELECT 1 FROM tenants WHERE slug = 'local-' || users.id)
            """)
            connection.execute("""
                INSERT OR IGNORE INTO tenant_memberships(tenant_id, user_id, role, created_at)
                SELECT tenants.id, users.id,
                       CASE WHEN user_profiles.account_type = 'ADMINISTRATOR' THEN 'OWNER' ELSE 'CLIENT' END,
                      CURRENT_TIMESTAMP
                FROM users
                JOIN tenants ON tenants.slug = 'local-' || users.id
                LEFT JOIN user_profiles ON user_profiles.user_id = users.id
            """)
            connection.execute("PRAGMA user_version = 2")
        connection.commit()
    except Exception as error:
        connection.rollback()
        raise MigrationError("Migração revertida.") from error
    return LATEST_SCHEMA_VERSION
