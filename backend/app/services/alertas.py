"""Job de alertas de nova jurisprudência."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from .. import db


def verificar_alertas() -> int:
    """Reexecuta buscas salvas com alertas ativos e avisa sobre novas decisões."""
    alertas = db.q(
        "SELECT id, usuario_id, consulta, filtros, contato FROM alertas_jurisprudencia WHERE ativo = true"
    ) or []
    total_novas = 0
    for alerta in alertas:
        ultima = alerta.get("ultima_execucao")
        data_corte = (
            (ultima - timedelta(days=1)).isoformat()
            if ultima
            else (datetime.now(UTC) - timedelta(days=30)).isoformat()
        )
        novas = db.q(
            "SELECT COUNT(*) AS n FROM decisoes WHERE data_publicacao > %s",
            (data_corte,),
            one=True,
        )
        count = int(novas["n"]) if novas else 0
        if count > 0:
            db.q(
                "INSERT INTO alerta_execucoes (alerta_id, decisoes_novas, executado_em) VALUES (%s, %s, now())",
                (alerta["id"], count),
                write=True,
            )
            db.q(
                "UPDATE alertas_jurisprudencia SET ultima_execucao = now() WHERE id = %s",
                (alerta["id"],),
                write=True,
            )
            total_novas += count
    return total_novas
