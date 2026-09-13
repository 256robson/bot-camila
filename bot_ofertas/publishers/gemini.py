import json
import re
from urllib.parse import quote
from urllib.request import Request, urlopen

from bot_ofertas.core.models import GeneratedPublication, PriceComparison, Product
from bot_ofertas.publishers.manual import ManualPublisher


class GeminiPublisher:
    def __init__(self, api_key: str, fallback=None, opener=urlopen, model="gemini-1.5-pro"):
        self.api_key = api_key
        self.fallback = fallback or ManualPublisher()
        self.opener = opener
        self.model = model

    def publish(self, product: Product, comparison: PriceComparison | None = None) -> GeneratedPublication:
        fallback = self.fallback.publish(product, comparison)
        hook = self._generate_hook(product)
        if not hook:
            return fallback
        return GeneratedPublication(
            text=f"✨ {hook} ✨\n\n{fallback.text}",
            image_url=fallback.image_url,
        )

    def _generate_hook(self, product: Product) -> str:
        prompt = (
            "Crie somente uma frase curta e persuasiva em pt-BR para divulgar o produto abaixo. "
            "Não use preços, descontos, links, emojis, garantias ou características não fornecidas. "
            "Não faça alegações factuais além do título.\n\n"
            f"Título do produto: {product.title}\n"
            f"Plataforma: {product.marketplace}"
        )
        payload = {
            "systemInstruction": {
                "parts": [{"text": "Você é um copywriter de e-commerce. Responda apenas com a frase solicitada."}],
            },
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        }
        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{quote(self.model)}:generateContent"
            f"?key={quote(self.api_key)}"
        )
        request = Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self.opener(request, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (IndexError, KeyError, OSError, TypeError, ValueError):
            return ""

        return re.sub(r"\s+", " ", text).strip()[:220]
