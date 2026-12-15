"""Pagamentos com Stripe: checkout e webhook de assinatura.

O Stripe é opcional: se a biblioteca não estiver instalada (por exemplo em
uma demo serverless), as rotas respondem 501 em vez de derrubar a aplicação.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from app import db
from app.config import settings
from app.schemas import CheckoutIn, CheckoutOut
from app.security import exigir_admin

router = APIRouter()


def _stripe():
    """Carrega o Stripe sob demanda; devolve None se não estiver disponível."""
    try:
        import stripe
    except ImportError:
        return None
    if settings.stripe_secret_key:
        stripe.api_key = settings.stripe_secret_key
    return stripe


@router.post("/api/paywall/checkout", response_model=CheckoutOut)
def checkout(body: CheckoutIn, _: dict = Depends(exigir_admin)):
    """Cria uma sessão de checkout no Stripe para o plano escolhido."""
    stripe = _stripe()
    if stripe is None or not settings.stripe_secret_key:
        raise HTTPException(status_code=501, detail="Stripe não configurado.")

    usuario_id = int(_.get("sub", "0"))
    precos = {
        "advogado": 7900,      # R$ 79,00 em centavos
        "escritorio": 29900,   # R$ 299,00 em centavos
    }
    if body.plano not in precos:
        raise HTTPException(status_code=400, detail="Plano inválido.")

    sessao = stripe.checkout.Session.create(
        mode="subscription",
        payment_method_types=["card"],
        line_items=[{
            "price_data": {
                "currency": "brl",
                "product_data": {"name": f"Juris-Lab - {body.plano}"},
                "unit_amount": precos[body.plano],
                "recurring": {"interval": "month"},
            },
            "quantity": 1,
        }],
        metadata={"usuario_id": str(usuario_id), "plano": body.plano},
        success_url="https://app.jurislab.com.br/pagina/sucesso",
        cancel_url="https://app.jurislab.com.br/pagina/cancelado",
    )
    return CheckoutOut(url=sessao.url)


@router.post("/api/paywall/webhook")
async def webhook(request: Request):
    """Recebe eventos do Stripe e atualiza a assinatura do usuário."""
    stripe = _stripe()
    if stripe is None or not settings.stripe_webhook_secret:
        raise HTTPException(status_code=501, detail="Webhook não configurado.")

    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        evento = stripe.Webhook.construct_event(payload, sig, settings.stripe_webhook_secret)
    except stripe.error.SignatureVerificationError as exc:
        raise HTTPException(status_code=400, detail="Assinatura inválida.") from exc

    if evento["type"] == "checkout.session.completed":
        sessao = evento["data"]["object"]
        usuario_id = int(sessao["metadata"]["usuario_id"])
        plano = sessao["metadata"]["plano"]
        stripe_sub_id = sessao.get("subscription")

        db.q(
            """
            INSERT INTO assinaturas (usuario_id, plano, status, stripe_sub_id)
            VALUES (%s, %s, 'ativo', %s)
            ON CONFLICT (usuario_id) DO UPDATE
            SET plano = EXCLUDED.plano,
                status = 'ativo',
                stripe_sub_id = EXCLUDED.stripe_sub_id
            """,
            (usuario_id, plano, stripe_sub_id),
            write=True,
        )
        db.q(
            "UPDATE usuarios SET plano = %s WHERE id = %s",
            (plano, usuario_id),
            write=True,
        )

    return {"status": "ok"}
