from bot_ofertas.core.models import GeneratedPublication, PriceComparison, Product


class ManualPublisher:
    def publish(self, product: Product, comparison: PriceComparison | None = None) -> GeneratedPublication:
        original = f"\nDe R$ {product.original_price:.2f}" if product.original_price else ""
        reduction = ""
        if comparison and comparison.reduction_percent is not None:
            reduction = f"📉 Antes: R$ {comparison.previous_price:.2f} | Redução de {comparison.reduction_percent:.2f}%".replace(".", ",")
        text = (
            f"🛍️ {product.title}{original}\n"
            f"💥 Por R$ {product.current_price:.2f}\n"
            f"{reduction}\n" if reduction else
            f"🛍️ {product.title}{original}\n"
            f"💥 Por R$ {product.current_price:.2f}\n"
        ) + (
            f"🛒 Compre aqui 👉 {product.affiliate_url}\n"
            "⚠️ Promoção sujeita à alteração de preço e estoque do site\n"
            "#publi #MercadoLivre"
        )
        return GeneratedPublication(text=text, image_url=product.image_url or "")
