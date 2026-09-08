from dataclasses import dataclass

from bot_ofertas.core.models import GeneratedPublication
from .client import TelegramError


@dataclass(frozen=True)
class TelegramDelivery:
    status: str
    message_id: int | None = None


class ApprovedTelegramPublisher:
    def __init__(self, client, delivery_store):
        self.client = client
        self.delivery_store = delivery_store

    def send(self, publication: GeneratedPublication, user_id: str, chat_id: str, approved: bool) -> TelegramDelivery:
        if not approved:
            self.delivery_store.record_telegram_delivery(
                user_id=user_id, chat_id=chat_id, status="pending_approval", message_id=None, error=""
            )
            return TelegramDelivery("pending_approval")
        try:
            result = self.client.send_photo(chat_id, publication.image_url, publication.text)
            message_id = result.get("result", {}).get("message_id")
            self.delivery_store.record_telegram_delivery(
                user_id=user_id, chat_id=chat_id, status="sent", message_id=message_id, error=""
            )
            return TelegramDelivery("sent", message_id)
        except TelegramError as error:
            safe_error = str(error).replace("token=", "token=[redacted]").replace("secret", "[redacted]")
            self.delivery_store.record_telegram_delivery(
                user_id=user_id, chat_id=chat_id, status="failed", message_id=None, error=safe_error
            )
            return TelegramDelivery("failed")
