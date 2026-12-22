from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urlsplit

from .contracts import AffiliateApplier, Extractor, OfferStorage, Publisher, Resolver
from .models import GeneratedPublication, OfferStatus, PriceComparison, Product, PromotionMetrics


class OfferProcessingError(ValueError):
    def __init__(self, status: OfferStatus, message: str):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class ProcessedOffer:
    product: Product
    publication: GeneratedPublication
    price_comparison: PriceComparison
    promotion_metrics: PromotionMetrics


class OfferService:
    def __init__(
        self,
        resolver: Resolver,
        fetch_html: Callable[[str], str],
        extractor: Extractor,
        affiliate: AffiliateApplier,
        storage: OfferStorage,
        publisher: Publisher,
        payment_checker: Callable[[str], bool] | None = None,
    ):
        self.resolver = resolver
        self.fetch_html = fetch_html
        self.extractor = extractor
        self.affiliate = affiliate
        self.storage = storage
        self.publisher = publisher
        self.payment_checker = payment_checker

    def process(self, input_url: str, user_id: str) -> ProcessedOffer:
        if self.payment_checker and not self.payment_checker(user_id):
            raise OfferProcessingError(OfferStatus.INVALID, "Status de pagamento inativo. Apenas usuários ativos podem gerar links.")
        final_url = self.resolver.resolve(input_url)
        product = self.extractor.extract(final_url, self.fetch_html(final_url))
        # Links /social/ do Mercado Livre já carregam matt_word/matt_tool e um `ref` assinado;
        # sobrescrever `ref` quebraria o deep-link da vitrine.
        parsed_final = urlsplit(final_url)
        parsed_input = urlsplit(input_url)
        if parsed_final.path.startswith("/social/"):
            affiliate_url = input_url if parsed_input.netloc.lower().endswith("meli.la") else final_url
        else:
            affiliate_url = self.affiliate.apply(final_url)
        product = Product(**{**product.__dict__, "affiliate_url": affiliate_url})
        previous = self.storage.latest_capture(product.product_id, user_id)
        comparison = PriceComparison(
            previous_price=previous[0] if previous else None,
            reduction_percent=(round((previous[0] - product.current_price) / previous[0] * 100, 2)
                               if previous and previous[0] > product.current_price else None),
            previous_captured_at=previous[1] if previous else None,
        )
        original_price = product.original_price
        promotion_metrics = PromotionMetrics(
            discount_percentage=(round((original_price - product.current_price) / original_price * 100, 2)
                                 if original_price and original_price > product.current_price else None),
            savings_amount=(round(original_price - product.current_price, 2)
                            if original_price and original_price > product.current_price else None),
        )
        if not product.available:
            self.storage.record_status(product, user_id, OfferStatus.OUT_OF_STOCK.value)
            raise OfferProcessingError(OfferStatus.OUT_OF_STOCK, "O produto está sem estoque.")
        if not product.image_url:
            raise OfferProcessingError(OfferStatus.MISSING_IMAGE, "O produto não possui imagem principal.")
        captured_at = datetime.now(timezone.utc)
        saved = self.storage.save_product_capture(product, user_id, captured_at)
        publication = self.publisher.publish(product, comparison)
        return ProcessedOffer(
            product=product,
            publication=publication,
            price_comparison=comparison,
            promotion_metrics=promotion_metrics,
        )
