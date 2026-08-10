"""Validación criptográfica de webhooks de GitHub.

GitHub firma cada entrega con HMAC-SHA256 usando el secreto de la App.
El encabezado se llama X-Hub-Signature-256 y su valor tiene la forma
'sha256=<hex>'. Se usa compare_digest para evitar ataques de tiempo.

Esta validación debe ejecutarse ANTES de cualquier escritura en la base.
"""

from __future__ import annotations

import hashlib
import hmac
import os


class FirmaInvalida(ValueError):
    pass


class FechaFueraDeVentana(ValueError):
    pass


def validar_firma(cuerpo_crudo: bytes, encabezado_firma: str | None) -> None:
    """Lanza FirmaInvalida si el webhook no supera la verificación HMAC-SHA256.

    Args:
        cuerpo_crudo: bytes exactos del cuerpo HTTP, sin decodificar.
        encabezado_firma: valor del encabezado X-Hub-Signature-256.

    Raises:
        FirmaInvalida: si el encabezado falta, tiene formato incorrecto o
            la firma no coincide.
    """
    secreto = os.environ.get("GITHUB_APP_WEBHOOK_SECRET", "")
    if not secreto:
        raise FirmaInvalida("GITHUB_APP_WEBHOOK_SECRET_no_configurado")

    if not encabezado_firma or not encabezado_firma.startswith("sha256="):
        raise FirmaInvalida("encabezado_firma_ausente_o_invalido")

    firma_recibida = encabezado_firma[7:]
    firma_esperada = hmac.new(
        secreto.encode(), cuerpo_crudo, hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(firma_esperada, firma_recibida):
        raise FirmaInvalida("firma_no_coincide")
