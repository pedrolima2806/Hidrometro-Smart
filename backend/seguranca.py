import hashlib
import hmac
import secrets


def nova_chave() -> str:
    return secrets.token_urlsafe(32)


def hash_chave(chave: str) -> str:
    return hashlib.sha256(chave.encode()).hexdigest()



#  Senhas de usuários 

# Parâmetros do scrypt: deixam cada tentativa lenta para dificultar adivinhar senhas.
_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}


def hash_senha(senha: str) -> str:
    """Hash da senha com sal aleatório, no formato 'scrypt$<sal>$<hash>'."""
    sal = secrets.token_bytes(16)
    resultado = hashlib.scrypt(senha.encode(), salt=sal, **_SCRYPT)
    return f"scrypt${sal.hex()}${resultado.hex()}"


def conferir_senha(senha: str, guardado: str) -> bool:
    """True se a senha digitada gera o mesmo hash que está guardado."""
    try:
        _, sal_hex, hash_hex = guardado.split("$")
    except ValueError:
        return False
    resultado = hashlib.scrypt(senha.encode(), salt=bytes.fromhex(sal_hex), **_SCRYPT)
    return hmac.compare_digest(resultado.hex(), hash_hex)