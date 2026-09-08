import re
import sqlite3
from datetime import date, datetime, timezone

from .cpf import normalize_cpf
from .cpf_crypto import CpfProtector
from .security import AuthStore, hash_password


class RegistrationError(ValueError):
    pass


class AdminRegistrationService:
    def __init__(self, auth_store: AuthStore, cpf_protector: CpfProtector):
        self.auth = auth_store
        self.cpf_protector = cpf_protector

    def create_first_administrator(
        self, full_name: str, cpf: str, email: str, password: str,
        access_valid_from: str, access_valid_until: str,
    ) -> int:
        if self.auth.connection.execute("SELECT 1 FROM user_profiles LIMIT 1").fetchone():
            raise RegistrationError("O administrador inicial já foi criado.")
        return self._register(
            actor_user_id=None, full_name=full_name, cpf=cpf, email=email,
            password=password, account_type="ADMINISTRATOR",
            access_valid_from=access_valid_from, access_valid_until=access_valid_until,
        )

    def register(
        self, actor_user_id: int, full_name: str, cpf: str, email: str, password: str,
        account_type: str, access_valid_from: str, access_valid_until: str,
    ) -> int:
        if not self._is_active_administrator(actor_user_id):
            raise RegistrationError("Somente um Administrador ativo pode cadastrar usuários.")
        if account_type not in {"CLIENT", "ADMINISTRATOR"}:
            raise RegistrationError("Perfil inválido.")
        return self._register(
            actor_user_id=actor_user_id, full_name=full_name, cpf=cpf, email=email,
            password=password, account_type=account_type,
            access_valid_from=access_valid_from, access_valid_until=access_valid_until,
        )

    def _register(self, actor_user_id, full_name, cpf, email, password, account_type, access_valid_from, access_valid_until):
        full_name = full_name.strip()
        email = email.strip().lower()
        normalized_cpf = normalize_cpf(cpf)
        self._validate_fields(full_name, email, password, access_valid_from, access_valid_until)
        cpf_hash = self.cpf_protector.index(normalized_cpf)
        cpf_encrypted = self.cpf_protector.encrypt(normalized_cpf)
        password_salt, password_hash = hash_password(password)
        now = datetime.now(timezone.utc).isoformat()
        connection = self.auth.connection
        try:
            connection.execute("BEGIN IMMEDIATE")
            cursor = connection.execute(
                "INSERT INTO users(email, password_salt, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (email, password_salt, password_hash, now),
            )
            user_id = cursor.lastrowid
            connection.execute(
                """INSERT INTO user_profiles
                (user_id, full_name, email_normalized, cpf_encrypted, cpf_hash, account_type,
                 status, access_valid_from, access_valid_until, created_at, updated_at, revoked_at)
                VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?, ?, NULL)""",
                (user_id, full_name, email, cpf_encrypted, cpf_hash, account_type,
                 access_valid_from, access_valid_until, now, now),
            )
            connection.execute("INSERT INTO affiliate_secrets(user_id, code) VALUES (?, '')", (user_id,))
            tenant_row = connection.execute(
                "SELECT tenant_id FROM tenant_memberships WHERE user_id = ? LIMIT 1",
                (actor_user_id,),
            ).fetchone() if actor_user_id else None
            if tenant_row:
                tenant_id = tenant_row[0]
                role = "ADMINISTRATOR" if account_type == "ADMINISTRATOR" else "CLIENT"
            else:
                tenant_cursor = connection.execute(
                    "INSERT INTO tenants(name, slug, created_at) VALUES (?, ?, ?)",
                    (full_name, f"tenant-{user_id}", now),
                )
                tenant_id = tenant_cursor.lastrowid
                role = "OWNER"
            connection.execute(
                "INSERT INTO tenant_memberships(tenant_id, user_id, role, created_at) VALUES (?, ?, ?, ?)",
                (tenant_id, user_id, role, now),
            )
            connection.execute(
                "INSERT INTO audit_events(actor_user_id, subject_user_id, action, result, occurred_at, metadata_json) VALUES (?, ?, 'USER_CREATED', 'SUCCESS', ?, ?)",
                (actor_user_id, user_id, now, '{"profile":"' + account_type + '"}'),
            )
            connection.commit()
            return user_id
        except sqlite3.IntegrityError as error:
            connection.rollback()
            raise RegistrationError("E-mail ou CPF já cadastrado.") from error
        except Exception:
            connection.rollback()
            raise

    def _is_active_administrator(self, user_id: int) -> bool:
        today = date.today().isoformat()
        return self.auth.connection.execute(
            """SELECT 1 FROM user_profiles
            WHERE user_id = ? AND account_type = 'ADMINISTRATOR' AND status = 'ACTIVE'
            AND access_valid_from <= ? AND ? < access_valid_until""",
            (user_id, today, today),
        ).fetchone() is not None

    @staticmethod
    def _validate_fields(full_name, email, password, valid_from, valid_until):
        if not full_name or len(full_name) > 160:
            raise RegistrationError("Nome obrigatório e limitado a 160 caracteres.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
            raise RegistrationError("E-mail inválido.")
        if len(password) < 12 or len(password) > 256:
            raise RegistrationError("A senha deve ter entre 12 e 256 caracteres.")
        try:
            start = date.fromisoformat(valid_from)
            end = date.fromisoformat(valid_until)
        except (TypeError, ValueError) as error:
            raise RegistrationError("Datas inválidas; use AAAA-MM-DD.") from error
        if end <= start:
            raise RegistrationError("A data final deve ser posterior à inicial.")
