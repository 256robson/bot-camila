from dataclasses import dataclass
from urllib.request import Request, urlopen


# O Mercado Livre bloqueia requisições sem assinatura de navegador real
# (retornando uma página "suspicious-traffic" em vez do produto).
BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "identity",
    "Referer": "https://www.mercadolivre.com.br/",
    "sec-ch-ua": '"Chromium";v="128", "Not;A=Brand";v="24", "Google Chrome";v="128"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
}


@dataclass(frozen=True)
class HttpResponse:
    url: str
    body: str


class MercadoLivreResolver:
    def __init__(self, opener=urlopen):
        self.opener = opener

    def resolve(self, url: str) -> str:
        request = Request(url, headers=BROWSER_HEADERS)
        with self.opener(request, timeout=15) as response:
            return response.geturl()


class StaticHtmlClient:
    def __init__(self, opener=urlopen):
        self.opener = opener

    def __call__(self, url: str) -> str:
        request = Request(url, headers=BROWSER_HEADERS)
        with self.opener(request, timeout=15) as response:
            return response.read().decode("utf-8", errors="replace")
