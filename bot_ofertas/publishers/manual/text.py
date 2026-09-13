from bot_ofertas.core.models import GeneratedPublication, PriceComparison, Product


class ManualPublisher:
    def publish(self, product: Product, comparison: PriceComparison | None = None) -> GeneratedPublication:
        format_currency = lambda amount: f"R$ {amount:.2f}".replace(".", ",")
        price_line = f"💥 Por apenas: {format_currency(product.current_price)}"
        if product.original_price and product.original_price > product.current_price:
            savings = product.original_price - product.current_price
            discount = round((savings / product.original_price) * 100, 2)
            price_line = (
                f"📉 De: ~~{format_currency(product.original_price)}~~\n"
                f"💥 Por apenas: {format_currency(product.current_price)} "
                f"({str(discount).replace('.', ',')}% OFF - Economia de {format_currency(savings)})"
            )
        history_line = ""
        if comparison and comparison.reduction_percent is not None:
            history_line = f"\n📊 Redução de {comparison.reduction_percent:.2f}% desde a última captura".replace(".", ",")
        text = (
            f"✨ Oferta especial para {product.title}! ✨\n\n"
            f"🔥 **{product.title}**\n"
            f"{price_line}{history_line}\n\n"
            f"🛒 Compre aqui 👉 {product.affiliate_url}\n"
            "⚠️ Promoção sujeita à alteração de preço e estoque do site\n"
            "#publi #MercadoLivre"
        )
        return GeneratedPublication(text=text, image_url=product.image_url or "")
