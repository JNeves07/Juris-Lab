"""Autenticação JWT para os endpoints administrativos."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import config
from app.config import Settings

try:
    import jwt
except ImportError as exc:  # pragma: no cover - dependência obrigatória
    raise RuntimeError("PyJWT não instalado. Execute pip install -r requirements.txt") from exc

portador = HTTPBearer(auto_error=False, description="Token Bearer de POST /api/admin/token")
AUDIENCIA = "juris-lab"
EMISSOR = "jurislab"
SUB_RE = re.compile(r"^[A-Za-z0-9._@-]{1,100}$")


def segredos_permitidos(cfg: Settings | None = None) -> bool:
    """Segredos padrão exigem autorização explícita para emissão e validação."""
    return (cfg or config.settings).segredos_utilizaveis


def validar_sub(sub: object) -> str:
    """Aceita apenas identificadores curtos e simples como sujeito do token."""
    if not isinstance(sub, str) or not SUB_RE.fullmatch(sub.strip()):
        raise ValueError("Sujeito do token inválido.")
    return sub.strip()


def criar_token(sub: str = "admin", minutos: int = 60, cfg: Settings | None = None) -> str:
    """Gera um token HS256 com sujeito, audiência, emissor e expiração."""
    configuracao = cfg or config.settings
    if not configuracao.segredos_utilizaveis:
        raise RuntimeError("Segredos de desenvolvimento exigem autorização explícita.")
    assunto = validar_sub(sub)
    agora = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": assunto,
            "iat": agora,
            "exp": agora + timedelta(minutes=minutos),
            "iss": EMISSOR,
            "aud": AUDIENCIA,
        },
        configuracao.jwt_secret,
        algorithm="HS256",
    )


def validar_token(token: str, cfg: Settings | None = None) -> dict:
    """Valida assinatura, expiração, emissor, audiência e sujeito do token."""
    configuracao = cfg or config.settings
    if not configuracao.segredos_utilizaveis:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        dados = jwt.decode(
            token,
            configuracao.jwt_secret,
            algorithms=["HS256"],
            audience=AUDIENCIA,
            issuer=EMISSOR,
            options={"require": ["exp", "iat", "sub", "aud", "iss"]},
        )
        validar_sub(dados.get("sub"))
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    return dados


def exigir_admin(
    credenciais: HTTPAuthorizationCredentials | None = Depends(portador),
) -> dict:
    """Dependency que exige um Bearer token válido."""
    if not credenciais:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Informe o token Bearer.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return validar_token(credenciais.credentials)


# Alias usado pelos roteadores de alertas e embeddings. Mantém o mesmo contrato:
# devolve o payload do JWT (com ``sub``) para identificar o usuário autenticado.
obter_usuario_atual = exigir_admin


def usuario_opcional(
    credenciais: HTTPAuthorizationCredentials | None = Depends(portador),
) -> dict | None:
    """Autenticação opcional: mantém a busca pública (demo) e aplica quota
    somente quando um token válido é enviado pelo cliente."""
    if not credenciais:
        return None
    return validar_token(credenciais.credentials)


# --- Hash de senha (Sprint 1) ---------------------------------------------
# PBKDF2-HMAC-SHA256 nativo do Python: sem dependências extras e resistente a
# força bruta. Formato guardado: pbkdf2_sha256$<iteracoes>$<salt>$<hash>.
_SALT_BYTES = 16
_ITERACOES = 210_000


def hash_senha(senha: str) -> str:
    """Gera um hash salgado de senha no formato ``pbkdf2_sha256$...``."""
    if not isinstance(senha, str):
        raise ValueError("Senha inválida.")
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, _ITERACOES)
    return f"pbkdf2_sha256${_ITERACOES}${salt.hex()}${digest.hex()}"


def verificar_senha(senha: str, armazenado: str) -> bool:
    """Confere uma senha contra o hash salgado, em tempo constante."""
    if not isinstance(senha, str) or not isinstance(armazenado, str):
        return False
    try:
        algoritmo, iteracoes_texto, salt_hex, digest_hex = armazenado.split("$", 3)
        if algoritmo != "pbkdf2_sha256":
            return False
        iteracoes = int(iteracoes_texto)
        salt = bytes.fromhex(salt_hex)
        esperado = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    calculado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, iteracoes)
    return hmac.compare_digest(calculado, esperado)
