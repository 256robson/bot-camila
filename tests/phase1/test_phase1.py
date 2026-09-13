import unittest
from urllib.parse import parse_qs, urlsplit

from bot_ofertas.core.models import OfferStatus
from bot_ofertas.core.service import OfferProcessingError, OfferService
from bot_ofertas.marketplaces.mercado_livre.affiliate import AffiliateConfig, ConfiguredAffiliate
from bot_ofertas.marketplaces.mercado_livre.extractor import MercadoLivreExtractor
from bot_ofertas.publishers.gemini import GeminiPublisher
from bot_ofertas.publishers.manual import ManualPublisher
from bot_ofertas.storage import SQLiteOfferStorage


PRODUCT_URL = "https://www.mercadolivre.com.br/kit-exemplo/p/MLB123456"
PRODUCT_HTML = """<html><head>
<meta property="og:title" content="Kit Exemplo 30 Pecas">
<meta property="og:image" content="https://http2.mlstatic.com/image.jpg">
<script type="application/ld+json">{"@type":"Product","name":"Kit Exemplo 30 Pecas","offers":{"price":"37.00","availability":"https://schema.org/InStock"}}</script>
</head></html>"""


class StubResolver:
    def resolve(self, url):
        if "colecao" in url:
            return "https://www.mercadolivre.com.br/ofertas/colecao"
        return PRODUCT_URL


class Phase1Tests(unittest.TestCase):
    def service(self, html=PRODUCT_HTML):
        storage = SQLiteOfferStorage()
        service = OfferService(
            StubResolver(), lambda url: html, MercadoLivreExtractor(),
            ConfiguredAffiliate(AffiliateConfig("ref", "ROBSON")), storage, ManualPublisher(),
        )
        return service, storage

    def test_processes_product_saves_capture_and_generates_publication(self):
        service, storage = self.service()
        result = service.process("https://meli.la/abc", "user-1")
        self.assertEqual(result.product.title, "Kit Exemplo 30 Pecas")
        self.assertEqual(parse_qs(urlsplit(result.product.affiliate_url).query)["ref"], ["ROBSON"])
        self.assertIn("Por apenas: R$ 37,00", result.publication.text)
        self.assertEqual(storage.count_captures(), 1)

    def test_rejects_non_product_link(self):
        service, _ = self.service()
        with self.assertRaises(OfferProcessingError) as error:
            service.process("https://meli.la/colecao", "user-1")
        self.assertEqual(error.exception.status, OfferStatus.NON_PRODUCT)

    def test_rejects_out_of_stock_before_persisting(self):
        html = PRODUCT_HTML.replace("InStock", "OutOfStock")
        service, storage = self.service(html)
        with self.assertRaises(OfferProcessingError) as error:
            service.process(PRODUCT_URL, "user-1")
        self.assertEqual(error.exception.status, OfferStatus.OUT_OF_STOCK)
        self.assertEqual(storage.count_captures(), 0)

    def test_affiliate_parameter_is_replaced_without_duplication(self):
        affiliate = ConfiguredAffiliate(AffiliateConfig("ref", "novo"))
        result = affiliate.apply(PRODUCT_URL + "?ref=antigo&x=1")
        self.assertEqual(parse_qs(urlsplit(result).query), {"x": ["1"], "ref": ["novo"]})

    def test_gemini_hook_preserves_deterministic_offer_data(self):
        class Response:
            def read(self):
                return b'{"candidates":[{"content":{"parts":[{"text":"Deixe sua rotina mais pratica"}]}}]}'

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return None

        publisher = GeminiPublisher("test-key", opener=lambda *_args, **_kwargs: Response())
        product = MercadoLivreExtractor().extract(PRODUCT_URL, PRODUCT_HTML)
        product = type(product)(**{**product.__dict__, "affiliate_url": "https://meli.la/oferta?ref=ROBSON"})
        publication = publisher.publish(product)

        self.assertIn("✨ Deixe sua rotina mais pratica ✨", publication.text)
        self.assertIn("Por apenas: R$ 37,00", publication.text)
        self.assertIn("https://meli.la/oferta?ref=ROBSON", publication.text)

    def test_rejects_inactive_payment_user(self):
        storage = SQLiteOfferStorage()
        active_users = {"user-1": True, "user-2": False}
        service = OfferService(
            StubResolver(), lambda url: PRODUCT_HTML, MercadoLivreExtractor(),
            ConfiguredAffiliate(AffiliateConfig("ref", "ROBSON")), storage, ManualPublisher(),
            payment_checker=lambda uid: active_users.get(uid, False),
        )
        # Active user succeeds
        res = service.process("https://meli.la/abc", "user-1")
        self.assertIsNotNone(res)

        # Inactive user raises OfferProcessingError
        with self.assertRaises(OfferProcessingError) as error:
            service.process("https://meli.la/abc", "user-2")
        self.assertEqual(error.exception.status, OfferStatus.INVALID)
        self.assertIn("Status de pagamento inativo", str(error.exception))


if __name__ == "__main__":
    unittest.main()
