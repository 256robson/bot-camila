"""Small, version-pinned boundary around the Evolution API v2 HTTP contract."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class EvolutionApiError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class EvolutionClient:
    def __init__(self, base_url, api_key, timeout=15):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def create_instance(self, instance_name):
        return self._request("POST", "/instance/create", {
            "instanceName": instance_name,
            "qrcode": True,
            "integration": "WHATSAPP-BAILEYS",
            "groups_ignore": False,
            "always_online": False,
        })

    def connection_state(self, instance_name):
        return self._request("GET", f"/instance/connectionState/{instance_name}")

    def qr_code(self, instance_name):
        return self._request("GET", f"/instance/connect/{instance_name}")

    def find_groups(self, instance_name):
        # Evolution v2 returns all chats here; retain only WhatsApp group JIDs.
        result = self._request("POST", f"/chat/findChats/{instance_name}", {})
        chats = result.get("chats", []) if isinstance(result, dict) else result if isinstance(result, list) else []
        return [chat for chat in chats if str(chat.get("remoteJid", chat.get("id", ""))).endswith("@g.us")]

    def send_text(self, instance_name, group_jid, text):
        return self._request("POST", f"/message/sendText/{instance_name}", {
            "number": group_jid,
            "textMessage": {"text": text},
        })

    def _request(self, method, path, payload=None):
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=body,
            method=method,
            headers={"apikey": self.api_key, "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise EvolutionApiError(detail or "Evolution API recusou a requisição.", error.code) from error
        except URLError as error:
            raise EvolutionApiError("Evolution API indisponível.") from error
