import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class TelegramError(RuntimeError):
    pass


class TelegramClient:
    def __init__(self, token: str, opener=urlopen):
        if not token:
            raise ValueError("Token do Telegram não configurado.")
        self.token = token
        self.opener = opener

    def send_photo(self, chat_id: str, image_url: str, caption: str):
        payload = urlencode({"chat_id": chat_id, "photo": image_url, "caption": caption}).encode()
        request = Request(
            f"https://api.telegram.org/bot{self.token}/sendPhoto",
            data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with self.opener(request, timeout=15) as response:
            body = json.loads(response.read().decode("utf-8"))
        if not body.get("ok"):
            raise TelegramError(body.get("description", "Falha no Telegram"))
        return body
