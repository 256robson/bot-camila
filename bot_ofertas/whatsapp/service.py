import json
import logging
import sqlite3
import time
from datetime import datetime, timedelta, timezone

from .evolution import EvolutionApiError

logger = logging.getLogger("bot_ofertas.whatsapp")


def _now():
    return datetime.now(timezone.utc)


class WhatsAppService:
    def __init__(self, connection, evolution_client):
        self.connection = connection
        self.evolution = evolution_client

    def create_or_get_instance(self, user_id):
        row = self.connection.execute(
            "SELECT id, instance_name, status, qr_code_base64 FROM whatsapp_instances WHERE user_id = ?", (user_id,)
        ).fetchone()
        if not row:
            instance_name = f"kopi-{user_id}-{_now().strftime('%Y%m%d%H%M%S')}"
            try:
                result = self.evolution.create_instance(instance_name)
                qr = self._qr_from(result)
            except EvolutionApiError as error:
                self._audit(user_id, None, None, "INSTANCE_CREATE_FAILED", {"error": str(error)})
                self.connection.commit()
                raise
            timestamp = _now().isoformat()
            self.connection.execute(
                """INSERT INTO whatsapp_instances(user_id, instance_name, status, qr_code_base64, created_at, updated_at)
                   VALUES (?, ?, 'CONNECTING', ?, ?, ?)""",
                (user_id, instance_name, qr, timestamp, timestamp),
            )
            row = self.connection.execute(
                "SELECT id, instance_name, status, qr_code_base64 FROM whatsapp_instances WHERE user_id = ?", (user_id,)
            ).fetchone()
        return self._refresh_connection(user_id, row)

    def qr_status(self, user_id):
        row = self.connection.execute(
            "SELECT id, instance_name, status, qr_code_base64 FROM whatsapp_instances WHERE user_id = ?", (user_id,)
        ).fetchone()
        if not row:
            return {"status": "DISCONNECTED", "qr_code_base64": None}
        return self._refresh_connection(user_id, row)

    def groups(self, user_id):
        instance = self._connected_instance(user_id)
        groups = self.evolution.find_groups(instance[1])
        timestamp = _now().isoformat()
        for group in groups:
            jid = group.get("remoteJid", group.get("id"))
            subject = group.get("subject", group.get("name", "Grupo sem nome"))
            participants = len(group.get("participants", [])) if isinstance(group.get("participants"), list) else None
            self.connection.execute(
                """INSERT INTO whatsapp_groups(user_id, group_jid, subject, participant_count, synced_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(user_id, group_jid) DO UPDATE SET
                       subject = excluded.subject, participant_count = excluded.participant_count, synced_at = excluded.synced_at""",
                (user_id, jid, subject, participants, timestamp),
            )
        self.connection.commit()
        return [{"id": item[0], "name": item[1], "participants": item[2]} for item in self.connection.execute(
            "SELECT group_jid, subject, participant_count FROM whatsapp_groups WHERE user_id = ? ORDER BY subject", (user_id,)
        ).fetchall()]

    def enqueue_broadcast(self, user_id, group_ids, text):
        if not text.strip() or len(text) > 4096:
            raise ValueError("A oferta deve conter entre 1 e 4096 caracteres.")
        instance = self._connected_instance(user_id)
        selected = set(group_ids)
        allowed = {row[0] for row in self.connection.execute(
            "SELECT group_jid FROM whatsapp_groups WHERE user_id = ?", (user_id,)
        ).fetchall()}
        if not selected or not selected.issubset(allowed):
            raise ValueError("Selecione apenas grupos sincronizados da sua conta.")
        timestamp = _now().isoformat()
        for group_jid in selected:
            self.connection.execute(
                """INSERT INTO whatsapp_send_jobs(user_id, instance_id, group_jid, message_text, scheduled_at, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, instance[0], group_jid, text.strip(), timestamp, timestamp),
            )
        self._audit(user_id, instance[0], None, "BROADCAST_QUEUED", {"groups": len(selected)})
        self.connection.commit()
        return {
            "queued_count": len(selected),
            "status": "QUEUED",
            "delay_seconds": WhatsAppQueueWorker.delay_seconds,
            "message": f"Fila de disparo iniciada para {len(selected)} grupos.",
        }

    def _refresh_connection(self, user_id, row):
        instance_id, instance_name, _, cached_qr = row
        state = self.evolution.connection_state(instance_name)
        connected = str(state.get("instance", {}).get("state", state.get("state", ""))).lower() == "open"
        if connected:
            status, qr = "CONNECTED", None
        else:
            qr = self._qr_from(self.evolution.qr_code(instance_name)) or cached_qr
            status = "CONNECTING"
        self.connection.execute(
            "UPDATE whatsapp_instances SET status = ?, qr_code_base64 = ?, updated_at = ? WHERE id = ?",
            (status, qr, _now().isoformat(), instance_id),
        )
        self.connection.commit()
        return {"instance_id": instance_id, "instance_name": instance_name, "status": status, "qr_code_base64": qr}

    def _connected_instance(self, user_id):
        row = self.connection.execute(
            "SELECT id, instance_name FROM whatsapp_instances WHERE user_id = ? AND status = 'CONNECTED'", (user_id,)
        ).fetchone()
        if not row:
            raise ConnectionError("WhatsApp não está conectado. Escaneie o QR Code e tente novamente.")
        return row

    @staticmethod
    def _qr_from(payload):
        qr = payload.get("qrcode", payload.get("base64", payload.get("code"))) if isinstance(payload, dict) else None
        if isinstance(qr, dict):
            qr = qr.get("base64") or qr.get("code")
        return qr

    def _audit(self, user_id, instance_id, job_id, event_type, payload):
        self.connection.execute(
            "INSERT INTO whatsapp_audit_logs(user_id, instance_id, job_id, event_type, payload_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, instance_id, job_id, event_type, json.dumps(payload), _now().isoformat()),
        )


class WhatsAppQueueWorker:
    """One worker per deployment; serial execution plus database reservation enforces 20 seconds."""
    delay_seconds = 20

    def __init__(self, database_path, evolution_client):
        self.database_path = database_path
        self.evolution = evolution_client

    def run_forever(self, poll_seconds=1):
        while True:
            if not self.run_once():
                time.sleep(poll_seconds)

    def run_once(self):
        connection = sqlite3.connect(self.database_path)
        try:
            job = self._claim(connection)
            if not job:
                return False
            job_id, user_id, instance_id, name, group_jid, text = job
            try:
                result = self.evolution.send_text(name, group_jid, text)
                message_id = result.get("key", {}).get("id") if isinstance(result, dict) else None
                connection.execute("UPDATE whatsapp_send_jobs SET status = 'SENT', sent_at = ?, provider_message_id = ? WHERE id = ?", (_now().isoformat(), message_id, job_id))
                self._audit(connection, user_id, instance_id, job_id, "MESSAGE_SENT", {"group_jid": group_jid})
                connection.commit()
            except EvolutionApiError as error:
                connection.execute("UPDATE whatsapp_send_jobs SET status = 'FAILED', last_error = ? WHERE id = ?", (str(error), job_id))
                self._audit(connection, user_id, instance_id, job_id, "MESSAGE_FAILED", {"error": str(error)})
                connection.commit()
            return True
        finally:
            connection.close()

    def _claim(self, connection):
        connection.execute("BEGIN IMMEDIATE")
        now = _now()
        row = connection.execute(
            """SELECT j.id, j.user_id, j.instance_id, i.instance_name, j.group_jid, j.message_text
               FROM whatsapp_send_jobs j JOIN whatsapp_instances i ON i.id = j.instance_id
               LEFT JOIN whatsapp_instance_locks l ON l.instance_id = i.id
               WHERE j.status = 'QUEUED' AND j.scheduled_at <= ? AND i.status = 'CONNECTED'
                 AND (l.next_send_at IS NULL OR l.next_send_at <= ?)
               ORDER BY j.scheduled_at, j.id LIMIT 1""", (now.isoformat(), now.isoformat())
        ).fetchone()
        if not row:
            connection.commit()
            return None
        connection.execute("UPDATE whatsapp_send_jobs SET status = 'PROCESSING', started_at = ?, attempts = attempts + 1 WHERE id = ?", (now.isoformat(), row[0]))
        connection.execute(
            "INSERT INTO whatsapp_instance_locks(instance_id, next_send_at) VALUES (?, ?) ON CONFLICT(instance_id) DO UPDATE SET next_send_at = excluded.next_send_at",
            (row[2], (now + timedelta(seconds=self.delay_seconds)).isoformat()),
        )
        connection.commit()
        return row

    @staticmethod
    def _audit(connection, user_id, instance_id, job_id, event_type, payload):
        connection.execute("INSERT INTO whatsapp_audit_logs(user_id, instance_id, job_id, event_type, payload_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, instance_id, job_id, event_type, json.dumps(payload), _now().isoformat()))
