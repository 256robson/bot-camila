from dataclasses import dataclass
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class HttpResponse:
    url: str
    body: str


class MercadoLivreResolver:
    def __init__(self, opener=urlopen):
        self.opener = opener

    def resolve(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": "BotOfertas/0.1"})
        with self.opener(request, timeout=15) as response:
            return response.geturl()


class StaticHtmlClient:
    def __init__(self, opener=urlopen):
        self.opener = opener

    def __call__(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": "BotOfertas/0.1"})
        with self.opener(request, timeout=15) as response:
            return response.read().decode("utf-8", errors="replace")
