import hashlib
import secrets


def nova_chave() -> str:
    return secrets.token_urlsafe(32)


def hash_chave(chave: str) -> str:
    return hashlib.sha256(chave.encode()).hexdigest()