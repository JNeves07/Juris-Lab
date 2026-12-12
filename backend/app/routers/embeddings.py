"""Endpoints de geração de embeddings para decisões."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import db
from ..security import obter_usuario_atual

router = APIRouter(prefix="/embeddings", tags=["embeddings"])


class GerarEmbeddingIn(BaseModel):
    decisao_id: int
    texto: str


@router.post("")
async def gerar_embedding_decisao(body: GerarEmbeddingIn, usuario: dict = Depends(obter_usuario_atual)):
    try:
        from ..services.embeddings import gerar_embedding

        embedding = await gerar_embedding(body.texto)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao gerar embedding: {exc}") from exc

    embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
    db.q(
        """
        INSERT INTO decisao_embeddings (decisao_id, modelo, embedding)
        VALUES (%s, 'text-embedding-3-small', %s::vector)
        ON CONFLICT (decisao_id) DO UPDATE
        SET modelo = EXCLUDED.modelo, embedding = EXCLUDED.embedding, criado_em = now()
        """,
        (body.decisao_id, embedding_str),
        write=True,
    )
    return {"status": "ok", "decisao_id": body.decisao_id}
