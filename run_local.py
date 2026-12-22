import os
import logging
from wsgiref.simple_server import make_server
from whitenoise import WhiteNoise

from bot_ofertas.core.service import OfferService
from bot_ofertas.identity import AuthStore, CpfProtector
from bot_ofertas.marketplaces.mercado_livre import AffiliateConfig, ConfiguredAffiliate, MercadoLivreApiClient, MercadoLivreApiExtractor, MercadoLivreExtractor, MercadoLivreResolver, StaticHtmlClient
from bot_ofertas.publishers.manual import ManualPublisher
from bot_ofertas.storage import SQLiteOfferStorage
from bot_ofertas.web import WebApp

# Configuração de logging estruturado
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

def build_app():
    database = os.getenv("BOT_DATABASE", "bot_ofertas.local.sqlite3")
    auth = AuthStore(database)
    try:
        encryption_key = bytes.fromhex(os.environ["BOT_CPF_ENCRYPTION_KEY"])
        hash_key = bytes.fromhex(os.environ["BOT_CPF_HASH_KEY"])
    except KeyError as error:
        raise RuntimeError(
            "Configure BOT_CPF_ENCRYPTION_KEY e BOT_CPF_HASH_KEY antes de iniciar."
        ) from error
    except ValueError as error:
        raise RuntimeError("As chaves de CPF devem ser hexadecimais.") from error
    CpfProtector(encryption_key, hash_key)
    affiliate_code = os.getenv("BOT_AFFILIATE_CODE", "")
    # API oficial do Mercado Livre (credenciais só via ambiente):
    # ML_CLIENT_ID, ML_CLIENT_SECRET, ML_ACCESS_TOKEN, ML_REFRESH_TOKEN.
    # Sem env, ou se a API falhar (ex.: 403), cai para a raspagem HTML.
    ml_api = MercadoLivreApiClient.from_env()
    html_client = StaticHtmlClient()
    extractor = MercadoLivreApiExtractor(ml_api, MercadoLivreExtractor(), html_fetcher=html_client)
    # Com API configurada, não baixa o HTML antes (a página costuma bloquear);
    # o extractor busca o HTML sozinho só se precisar do fallback.
    fetch_html = (lambda url: "") if ml_api.configured else html_client
    logging.getLogger("bot_ofertas").info(
        "Mercado Livre: %s", "API oficial + fallback HTML" if ml_api.configured else "somente raspagem HTML (sem ML_* no ambiente)")
    service = OfferService(
        MercadoLivreResolver(), fetch_html, extractor,
        ConfiguredAffiliate(AffiliateConfig("ref", affiliate_code)),
        SQLiteOfferStorage(database), ManualPublisher(),
    )
    
    # API Backend
    app = WebApp(auth, offer_service=service, secure_cookies=os.getenv("BOT_SECURE_COOKIES") == "1")
    
    # Servir arquivos estáticos (Frontend React Build) no index
    dist_dir = os.path.join(os.path.dirname(__file__), "dist")
    if os.path.isdir(dist_dir):
        app = WhiteNoise(app, root=dist_dir, index_file=True)
        logging.getLogger("bot_ofertas").info("WhiteNoise ativado servindo arquivos de /dist")
        
    return app


if __name__ == "__main__":
    host = os.getenv("BOT_HOST", "127.0.0.1")
    port = int(os.getenv("BOT_PORT", "8000"))
    with make_server(host, port, build_app()) as server:
        logging.getLogger("bot_ofertas").info(f"Bot servidor rodando em http://{host}:{port}")
        server.serve_forever()
