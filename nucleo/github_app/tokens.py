"""Tokens de instalación de la GitHub App.

Flujo:
1. Generamos un JWT RS256 firmado con la clave privada de la App.
2. Usamos ese JWT para solicitar un token de instalación a GitHub.
3. El token de instalación tiene vigencia máxima de 1 hora y queda acotado
   al repositorio autorizado y a los permisos declarados.
4. Nunca almacenamos el token crudo: el llamador lo usa de inmediato.
5. La clave privada vive en la variable GITHUB_APP_PRIVATE_KEY (PEM).

Referencia: https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app
"""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.request
import urllib.error

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


class ErrorDeToken(RuntimeError):
    pass


# ── JWT ───────────────────────────────────────────────────────────────────

def _b64url(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode()


def _generar_jwt_app(app_id: int, clave_pem: bytes) -> str:
    """Genera un JWT RS256 válido por 9 minutos para autenticar la App."""
    ahora = int(time.time())
    cabecera = _b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    carga = _b64url(
        json.dumps({"iat": ahora - 60, "exp": ahora + 540, "iss": str(app_id)}).encode()
    )
    datos_a_firmar = f"{cabecera}.{carga}".encode()

    clave = serialization.load_pem_private_key(clave_pem, password=None)
    firma = clave.sign(datos_a_firmar, padding.PKCS1v15(), hashes.SHA256())

    return f"{cabecera}.{carga}.{_b64url(firma)}"


# ── Token de instalación ──────────────────────────────────────────────────

def obtener_token_instalacion(
    instalacion_id: int,
    repositorio_ids_github: list[int] | None = None,
    permisos: dict[str, str] | None = None,
) -> str:
    """Solicita un token de instalación a GitHub y lo devuelve.

    El token tiene vigencia de 1 hora y solo da acceso a los repositorios
    indicados con los permisos declarados. No se almacena en ningún lado;
    el llamador debe usarlo de inmediato.

    Args:
        instalacion_id: ID numérico de la instalación de GitHub.
        repositorio_ids_github: lista de IDs numéricos de GitHub para
            acotar el token. Si es None se aplican los permisos de la
            instalación completa.
        permisos: dict de permisos requeridos, p. ej.
            {"contents": "write", "checks": "read"}.

    Returns:
        Token de instalación en texto plano.

    Raises:
        ErrorDeToken: si falta configuración o GitHub devuelve un error.
    """
    raw_id = os.environ.get("GITHUB_APP_ID", "")
    raw_key = os.environ.get("GITHUB_APP_PRIVATE_KEY", "")

    if not raw_id or not raw_key:
        raise ErrorDeToken("GITHUB_APP_ID_o_GITHUB_APP_PRIVATE_KEY_no_configurados")

    try:
        app_id = int(raw_id)
    except ValueError as exc:
        raise ErrorDeToken("GITHUB_APP_ID_no_es_entero") from exc

    clave_pem = raw_key.encode()
    jwt = _generar_jwt_app(app_id, clave_pem)

    cuerpo: dict[str, object] = {}
    if repositorio_ids_github:
        cuerpo["repository_ids"] = repositorio_ids_github
    if permisos:
        cuerpo["permissions"] = permisos

    datos = json.dumps(cuerpo).encode()
    url = f"https://api.github.com/app/installations/{instalacion_id}/access_tokens"

    req = urllib.request.Request(
        url,
        data=datos,
        method="POST",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {jwt}",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            respuesta = json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode(errors="replace")
        raise ErrorDeToken(f"github_api_error_{exc.code}: {detalle}") from exc
    except Exception as exc:
        raise ErrorDeToken(f"error_red: {exc}") from exc

    token = respuesta.get("token")
    if not isinstance(token, str) or not token:
        raise ErrorDeToken("respuesta_github_sin_token")

    return token


def renovar_token_instalacion(
    instalacion_id: int,
    repositorio_ids_github: list[int] | None = None,
    permisos: dict[str, str] | None = None,
) -> str:
    """Alias semántico para dejar claro que la renovación conserva el mismo alcance."""
    return obtener_token_instalacion(instalacion_id, repositorio_ids_github, permisos)
