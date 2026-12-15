"""Pastas pessoais e organização de decisões."""
from __future__ import annotations

from fastapi import Depends, APIRouter, HTTPException

from app import db
from app.schemas import Nome
from app.security import exigir_admin

router = APIRouter()


@router.get("/api/pastas")
def listar_pastas(_: dict = Depends(exigir_admin)):
    """Lista as pastas do usuário autenticado."""
    usuario_id = int(_.get("sub", "0"))
    return db.q(
        "SELECT id, nome, pai_id FROM pastas WHERE usuario_id = %s ORDER BY nome",
        (usuario_id,),
    )


@router.post("/api/pastas", status_code=201)
def criar_pasta(body: Nome, _: dict = Depends(exigir_admin)):
    """Cria uma nova pasta para o usuário autenticado."""
    usuario_id = int(_.get("sub", "0"))
    return db.q(
        """
        INSERT INTO pastas (usuario_id, nome, pai_id)
        VALUES (%s, %s, %s)
        RETURNING id, nome, pai_id
        """,
        (usuario_id, body.nome, body.pai_id),
        one=True,
        write=True,
    )


@router.post("/api/pastas/{pasta_id}/decisoes/{decisao_id}")
def salvar_decisao(pasta_id: int, decisao_id: int, _: dict = Depends(exigir_admin)):
    """Vincula uma decisão a uma pasta do usuário."""
    usuario_id = int(_.get("sub", "0"))
    pertence = db.q(
        "SELECT id FROM pastas WHERE id = %s AND usuario_id = %s",
        (pasta_id, usuario_id),
        one=True,
    )
    if not pertence:
        raise HTTPException(status_code=404, detail="Pasta não encontrada.")
    db.q(
        """
        INSERT INTO pasta_decisao (pasta_id, decisao_id)
        VALUES (%s, %s)
        ON CONFLICT DO NOTHING
        """,
        (pasta_id, decisao_id),
        write=True,
    )
    return {"ok": True}
