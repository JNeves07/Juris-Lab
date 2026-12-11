"""Autenticação de usuários: cadastro, login e perfil."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status, Depends

from app import db
from app.config import settings
from app.schemas import CadastroIn, LoginIn, TokenOut, MeOut
from app.security import criar_token, hash_senha, verificar_senha, exigir_admin

router = APIRouter()


@router.post("/api/auth/cadastro", response_model=TokenOut, status_code=201)
def cadastro(body: CadastroIn):
    """Cadastra um novo usuário no plano gratuito."""
    existente = db.q(
        "SELECT id FROM usuarios WHERE email = %s", (body.email,), one=True
    )
    if existente:
        raise HTTPException(status_code=409, detail="E-mail já cadastrado.")

    nova = db.q(
        """
        INSERT INTO usuarios (email, senha_hash, nome, papel, plano)
        VALUES (%s, %s, %s, 'aluno', 'gratuito')
        RETURNING id, email, plano
        """,
        (body.email, hash_senha(body.senha), body.nome),
        one=True,
        write=True,
    )
    return TokenOut(
        access_token=criar_token(nova["id"], body.email),
        usuario_id=nova["id"],
        email=nova["email"],
        plano=nova["plano"],
    )


@router.post("/api/auth/login", response_model=TokenOut)
def login(body: LoginIn):
    """Autentica usuário e retorna token de acesso."""
    usuario = db.q(
        "SELECT id, email, senha_hash, plano FROM usuarios WHERE email = %s",
        (body.email,),
        one=True,
    )
    if not usuario or not verificar_senha(body.senha, usuario["senha_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais inválidas.")
    return TokenOut(
        access_token=criar_token(usuario["id"], usuario["email"]),
        usuario_id=usuario["id"],
        email=usuario["email"],
        plano=usuario["plano"],
    )


@router.get("/api/auth/me", response_model=MeOut)
def me(_: dict = Depends(exigir_admin)):
    """Retorna o perfil do usuário autenticado com quotas restantes."""
    # exigir_admin valida o token, mas precisamos do usuário do sub.
    # Para simplificar, exigir_admin já retorna o payload do JWT com sub = id.
    usuario_id = int(_.get("sub", "0"))
    usuario = db.q(
        "SELECT id, email, nome, plano FROM usuarios WHERE id = %s",
        (usuario_id,),
        one=True,
    )
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    total_decisoes = db.q(
        """
        SELECT COUNT(*) AS n
        FROM pasta_decisao pd
        JOIN pastas p ON pd.pasta_id = p.id
        WHERE p.usuario_id = %s
        """,
        (usuario_id,),
        one=True,
    ) or {"n": 0}

    return MeOut(
        id=usuario["id"],
        email=usuario["email"],
        nome=usuario["nome"],
        plano=usuario["plano"],
        buscas_restantes=max(0, settings.plano_gratuito_limite_buscas),
        decisoes_salvas=int(total_decisoes["n"]),
    )
