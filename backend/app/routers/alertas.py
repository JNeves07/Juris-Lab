"""Endpoints de alertas de nova jurisprudência."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from .. import db
from ..security import obter_usuario_atual
from ..services.alertas import verificar_alertas

router = APIRouter(prefix="/alertas", tags=["alertas"])


class AlertaIn(BaseModel):
    consulta: str
    canal: str = "email"
    contato: str
    filtros: dict = {}


@router.post("")
def criar_alerta(body: AlertaIn, usuario: dict = Depends(obter_usuario_atual)):
    return db.q(
        """
        INSERT INTO alertas_jurisprudencia (usuario_id, consulta, canal, contato, filtros)
        VALUES (%s, %s, %s, %s, %s::jsonb)
        RETURNING id, consulta, canal, contato, ativo, criado_em
        """,
        (usuario["sub"], body.consulta, body.canal, body.contato, db.jsonb(body.filtros)),
        one=True,
        write=True,
    )


@router.post("/executar")
def executar_alertas(usuario: dict = Depends(obter_usuario_atual)):
    total = verificar_alertas()
    return {"status": "ok", "novas_decisoes": total}
