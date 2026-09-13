import io
import json
import unittest
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlencode

from bot_ofertas.core.models import GeneratedPublication, PriceComparison, Product
from bot_ofertas.identity import AuthStore
from bot_ofertas.web import WebApp
from bot_ofertas.whatsapp import WhatsAppService


class FakeOfferService:
    def process(self, url, user_id):
        product = Product(
            "mercado_livre", "MLB123", "Produto de teste", "https://example.com/image.jpg",
            58.96, None, True, url, "https://meli.la/teste?ref=ROBSON",
        )
        return type("Result", (), {
            "product": product,
            "price_comparison": PriceComparison(89.90, 34.41),
            "promotion_metrics": type("PromotionMetrics", (), {
                "discount_percentage": 34.41,
                "savings_amount": 30.94,
            })(),
            "publication": GeneratedPublication("Oferta pronta", product.image_url),
        })()


class FakeTelegramPublisher:
    def __init__(self):
        self.calls = []

    def send(self, publication, user_id, chat_id, approved):
        self.calls.append((publication.text, user_id, chat_id, approved))
        return type("TelegramResult", (), {"status": "sent" if approved else "pending_approval"})()


class FakeEvolutionClient:
    def create_instance(self, instance_name):
        return {"qrcode": {"base64": "QR"}}

    def connection_state(self, instance_name):
        return {"instance": {"state": "open"}}

    def qr_code(self, instance_name):
        return {"base64": "QR"}

    def find_groups(self, instance_name):
        return [{"remoteJid": "120363000@g.us", "subject": "Ofertas", "participants": [{}, {}]}]

    def send_text(self, instance_name, group_jid, text):
        return {"key": {"id": "msg-1"}}


class ApiFlowTests(unittest.TestCase):
    def setUp(self):
        self.auth = AuthStore()
        self.auth.create_user("flores@example.com", "senha-segura-123")
        self.app = WebApp(self.auth, offer_service=FakeOfferService())
        self.cookies = {}

    def request(self, path, method="GET", form=None):
        body = urlencode(form or {}).encode()
        captured = {}

        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = headers

        response = self.app({
            "PATH_INFO": path,
            "REQUEST_METHOD": method,
            "HTTP_COOKIE": "; ".join(f"{key}={value}" for key, value in self.cookies.items()),
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }, start_response)
        for key, value in captured["headers"]:
            if key.lower() == "set-cookie":
                cookie = SimpleCookie()
                cookie.load(value)
                for morsel in cookie.values():
                    self.cookies[morsel.key] = morsel.value
        payload = b"".join(response)
        return captured["status"], json.loads(payload) if payload else {}, captured["headers"]

    def test_api_login_and_offer_processing(self):
        status, csrf_payload, _ = self.request("/api/auth/csrf")
        self.assertEqual(status, "200 OK")
        status, session, _ = self.request("/api/login", "POST", {
            "csrf": csrf_payload["csrf"],
            "email": "flores@example.com",
            "password": "senha-segura-123",
        })
        self.assertEqual(status, "200 OK")
        self.assertTrue(session["authenticated"])
        status, payload, _ = self.request("/api/offer", "POST", {
            "csrf": session["csrf"],
            "url": "https://meli.la/1PMC9QE",
        })
        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["product"]["title"], "Produto de teste")
        self.assertEqual(payload["product"]["current_price"], 58.96)
        self.assertEqual(payload["promotion"]["discount_percentage"], 34.41)
        self.assertEqual(payload["promotion"]["savings_amount"], 30.94)
        self.assertIn("Oferta pronta", payload["publication"]["text"])

    def test_api_offer_requires_authentication(self):
        status, payload, _ = self.request("/api/offer", "POST", {"csrf": "invalid", "url": "https://meli.la/teste"})
        self.assertEqual(status, "401 Unauthorized")
        self.assertEqual(payload["error"], "Não autenticado.")

    def test_api_offer_can_queue_telegram_only_after_explicit_approval(self):
        publisher = FakeTelegramPublisher()
        self.app = WebApp(self.auth, offer_service=FakeOfferService(), telegram_publisher=publisher)

        status, csrf_payload, _ = self.request("/api/auth/csrf")
        self.assertEqual(status, "200 OK")
        status, session, _ = self.request("/api/login", "POST", {
            "csrf": csrf_payload["csrf"],
            "email": "flores@example.com",
            "password": "senha-segura-123",
        })
        self.assertEqual(status, "200 OK")

        status, payload, _ = self.request("/api/offer", "POST", {
            "csrf": session["csrf"],
            "url": "https://meli.la/1PMC9QE",
            "approved": "false",
            "chat_id": "@canal",
        })
        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["telegram"]["status"], "pending_approval")
        self.assertEqual(publisher.calls, [])

        status, payload, _ = self.request("/api/offer", "POST", {
            "csrf": session["csrf"],
            "url": "https://meli.la/1PMC9QE",
            "approved": "true",
            "chat_id": "@canal",
        })
        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["telegram"]["status"], "sent")
        self.assertEqual(publisher.calls[0][2], "@canal")
        self.assertTrue(publisher.calls[0][3])

    def test_admin_dashboard_client_form_submits_to_backend(self):
        html = Path("tela Administrativo.html").read_text(encoding="utf-8")
        self.assertIn("/api/admin/create-client", html)
        self.assertIn("fetch('/api/admin/create-client'", html)
        self.assertIn("window.refreshAdminClients", html)

    def test_admin_dashboard_generates_offer_preview_via_api(self):
        html = Path("tela Administrativo.html").read_text(encoding="utf-8")
        self.assertIn('id="offer-generator-form"', html)
        self.assertIn("fetch('/api/offer'", html)
        self.assertIn('id="offer-preview"', html)
        self.assertIn("renderOfferPreview(data)", html)

    def test_whatsapp_groups_and_broadcast_are_scoped_to_authenticated_user(self):
        self.app = WebApp(self.auth, offer_service=FakeOfferService(), whatsapp_service=WhatsAppService(self.auth.connection, FakeEvolutionClient()))
        status, csrf_payload, _ = self.request("/api/auth/csrf")
        status, session, _ = self.request("/api/login", "POST", {
            "csrf": csrf_payload["csrf"], "email": "flores@example.com", "password": "senha-segura-123",
        })
        status, instance, _ = self.request("/api/whatsapp/instance/create", "POST", {"csrf": session["csrf"]})
        self.assertEqual(status, "200 OK")
        self.assertEqual(instance["status"], "CONNECTED")
        status, groups, _ = self.request("/api/whatsapp/groups")
        self.assertEqual(status, "200 OK")
        self.assertEqual(groups["groups"][0]["id"], "120363000@g.us")
        status, queued, _ = self.request("/api/whatsapp/broadcast", "POST", {
            "csrf": session["csrf"], "group_ids": '["120363000@g.us"]', "text": "Oferta pronta",
        })
        self.assertEqual(status, "202 Accepted")
        self.assertEqual(queued["queued_count"], 1)
        self.assertEqual(queued["delay_seconds"], 20)


if __name__ == "__main__":
    unittest.main()
