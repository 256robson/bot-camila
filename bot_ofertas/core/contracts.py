from datetime import datetime
from typing import Protocol

from .models import GeneratedPublication, Product


class Resolver(Protocol):
    def resolve(self, url: str) -> str: ...


class Extractor(Protocol):
    def extract(self, url: str, html: str) -> Product: ...


class AffiliateApplier(Protocol):
    def apply(self, url: str) -> str: ...


class OfferStorage(Protocol):
    def save_product_capture(self, product: Product, user_id: str, captured_at: datetime) -> None: ...


class Publisher(Protocol):
    def publish(self, product: Product) -> GeneratedPublication: ...
