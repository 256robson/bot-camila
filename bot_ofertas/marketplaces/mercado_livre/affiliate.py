from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


@dataclass(frozen=True)
class AffiliateConfig:
    parameter: str
    code: str


def apply_affiliate(url: str, config: AffiliateConfig) -> str:
    if not config.parameter or not config.code:
        raise ValueError("A configuração de afiliado é obrigatória.")
    parsed = urlsplit(url)
    query = [(key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True) if key != config.parameter]
    query.append((config.parameter, config.code))
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment))


class ConfiguredAffiliate:
    def __init__(self, config: AffiliateConfig):
        self.config = config

    def apply(self, url: str) -> str:
        return apply_affiliate(url, self.config)
