import io
import json
import unittest
from http.cookies import SimpleCookie
from urllib.parse import urlencode

from bot_ofertas.core.models import GeneratedPublication, PriceComparison, Product
from bot_ofertas.identity import AuthStore
from bot_ofertas.web import WebApp


class FakeOfferService:
    def process(self, url, user_id):
        product = Product(
            "mercado_livre", "MLB123", "Produto de teste", "https://example.com/image.jpg",
            58.96, None, True, url, "https://meli.la/teste?ref=ROBSON",
        )
        return type("Result", (), {
            "product": product,
            "price_comparison": PriceComparison(89.90, 34.41),
            "publication": GeneratedPublication("Oferta pronta", product.image_url),
        })()


class FakeTelegramPublisher:
    def __init__(self):
        self.calls = []

    def send(self, publication, user_id, chat_id, approved):
        self.calls.append((publication.text, user_id, chat_id, approved))
        return type("TelegramResult", (), {"status": "sent" if approved else "pending_approval"})()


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


if __name__ == "__main__":
    unittest.main()
