"""Cliente da API oficial do Mercado Livre (items/{id}).

Credenciais vêm SOMENTE de variáveis de ambiente — nunca do código:
  ML_CLIENT_ID / ML_CLIENT_SECRET   app criado no DevCenter
  ML_ACCESS_TOKEN                    token de usuário autorizado (opcional)
  ML_REFRESH_TOKEN                   renova o access token (opcional)

Ordem de autenticação:
  1. ML_ACCESS_TOKEN, se definido;
  2. refresh_token (token de usuário autorizado via authorization_code);
  3. client_credentials (token do app; pode receber 403 em itens de
     terceiros — nesse caso o extractor cai para o fallback HTML).
"""
import json
import os
import re
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bot_ofertas.core.models import OfferStatus, Product
from bot_ofertas.core.service import OfferProcessingError

API_BASE = "https://api.mercadolibre.com"
_ITEM_ID = re.compile(r"MLB[-_]?(\d+)", re.IGNORECASE)


class MercadoLivreApiError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def extract_item_id(url: str):
    match = _ITEM_ID.search(url or "")
    return f"MLB{match.group(1)}" if match else None


class MercadoLivreApiClient:
    def __init__(self, client_id="", client_secret="", access_token="",
                 refresh_token="", opener=urlopen, clock=time.time, timeout=15):
        self.client_id = client_id or ""
        self.client_secret = client_secret or ""
        self._access_token = access_token or ""
        self._refresh_token = refresh_token or ""
        self._token_expires_at = 0.0
        self.opener = opener
        self.clock = clock
        self.timeout = timeout

    @classmethod
    def from_env(cls, env=None, **kwargs):
        env = os.environ if env is None else env
        return cls(
            client_id=env.get("ML_CLIENT_ID", ""),
            client_secret=env.get("ML_CLIENT_SECRET", ""),
            access_token=env.get("ML_ACCESS_TOKEN", ""),
            refresh_token=env.get("ML_REFRESH_TOKEN", ""),
            **kwargs,
        )

    @property
    def configured(self) -> bool:
        return bool(self._access_token or (self.client_id and self.client_secret))

    # -- autenticação ----------------------------------------------------
    def _token(self) -> str:
        if self._access_token and self.clock() < self._token_expires_at:
            return self._access_token
        if self._access_token and not (self.client_id and self.client_secret):
            return self._access_token  # token fixo via env, sem como renovar
        if not (self.client_id and self.client_secret):
            raise MercadoLivreApiError("API ML sem credenciais (ML_CLIENT_ID/ML_CLIENT_SECRET).")
        if self._refresh_token:
            payload = {"grant_type": "refresh_token", "client_id": self.client_id,
                       "client_secret": self.client_secret, "refresh_token": self._refresh_token}
        else:
            payload = {"grant_type": "client_credentials", "client_id": self.client_id,
                       "client_secret": self.client_secret}
        data = self._request_json("POST", f"{API_BASE}/oauth/token", payload=payload)
        token = data.get("access_token")
        if not token:
            raise MercadoLivreApiError("API ML não retornou access_token.")
        self._access_token = token
        if data.get("refresh_token"):
            self._refresh_token = data["refresh_token"]
        self._token_expires_at = self.clock() + max(60, int(data.get("expires_in", 21600)) - 60)
        return token

    def _request_json(self, method, url, payload=None, token=None):
        body = urlencode(payload).encode() if payload else None
        headers = {"Accept": "application/json", "User-Agent": "KOPI/0.1"}
        if body:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with self.opener(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8", errors="replace"))
        except HTTPError as error:
            raise MercadoLivreApiError(f"API ML HTTP {error.code} em {url.split('?')[0]}", status=error.code) from error
        except Exception as error:
            raise MercadoLivreApiError(f"API ML indisponível: {error}") from error

    def _get(self, path):
        try:
            return self._request_json("GET", f"{API_BASE}{path}", token=self._token())
        except MercadoLivreApiError as error:
            if error.status != 401:
                raise
            # Token vencido/revogado: limpa o cache e tenta uma vez com token novo,
            # se houver credenciais para gerar outro.
            if self.client_id and self.client_secret:
                self._access_token = ""
                self._token_expires_at = 0.0
                return self._request_json("GET", f"{API_BASE}{path}", token=self._token())
            raise

    # -- produto ----------------------------------------------------------
    def get_product(self, url: str) -> Product:
        item_id = extract_item_id(url)
        if not item_id:
            raise OfferProcessingError(OfferStatus.NON_PRODUCT,
                                       "O link não aponta para um produto individual.")
        try:
            data = self._get(f"/items/{item_id}")
        except MercadoLivreApiError:
            # Link de catálogo (/p/MLB...): resolve o anúncio vencedor e tenta de novo.
            catalog = self._get(f"/products/{item_id}")
            winner = (catalog.get("buy_box_winner") or {}).get("item_id")
            if not winner:
                raise
            data = self._get(f"/items/{winner}")
        return self._to_product(data, url)

    @staticmethod
    def _to_product(data, url) -> Product:
        title = (data.get("title") or "").strip()
        price = data.get("price")
        if not title or price is None:
            raise MercadoLivreApiError("API ML retornou produto sem título/preço.")
        pictures = data.get("pictures") or []
        image = None
        if pictures:
            image = pictures[0].get("secure_url") or pictures[0].get("url")
        image = image or data.get("thumbnail")
        quantity = data.get("available_quantity")
        available = data.get("status", "active") == "active" and (quantity is None or quantity > 0)
        original = data.get("original_price")
        return Product(
            "mercado_livre", data.get("id") or extract_item_id(url) or "", title, image,
            float(price), float(original) if original else None, available,
            data.get("permalink") or url, "",
        )


class MercadoLivreApiExtractor:
    """Extractor API-first: usa a API oficial e cai para raspagem HTML
    se a API não estiver configurada ou falhar (ex.: 403)."""

    def __init__(self, api_client, fallback_extractor, html_fetcher=None):
        self.api_client = api_client
        self.fallback = fallback_extractor
        self.html_fetcher = html_fetcher

    def extract(self, url: str, html: str = "") -> Product:
        if self.api_client is not None and self.api_client.configured:
            try:
                return self.api_client.get_product(url)
            except OfferProcessingError:
                raise
            except Exception:
                pass  # fallback abaixo
        if not html and self.html_fetcher is not None:
            html = self.html_fetcher(url)
        return self.fallback.extract(url, html)
