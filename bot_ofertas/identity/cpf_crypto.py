import hashlib
import hmac
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class CpfProtector:
    """Protege CPF com AES-GCM e gera índice determinístico com HMAC-SHA256."""

    def __init__(self, encryption_key: bytes, hash_key: bytes):
        if len(encryption_key) not in (16, 24, 32) or len(hash_key) < 32:
            raise ValueError("As chaves de CPF não atendem ao tamanho mínimo.")
        self.encryption_key = encryption_key
        self.hash_key = hash_key

    def encrypt(self, normalized_cpf: str) -> bytes:
        nonce = secrets.token_bytes(12)
        ciphertext = AESGCM(self.encryption_key).encrypt(nonce, normalized_cpf.encode(), None)
        return b"v1:" + nonce + ciphertext

    def index(self, normalized_cpf: str) -> bytes:
        return hmac.new(self.hash_key, normalized_cpf.encode(), hashlib.sha256).digest()

    def decrypt(self, encrypted_cpf: bytes) -> str:
        if not encrypted_cpf.startswith(b"v1:"):
            raise ValueError("Formato de CPF cifrado desconhecido.")
        return AESGCM(self.encryption_key).decrypt(encrypted_cpf[3:15], encrypted_cpf[15:], None).decode()
