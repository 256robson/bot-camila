"""Testes do cliente API do Mercado Livre — tudo mockado, sem rede."""
import io
import json
from urllib.error import HTTPError
from urllib.parse import parse_qs

from bot_ofertas.marketplaces.mercado_livre.api_client import (
    MercadoLivreApiClient,
    MercadoLivreApiExtractor,
    extract_item_id,
)
from bot_ofertas.marketplaces.mercado_livre.extractor import MercadoLivreExtractor

URL = "https://produto.mercadolivre.com.br/MLB-123456789-air-fryer-_JM"
ITEM = {
    "id": "MLB123456789", "title": "Air Fryer 5L", "price": 299.9,
    "original_price": 499.9, "status": "active", "available_quantity": 10,
    "permalink": URL, "thumbnail": "https://img/thumb.jpg",
    "pictures": [{"secure_url": "https://img/foto.jpg"}],
}
HTML = ('<html><head><meta property="og:title" content="Air Fryer HTML">'
        '<meta property="og:image" content="https://img/html.jpg"></head><body>'
        '<script type="application/ld+json">{"@type":"Product","name":"Air Fryer HTML",'
        '"offers":{"price":279.9,"availability":"https://schema.org/InStock"}}</script>'
        '</body></html>')


class FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, item_status=200):
        self.calls = []
        self.item_status = item_status

    def __call__(self, request, timeout=None):
        self.calls.append(request)
        url = request.full_url
        if url.endswith("/oauth/token"):
            return FakeResponse({"access_token": "tok-1", "expires_in": 21600,
                                 "refresh_token": "ref-2"})
        if "/items/" in url:
            if self.item_status != 200:
                raise HTTPError(url, self.item_status, "erro", None, io.BytesIO(b"{}"))
            return FakeResponse(ITEM)
        raise AssertionError(f"URL inesperada: {url}")


def test_extract_item_id():
    assert extract_item_id(URL) == "MLB123456789"
    assert extract_item_id("https://www.mercadolivre.com.br/p/MLB987654") == "MLB987654"
    assert extract_item_id("https://www.mercadolivre.com.br/") is None


def test_client_credentials_e_cache_de_token():
    opener = FakeOpener()
    client = MercadoLivreApiClient("id", "segredo", opener=opener)
    product = client.get_product(URL)
    assert product.title == "Air Fryer 5L"
    assert product.current_price == 299.9
    assert product.original_price == 499.9
    assert product.image_url == "https://img/foto.jpg"
    assert product.available is True
    client.get_product(URL)
    token_calls = [c for c in opener.calls if c.full_url.endswith("/oauth/token")]
    assert len(token_calls) == 1  # token reaproveitado do cache
    body = parse_qs(token_calls[0].data.decode())
    assert body["grant_type"] == ["client_credentials"]
    item_call = [c for c in opener.calls if "/items/" in c.full_url][0]
    assert item_call.headers.get("Authorization") == "Bearer tok-1"


def test_refresh_token_tem_prioridade():
    opener = FakeOpener()
    client = MercadoLivreApiClient("id", "segredo", refresh_token="ref-1", opener=opener)
    client.get_product(URL)
    body = parse_qs(opener.calls[0].data.decode())
    assert body["grant_type"] == ["refresh_token"]
    assert body["refresh_token"] == ["ref-1"]


def test_access_token_fixo_sem_chamar_oauth():
    opener = FakeOpener()
    client = MercadoLivreApiClient(access_token="tok-fixo", opener=opener)
    assert client.configured
    client.get_product(URL)
    assert all("/oauth/token" not in c.full_url for c in opener.calls)


def test_sem_env_nao_configurado_e_fallback_html():
    client = MercadoLivreApiClient.from_env({})
    assert not client.configured
    extractor = MercadoLivreApiExtractor(client, MercadoLivreExtractor())
    product = extractor.extract(URL, HTML)
    assert product.title == "Air Fryer HTML"
    assert product.current_price == 279.9


def test_api_403_cai_para_fallback_html():
    opener = FakeOpener(item_status=403)
    client = MercadoLivreApiClient("id", "segredo", opener=opener)
    extractor = MercadoLivreApiExtractor(client, MercadoLivreExtractor(),
                                         html_fetcher=lambda url: HTML)
    product = extractor.extract(URL, "")
    assert product.title == "Air Fryer HTML"
