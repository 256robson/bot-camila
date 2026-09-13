from dataclasses import dataclass
from enum import StrEnum
from typing import Optional


class OfferStatus(StrEnum):
    AVAILABLE = "available"
    OUT_OF_STOCK = "out_of_stock"
    INVALID = "invalid"
    NON_PRODUCT = "non_product"
    MISSING_IMAGE = "missing_image"
    TEMPORARY_FAILURE = "temporary_failure"


@dataclass(frozen=True)
class Product:
    marketplace: str
    product_id: str
    title: str
    image_url: Optional[str]
    current_price: float
    original_price: Optional[float]
    available: bool
    source_url: str
    affiliate_url: str


@dataclass(frozen=True)
class PriceCapture:
    product_id: str
    user_id: str
    price: float
    captured_at: str


@dataclass(frozen=True)
class PriceComparison:
    previous_price: Optional[float]
    reduction_percent: Optional[float]
    previous_captured_at: Optional[str] = None


@dataclass(frozen=True)
class PromotionMetrics:
    discount_percentage: Optional[float]
    savings_amount: Optional[float]


@dataclass(frozen=True)
class GeneratedPublication:
    text: str
    image_url: str
