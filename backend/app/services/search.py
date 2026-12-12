"""Busca híbrida: full-text (tsvector) + semântica (pgvector cosine) com fusão RRF."""
from __future__ import annotations

from typing import Any

from .. import db


def buscar_hibrida(consulta: str, embedding: list[float], limite: int = 20) -> list[dict[str, Any]]:
    """Executa busca híbrida e retorna decisões ranqueadas por fusão RRF."""
    sql_fts = """
        SELECT d.id, d.numero_processo, d.classe, d.relator,
               to_char(d.data_publicacao, 'DD/MM/YYYY') AS data_publicacao,
               d.ementa, d.tese, d.status, d.fonte,
               ts_rank_cd(d.busca, plainto_tsquery('pt_unaccent', %s)) AS rank_fts
        FROM decisoes d
        WHERE d.busca @@ plainto_tsquery('pt_unaccent', %s)
        ORDER BY rank_fts DESC
        LIMIT %s
    """
    resultados_fts = db.q(sql_fts, (consulta, consulta, limite)) or []

    embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
    sql_sem = """
        SELECT d.id, d.numero_processo, d.classe, d.relator,
               to_char(d.data_publicacao, 'DD/MM/YYYY') AS data_publicacao,
               d.ementa, d.tese, d.status, d.fonte,
               1 - (e.embedding <=> %s::vector) AS rank_sem
        FROM decisoes d
        JOIN decisao_embeddings e ON e.decisao_id = d.id
        ORDER BY e.embedding <=> %s::vector
        LIMIT %s
    """
    resultados_sem = db.q(sql_sem, (embedding_str, embedding_str, limite)) or []

    k = 60
    scores: dict[int, float] = {}
    itens: dict[int, dict[str, Any]] = {}

    for rank, item in enumerate(resultados_fts, start=1):
        id_ = item["id"]
        scores[id_] = scores.get(id_, 0.0) + 1.0 / (k + rank)
        itens[id_] = item

    for rank, item in enumerate(resultados_sem, start=1):
        id_ = item["id"]
        scores[id_] = scores.get(id_, 0.0) + 1.0 / (k + rank)
        if id_ not in itens:
            itens[id_] = item

    ordenados = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:limite]
    return [itens[id_] for id_, _ in ordenados]
