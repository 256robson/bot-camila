import unittest

from bot_ofertas.core.models import OfferStatus
from bot_ofertas.core.service import OfferProcessingError, OfferService
from bot_ofertas.marketplaces.mercado_livre.affiliate import AffiliateConfig, ConfiguredAffiliate
from bot_ofertas.marketplaces.mercado_livre.extractor import MercadoLivreExtractor
from bot_ofertas.publishers.manual import ManualPublisher
from bot_ofertas.storage import SQLiteOfferStorage


URL = "https://www.mercadolivre.com.br/produto/p/MLB123456"
HTML = """<meta property="og:title" content="Produto Histórico">
<meta property="og:image" content="https://example.com/image.jpg">
<script type="application/ld+json">{{"@type":"Product","offers":{{"price":"{}","availability":"https://schema.org/{}"}}}}</script>"""


class Resolver:
    def resolve(self, url):
        return URL


class ChangingFetcher:
    def __init__(self, prices):
        self.prices = iter(prices)

    def __call__(self, url):
        return HTML.format(next(self.prices), "InStock")


class Phase2Tests(unittest.TestCase):
    def service(self, fetcher, storage=None):
        storage = storage or SQLiteOfferStorage()
        return OfferService(
            Resolver(), fetcher, MercadoLivreExtractor(),
            ConfiguredAffiliate(AffiliateConfig("ref", "ROBSON")), storage, ManualPublisher(),
        ), storage

    def test_second_capture_calculates_reduction_from_real_previous_price(self):
        service, storage = self.service(ChangingFetcher([100, 75]))
        first = service.process(URL, "user-1")
        second = service.process(URL, "user-1")

        self.assertIsNone(first.price_comparison.reduction_percent)
        self.assertEqual(second.price_comparison.previous_price, 100.0)
        self.assertEqual(second.price_comparison.reduction_percent, 25.0)
        self.assertIn("Redução de 25,00%", second.publication.text)
        self.assertEqual(storage.count_captures(), 2)

    def test_same_price_is_not_reported_as_reduction(self):
        service, _ = self.service(ChangingFetcher([75, 75]))
        service.process(URL, "user-1")
        second = service.process(URL, "user-1")
        self.assertIsNone(second.price_comparison.reduction_percent)
        self.assertNotIn("Redução", second.publication.text)

    def test_out_of_stock_is_recorded_and_not_published(self):
        storage = SQLiteOfferStorage()
        service, _ = self.service(ChangingFetcher([100]), storage)
        service.fetch_html = lambda url: HTML.format("100", "OutOfStock")
        with self.assertRaises(OfferProcessingError) as error:
            service.process(URL, "user-1")
        self.assertEqual(error.exception.status, OfferStatus.OUT_OF_STOCK)
        self.assertEqual(storage.latest_status("MLB123456", "user-1"), OfferStatus.OUT_OF_STOCK.value)

    def test_repeated_processing_does_not_duplicate_capture_for_same_price(self):
        service, storage = self.service(ChangingFetcher([75, 75]))
        service.process(URL, "user-1")
        service.process(URL, "user-1")
        self.assertEqual(storage.count_captures(), 1)


if __name__ == "__main__":
    unittest.main()
