import os
import logging
from wsgiref.simple_server import make_server
from whitenoise import WhiteNoise

from bot_ofertas.core.service import OfferService
from bot_ofertas.identity import AuthStore, CpfProtector
from bot_ofertas.marketplaces.mercado_livre import AffiliateConfig, ConfiguredAffiliate, MercadoLivreExtractor, MercadoLivreResolver, StaticHtmlClient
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
    default_enc_key = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    default_hash_key = "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789"
    try:
        encryption_key = bytes.fromhex(os.getenv("BOT_CPF_ENCRYPTION_KEY", default_enc_key))
        hash_key = bytes.fromhex(os.getenv("BOT_CPF_HASH_KEY", default_hash_key))
    except ValueError as error:
        raise RuntimeError("As chaves de CPF devem ser hexadecimais.") from error
    CpfProtector(encryption_key, hash_key)
    affiliate_code = os.getenv("BOT_AFFILIATE_CODE", "")
    service = OfferService(
        MercadoLivreResolver(), StaticHtmlClient(), MercadoLivreExtractor(),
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
