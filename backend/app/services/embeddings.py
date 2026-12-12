"""Geração de embeddings para decisões jurídicas (OpenAI text-embedding-3-small)."""
from __future__ import annotations

import httpx

from ..config import settings


async def gerar_embedding(texto: str) -> list[float]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        resposta = await client.post(
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={"model": "text-embedding-3-small", "input": texto[:8000]},
        )
        resposta.raise_for_status()
        dados = resposta.json()
        return dados["data"][0]["embedding"]
