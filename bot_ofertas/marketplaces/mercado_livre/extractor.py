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
    PRICE_TEXT = re.compile(r"R\$\s*([0-9.]+,[0-9]{2})")

    def extract(self, url: str, html: str) -> Product:
        parser = _MetadataParser()
        parser.feed(html)
        match = self.PRODUCT_ID.search(url)
        if not match:
            social_product = self._extract_social_featured(url, html, parser)
            if social_product is not None:
                return social_product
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

    def _extract_social_featured(self, url: str, html: str, parser: _MetadataParser) -> Product | None:
        card = self._extract_json_object_by_key(html, '"id":"card-featured"')
        if not card:
            return None
        polycards = card.get("recommendation_data", {}).get("recommendation_info", {}).get("polycards", [])
        if not isinstance(polycards, list) or not polycards:
            return None
        poly = polycards[0]
        metadata = poly.get("metadata", {}) if isinstance(poly, dict) else {}
        raw_id = str(metadata.get("id", "")).strip()
        if not raw_id:
            return None
        product_id = re.sub(r"^MLB[-_]?", "", raw_id, flags=re.IGNORECASE).upper()

        components = poly.get("components", []) if isinstance(poly.get("components"), list) else []
        title = ""
        current_price = None
        original_price = None
        for comp in components:
            if not isinstance(comp, dict):
                continue
            comp_type = comp.get("type")
            if comp_type == "title":
                title = str(comp.get("title", {}).get("text", "")).strip()
            elif comp_type == "price":
                price_info = comp.get("price", {}) if isinstance(comp.get("price"), dict) else {}
                cur = price_info.get("current_price", {})
                prev = price_info.get("previous_price", {})
                if isinstance(cur, dict) and cur.get("value") is not None:
                    current_price = float(cur["value"])
                if isinstance(prev, dict) and prev.get("value") is not None:
                    prev_val = float(prev["value"])
                    if prev_val > 0:
                        original_price = prev_val

        og_title = parser.meta.get("og:title", "").strip()
        if not title and og_title:
            title = re.sub(r"\s*-\s*R\$\s*[0-9.]+,[0-9]{2}\s*$", "", og_title).strip()
        if current_price is None:
            signal_price = metadata.get("signal", {}).get("prc")
            if signal_price is not None:
                current_price = float(signal_price)
            elif og_title:
                price_match = self.PRICE_TEXT.search(og_title)
                if price_match:
                    current_price = float(price_match.group(1).replace(".", "").replace(",", "."))

        image = None
        pictures = poly.get("pictures", {}).get("pictures", []) if isinstance(poly.get("pictures"), dict) else []
        if isinstance(pictures, list) and pictures and isinstance(pictures[0], dict) and pictures[0].get("id"):
            pic_id = str(pictures[0]["id"]).strip()
            image = f"https://http2.mlstatic.com/D_NQ_NP_{pic_id}-O.webp"
        if not image:
            image = parser.meta.get("og:image") or None

        raw_url = str(metadata.get("url", "")).strip()
        source_url = url
        if raw_url:
            source_url = raw_url if raw_url.startswith(("http://", "https://")) else f"https://{raw_url}"

        if not title or current_price is None:
            raise OfferProcessingError(OfferStatus.INVALID, "Não foi possível extrair os dados do produto.")
        return Product("mercado_livre", product_id, title, image, current_price, original_price, True, source_url, "")

    @staticmethod
    def _extract_json_object_by_key(html: str, marker: str):
        idx = html.find(marker)
        if idx < 1:
            return None
        start = html.rfind("{", 0, idx + 1)
        if start < 0:
            return None
        depth = 0
        in_str = False
        esc = False
        for pos in range(start, len(html)):
            ch = html[pos]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(html[start : pos + 1])
                        except json.JSONDecodeError:
                            return None
        return None

    @staticmethod
    def _meta_price(html: str, name: str):
        match = re.search(rf'itemprop=["\']{name}["\'][^>]*content=["\']([0-9.,]+)', html, re.I)
        if not match:
            return None
        return match.group(1).replace(".", "").replace(",", ".")
