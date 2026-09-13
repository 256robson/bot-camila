import os
import logging
import threading
from wsgiref.simple_server import make_server

from bot_ofertas.core.service import OfferService
from bot_ofertas.identity import AuthStore, CpfProtector
from bot_ofertas.marketplaces.mercado_livre import AffiliateConfig, ConfiguredAffiliate, MercadoLivreExtractor, MercadoLivreResolver, StaticHtmlClient
from bot_ofertas.publishers.gemini import GeminiPublisher
from bot_ofertas.publishers.manual import ManualPublisher
from bot_ofertas.storage import SQLiteOfferStorage
from bot_ofertas.web import WebApp
from bot_ofertas.whatsapp import EvolutionClient, WhatsAppQueueWorker, WhatsAppService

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
    manual_publisher = ManualPublisher()
    publisher = (
        GeminiPublisher(os.environ["GEMINI_API_KEY"], fallback=manual_publisher, model=os.getenv("GEMINI_MODEL", "gemini-1.5-pro"))
        if os.getenv("GEMINI_API_KEY") else manual_publisher
    )
    service = OfferService(
        MercadoLivreResolver(), StaticHtmlClient(), MercadoLivreExtractor(),
        ConfiguredAffiliate(AffiliateConfig("ref", affiliate_code)),
        SQLiteOfferStorage(database), publisher,
    )

    # Backend WSGI serve diretamente as telas HTML (login, admin, usuário); build React legado desativado.
    whatsapp_service = None
    evolution_url = os.getenv("EVOLUTION_API_URL")
    evolution_key = os.getenv("EVOLUTION_API_KEY")
    if evolution_url and evolution_key:
        evolution = EvolutionClient(evolution_url, evolution_key)
        whatsapp_service = WhatsAppService(auth.connection, evolution)
        if database != ":memory:":
            worker = WhatsAppQueueWorker(database, evolution)
            threading.Thread(target=worker.run_forever, name="whatsapp-queue", daemon=True).start()
    return WebApp(auth, offer_service=service, secure_cookies=os.getenv("BOT_SECURE_COOKIES") == "1", whatsapp_service=whatsapp_service)


if __name__ == "__main__":
    host = os.getenv("BOT_HOST", "127.0.0.1")
    port = int(os.getenv("BOT_PORT", "8000"))
    with make_server(host, port, build_app()) as server:
        logging.getLogger("bot_ofertas").info(f"Bot servidor rodando em http://{host}:{port}")
        server.serve_forever()
