import io
import json
import unittest
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from urllib.parse import urlencode

from bot_ofertas.core.models import OfferStatus
from bot_ofertas.core.service import OfferProcessingError, OfferService
from bot_ofertas.identity import AdminRegistrationService, AuthStore, CpfProtector
from bot_ofertas.marketplaces.mercado_livre.affiliate import AffiliateConfig, ConfiguredAffiliate
from bot_ofertas.marketplaces.mercado_livre.extractor import MercadoLivreExtractor
from bot_ofertas.publishers.manual import ManualPublisher
from bot_ofertas.storage import SQLiteOfferStorage
from bot_ofertas.web import WebApp


SOCIAL_URL = "https://www.mercadolivre.com.br/social/256robson?matt_word=256robson&matt_tool=22459912&ref=SIGNEDTOKEN123"
SOCIAL_HTML = """<!DOCTYPE html><html><head>
<meta property="og:title" content="Biquini Cortininha Suplex - R$ 35,90"/>
<meta property="og:image" content="https://http2.mlstatic.com/D_NQ_NP_810253-MLB122216279789_112026-P.webp"/>
</head><body><script>window.__DATA__ = {"items":[{"id":"card-featured","type":"recommendations","recommendation_data":{"recommendation_info":{"polycards":[{"metadata":{"id":"MLB5310176910","url":"produto.mercadolivre.com.br/MLB-5310176910-biquini-_JM","signal":{"prc":35.9}},"pictures":{"pictures":[{"id":"810253-MLB122216279789_112026"}]},"components":[{"type":"title","title":{"text":"Biquini Cortininha Suplex"}},{"type":"price","price":{"previous_price":{"value":48.98},"current_price":{"value":35.9}}}]}]}}}]};</script></body></html>"""


class SocialResolver:
    def resolve(self, url):
        if "meli.la/social" in url:
            return SOCIAL_URL
        return "https://www.mercadolivre.com.br/ofertas/sem-produto"


class RegressionsTests(unittest.TestCase):
    def test_extracts_social_featured_product_with_high_res_image_and_original_price(self):
        product = MercadoLivreExtractor().extract(SOCIAL_URL, SOCIAL_HTML)
        self.assertEqual(product.product_id, "5310176910")
        self.assertEqual(product.title, "Biquini Cortininha Suplex")
        self.assertEqual(product.current_price, 35.9)
        self.assertEqual(product.original_price, 48.98)
        self.assertEqual(
            product.image_url,
            "https://http2.mlstatic.com/D_NQ_NP_810253-MLB122216279789_112026-O.webp",
        )
        self.assertTrue(product.source_url.startswith("https://produto.mercadolivre.com.br/MLB-5310176910"))

    def test_service_preserves_meli_la_link_for_social_showcase(self):
        storage = SQLiteOfferStorage()
        service = OfferService(
            SocialResolver(),
            lambda _url: SOCIAL_HTML,
            MercadoLivreExtractor(),
            ConfiguredAffiliate(AffiliateConfig("ref", "")),
            storage,
            ManualPublisher(),
        )
        result = service.process("https://meli.la/social", "user-1")
        self.assertEqual(result.product.affiliate_url, "https://meli.la/social")
        self.assertEqual(result.promotion_metrics.savings_amount, 13.08)
        self.assertIn("https://meli.la/social", result.publication.text)
        self.assertEqual(result.publication.image_url, result.product.image_url)

    def test_social_page_without_featured_card_is_rejected(self):
        service = OfferService(
            SocialResolver(),
            lambda _url: "<html><head><title>Ofertas</title></head><body></body></html>",
            MercadoLivreExtractor(),
            ConfiguredAffiliate(AffiliateConfig("ref", "TAG")),
            SQLiteOfferStorage(),
            ManualPublisher(),
        )
        with self.assertRaises(OfferProcessingError) as ctx:
            service.process("https://meli.la/home", "user-1")
        self.assertEqual(ctx.exception.status, OfferStatus.NON_PRODUCT)

    def test_expired_profile_cannot_authenticate(self):
        auth = AuthStore()
        protector = CpfProtector(bytes.fromhex("00" * 32), bytes.fromhex("11" * 32))
        reg = AdminRegistrationService(auth, protector)
        today = datetime.now(timezone.utc).date()
        reg.create_first_administrator(
            full_name="Admin Teste",
            cpf="52998224725",
            email="admin@kopi.test",
            password="StrongPassword!1",
            access_valid_from=(today - timedelta(days=30)).isoformat(),
            access_valid_until=(today - timedelta(days=1)).isoformat(),
            payment_status="ACTIVE",
        )
        self.assertIsNone(auth.authenticate("admin@kopi.test", "StrongPassword!1"))

    def test_api_logout_and_whatsapp_broadcast_unconfigured_status(self):
        auth = AuthStore()
        user_id = auth.create_user("user@kopi.test", "StrongPassword!1")
        token, csrf = auth.create_session(user_id)
        app = WebApp(auth)

        def call(path, method="POST", form=None):
            body = urlencode(form or {}).encode()
            captured = {}

            def start_response(status, headers):
                captured["status"] = status
                captured["headers"] = headers

            raw = b"".join(app({
                "PATH_INFO": path,
                "REQUEST_METHOD": method,
                "HTTP_COOKIE": f"session={token}; csrf={csrf}",
                "CONTENT_LENGTH": str(len(body)),
                "wsgi.input": io.BytesIO(body),
            }, start_response))
            return captured["status"], json.loads(raw.decode("utf-8"))

        status, payload = call("/api/whatsapp/broadcast", form={
            "csrf": csrf,
            "group_ids": json.dumps(["120363000000@g.us"]),
            "text": "Oferta teste",
        })
        self.assertEqual(status, "503 Service Unavailable")
        self.assertIn("WhatsApp", payload["error"])

        status, payload = call("/api/logout")
        self.assertEqual(status, "200 OK")
        self.assertEqual(payload, {"authenticated": False})
        self.assertIsNone(auth.get_session_user(token))


if __name__ == "__main__":
    unittest.main()
