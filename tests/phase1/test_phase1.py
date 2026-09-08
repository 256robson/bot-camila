import unittest
from urllib.parse import parse_qs, urlsplit

from bot_ofertas.core.models import OfferStatus
from bot_ofertas.core.service import OfferProcessingError, OfferService
from bot_ofertas.marketplaces.mercado_livre.affiliate import AffiliateConfig, ConfiguredAffiliate
from bot_ofertas.marketplaces.mercado_livre.extractor import MercadoLivreExtractor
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
        self.assertIn("Por R$ 37.00", result.publication.text)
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


if __name__ == "__main__":
    unittest.main()
