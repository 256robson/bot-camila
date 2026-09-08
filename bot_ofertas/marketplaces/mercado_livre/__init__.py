from .affiliate import AffiliateConfig, ConfiguredAffiliate, apply_affiliate
from .extractor import MercadoLivreExtractor
from .resolver import HttpResponse, MercadoLivreResolver, StaticHtmlClient

__all__ = [
	"AffiliateConfig", "ConfiguredAffiliate", "HttpResponse", "MercadoLivreExtractor",
	"MercadoLivreResolver", "StaticHtmlClient", "apply_affiliate",
]
