import sqlite3


LATEST_SCHEMA_VERSION = 7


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
                    payment_status TEXT NOT NULL DEFAULT 'INACTIVE'
                        CHECK (payment_status IN ('ACTIVE', 'INACTIVE')),
                    birth_date TEXT,
                    access_valid_from TEXT NOT NULL,
                    access_valid_until TEXT NOT NULL,
                    must_change_password INTEGER NOT NULL DEFAULT 0,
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
        if current_version < 3:
            cursor = connection.execute("PRAGMA table_info(user_profiles)")
            cols = [row[1] for row in cursor.fetchall()]
            if "payment_status" not in cols:
                connection.execute("ALTER TABLE user_profiles ADD COLUMN payment_status TEXT NOT NULL DEFAULT 'INACTIVE' CHECK (payment_status IN ('ACTIVE', 'INACTIVE'))")
            if "birth_date" not in cols:
                connection.execute("ALTER TABLE user_profiles ADD COLUMN birth_date TEXT")
            connection.execute("UPDATE user_profiles SET payment_status = 'ACTIVE' WHERE account_type = 'ADMINISTRATOR'")
            connection.execute("PRAGMA user_version = 3")
        if current_version < 4:
            cursor = connection.execute("PRAGMA table_info(user_profiles)")
            cols = [row[1] for row in cursor.fetchall()]
            if "must_change_password" not in cols:
                connection.execute("ALTER TABLE user_profiles ADD COLUMN must_change_password INTEGER NOT NULL DEFAULT 0")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS operational_costs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    amount_brl REAL NOT NULL CHECK (amount_brl >= 0),
                    reference_month TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS client_payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    amount_brl REAL NOT NULL CHECK (amount_brl >= 0),
                    payment_date TEXT NOT NULL,
                    period_reference TEXT NOT NULL,
                    notes TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            connection.execute("PRAGMA user_version = 4")
        if current_version < 5:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS platform_health (
                    platform TEXT PRIMARY KEY,
                    status TEXT NOT NULL CHECK (status IN ('ONLINE', 'OFFLINE')),
                    last_checked_at TEXT NOT NULL,
                    last_error TEXT
                )
            """)
            connection.execute("PRAGMA user_version = 5")
        if current_version < 6:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS technical_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    event_type TEXT NOT NULL CHECK (event_type IN ('FAILURE', 'RECOVERY')),
                    message TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                )
            """)
            connection.execute("CREATE INDEX IF NOT EXISTS idx_technical_events_occurred ON technical_events(occurred_at DESC)")
            connection.execute("PRAGMA user_version = 6")
        if current_version < 7:
            connection.executescript("""
                CREATE TABLE whatsapp_instances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
                    instance_name TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL DEFAULT 'DISCONNECTED'
                        CHECK (status IN ('CONNECTING', 'CONNECTED', 'DISCONNECTED', 'ERROR')),
                    qr_code_base64 TEXT,
                    last_error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE whatsapp_groups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    group_jid TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    participant_count INTEGER,
                    synced_at TEXT NOT NULL,
                    UNIQUE(user_id, group_jid)
                );
                CREATE TABLE whatsapp_send_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    instance_id INTEGER NOT NULL REFERENCES whatsapp_instances(id) ON DELETE CASCADE,
                    group_jid TEXT NOT NULL,
                    message_text TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'QUEUED'
                        CHECK (status IN ('QUEUED', 'PROCESSING', 'SENT', 'FAILED')),
                    scheduled_at TEXT NOT NULL,
                    started_at TEXT,
                    sent_at TEXT,
                    provider_message_id TEXT,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX idx_whatsapp_send_jobs_ready
                    ON whatsapp_send_jobs(status, scheduled_at);
                CREATE TABLE whatsapp_instance_locks (
                    instance_id INTEGER PRIMARY KEY REFERENCES whatsapp_instances(id) ON DELETE CASCADE,
                    next_send_at TEXT NOT NULL
                );
                CREATE TABLE whatsapp_audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    instance_id INTEGER REFERENCES whatsapp_instances(id) ON DELETE SET NULL,
                    job_id INTEGER REFERENCES whatsapp_send_jobs(id) ON DELETE SET NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
            """)
            connection.execute("PRAGMA user_version = 7")
        connection.commit()
    except Exception as error:
        connection.rollback()
        raise MigrationError("Migração revertida.") from error
    return LATEST_SCHEMA_VERSION
