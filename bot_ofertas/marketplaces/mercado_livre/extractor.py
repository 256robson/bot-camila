import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

from bot_ofertas.core.models import OfferStatus, Product
from bot_ofertas.core.service import OfferProcessingError


class _MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.json_ld = []
        self._script = False
        self._script_data = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("property") in {"og:title", "og:image", "og:url"}:
            self.meta[values["property"]] = values.get("content", "")
        if tag == "script" and values.get("type") == "application/ld+json":
            self._script = True
            self._script_data = []

    def handle_data(self, data):
        if self._script:
            self._script_data.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._script:
            try:
                self.json_ld.append(json.loads("".join(self._script_data)))
            except json.JSONDecodeError:
                pass
            self._script = False


class MercadoLivreExtractor:
    PRODUCT_ID = re.compile(r"(?:MLB[-_]?|/(?:p|up)/)([A-Z0-9]+)", re.IGNORECASE)

    def extract(self, url: str, html: str) -> Product:
        parser = _MetadataParser()
        parser.feed(html)
        match = self.PRODUCT_ID.search(url)
        if not match:
            raise OfferProcessingError(OfferStatus.NON_PRODUCT, "O link não aponta para um produto individual.")
        product_id = match.group(1).upper()
        data = next((item for item in parser.json_ld if isinstance(item, dict) and item.get("@type") == "Product"), {})
        offers = data.get("offers", {}) if isinstance(data, dict) else {}
        price = offers.get("price") or self._meta_price(html, "price")
        availability = str(offers.get("availability", "")).lower()
        available = "outofstock" not in availability and "unavailable" not in availability
        title = parser.meta.get("og:title") or data.get("name", "")
        image = parser.meta.get("og:image") or data.get("image")
        if isinstance(image, list):
            image = image[0] if image else None
        if not title or price is None:
            raise OfferProcessingError(OfferStatus.INVALID, "Não foi possível extrair os dados do produto.")
        return Product("mercado_livre", product_id, title.strip(), image, float(price), None, available, url, "")

    @staticmethod
    def _meta_price(html: str, name: str):
        match = re.search(rf'itemprop=["\']{name}["\'][^>]*content=["\']([0-9.,]+)', html, re.I)
        if not match:
            return None
        return match.group(1).replace(".", "").replace(",", ".")
