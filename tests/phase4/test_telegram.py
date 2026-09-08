import unittest

from bot_ofertas.core.models import GeneratedPublication
from bot_ofertas.publishers.telegram import ApprovedTelegramPublisher, TelegramError


class FakeClient:
    def __init__(self, result=None, error=None):
        self.result = result or {"ok": True, "result": {"message_id": 42}}
        self.error = error
        self.calls = []

    def send_photo(self, chat_id, image_url, caption):
        self.calls.append((chat_id, image_url, caption))
        if self.error:
            raise self.error
        return self.result


class FakeDeliveryStore:
    def __init__(self):
        self.records = []

    def record_telegram_delivery(self, **record):
        self.records.append(record)


class Phase4Tests(unittest.TestCase):
    def publication(self):
        return GeneratedPublication("Oferta pronta", "https://example.com/image.jpg")

    def test_does_not_send_without_explicit_approval(self):
        client, store = FakeClient(), FakeDeliveryStore()
        publisher = ApprovedTelegramPublisher(client, store)
        result = publisher.send(self.publication(), "user-1", "@canal", approved=False)
        self.assertEqual(result.status, "pending_approval")
        self.assertEqual(client.calls, [])
        self.assertEqual(store.records[0]["status"], "pending_approval")

    def test_sends_image_and_caption_after_approval(self):
        client, store = FakeClient(), FakeDeliveryStore()
        publisher = ApprovedTelegramPublisher(client, store)
        result = publisher.send(self.publication(), "user-1", "@canal", approved=True)
        self.assertEqual(result.status, "sent")
        self.assertEqual(client.calls, [("@canal", "https://example.com/image.jpg", "Oferta pronta")])
        self.assertEqual(store.records[0]["message_id"], 42)

    def test_records_sanitized_failure(self):
        client, store = FakeClient(error=TelegramError("token=secret falhou")), FakeDeliveryStore()
        publisher = ApprovedTelegramPublisher(client, store)
        result = publisher.send(self.publication(), "user-1", "@canal", approved=True)
        self.assertEqual(result.status, "failed")
        self.assertNotIn("secret", store.records[0]["error"])


if __name__ == "__main__":
    unittest.main()
