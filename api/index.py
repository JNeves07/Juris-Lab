"""Entrypoint serverless da Vercel.

O codigo da aplicacao vive em ``backend/app``. Como o runtime @vercel/python
executa com o cwd na raiz do projeto, o caminho do backend precisa entrar no
sys.path antes de importar ``app.main``.
"""
from __future__ import annotations

import sys
from pathlib import Path

from mangum import Mangum

BACKEND = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.main import app  # noqa: E402 (path do backend ajustado acima)

handler = Mangum(app, lifespan="off")
__all__ = ["app", "handler"]
