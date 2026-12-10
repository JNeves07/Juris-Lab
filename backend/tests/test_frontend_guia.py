"""Validações estáticas do guia rápido do front-end."""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FRONT = RAIZ / "frontend"


def test_guia_rapido_presente_no_html():
    html = (FRONT / "index.html").read_text(encoding="utf-8")
    assert 'id="guia"' in html
    assert 'data-action="abrir-guia"' in html
    assert 'data-action="fechar-guia"' in html
    assert html.count('data-action="exemplo"') >= 3
    for termo in ("dano moral", "plano de saúde", "prisão preventiva"):
        assert termo in html


def test_js_trata_acoes_do_guia_e_persiste_dispensa():
    js = (FRONT / "js" / "app.js").read_text(encoding="utf-8")
    for trecho in (
        'case "abrir-guia"',
        'case "fechar-guia"',
        'case "exemplo"',
        "abrirGuia",
        "fecharGuia",
        "GUIA_CHAVE",
        "localStorage.setItem(GUIA_CHAVE",
    ):
        assert trecho in js
