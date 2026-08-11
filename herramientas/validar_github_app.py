"""Verifica que la GitHub App esté configurada y pueda emitir tokens.

Lee .env.local, genera el JWT de la App y solicita un token de instalación
real a GitHub. Nunca imprime la clave privada ni el token: sólo informa si
el circuito funciona y con qué alcance quedó el token.

Uso:
    python herramientas/validar_github_app.py <instalacion_id>
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

ENV = REPO / ".env.local"

CLAVE_PEM_INICIO = "-----BEGIN"
CLAVE_PEM_FIN = "-----END"


def cargar_variables() -> dict[str, str]:
    """Lee .env.local admitiendo valores de una línea y bloques PEM multilínea."""
    if not ENV.exists():
        raise RuntimeError("no existe .env.local")

    texto = ENV.read_text(encoding="utf-8", errors="replace")
    variables: dict[str, str] = {}

    lineas = texto.splitlines()
    indice = 0
    while indice < len(lineas):
        linea = lineas[indice]
        coincidencia = re.match(r"^\s*([A-Z][A-Z0-9_]*)\s*=\s*(.*)$", linea)
        if not coincidencia:
            indice += 1
            continue

        nombre, valor = coincidencia.group(1), coincidencia.group(2)

        # Bloque PEM escrito en varias líneas: acumular hasta el END.
        if CLAVE_PEM_INICIO in valor and CLAVE_PEM_FIN not in valor:
            partes = [valor.lstrip('"\'')]
            indice += 1
            while indice < len(lineas):
                partes.append(lineas[indice])
                if CLAVE_PEM_FIN in lineas[indice]:
                    break
                indice += 1
            valor = "\n".join(partes)

        variables[nombre] = valor.strip().strip('"\'')
        indice += 1

    return variables


def normalizar_pem(valor: str) -> str:
    """Convierte una clave con \\n escapados en un PEM real."""
    if "\\n" in valor and "\n" not in valor:
        return valor.replace("\\n", "\n")
    return valor


def informar_permisos(instalacion_id: int) -> dict:
    """Consulta los datos públicos de la instalación con el JWT de la App."""
    from nucleo.github_app.tokens import _generar_jwt_app

    jwt = _generar_jwt_app(int(os.environ["GITHUB_APP_ID"]), os.environ["GITHUB_APP_PRIVATE_KEY"].encode())
    peticion = urllib.request.Request(
        f"https://api.github.com/app/installations/{instalacion_id}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {jwt}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(peticion, timeout=10) as respuesta:
        return json.loads(respuesta.read())


def main() -> None:
    if len(sys.argv) != 2:
        print("uso: python herramientas/validar_github_app.py <instalacion_id>")
        sys.exit(1)

    instalacion_id = int(sys.argv[1])
    variables = cargar_variables()

    faltantes = [
        nombre
        for nombre in ("GITHUB_APP_ID", "GITHUB_APP_PRIVATE_KEY", "GITHUB_APP_WEBHOOK_SECRET")
        if not variables.get(nombre)
    ]
    if faltantes:
        print(f"FALTA en .env.local: {', '.join(faltantes)}")
        sys.exit(1)

    os.environ["GITHUB_APP_ID"] = variables["GITHUB_APP_ID"]
    os.environ["GITHUB_APP_PRIVATE_KEY"] = normalizar_pem(variables["GITHUB_APP_PRIVATE_KEY"])
    os.environ["GITHUB_APP_WEBHOOK_SECRET"] = variables["GITHUB_APP_WEBHOOK_SECRET"]

    clave = os.environ["GITHUB_APP_PRIVATE_KEY"]
    if CLAVE_PEM_INICIO not in clave or CLAVE_PEM_FIN not in clave:
        print("GITHUB_APP_PRIVATE_KEY no parece un PEM completo (falta BEGIN o END)")
        sys.exit(1)

    print(f"Variables presentes. App ID: {os.environ['GITHUB_APP_ID']}")
    print(f"Clave PEM: {len(clave.splitlines())} líneas")
    print(f"Secreto de webhook: {len(os.environ['GITHUB_APP_WEBHOOK_SECRET'])} caracteres")
    print()

    from nucleo.github_app.tokens import ErrorDeToken, obtener_token_instalacion

    try:
        instalacion = informar_permisos(instalacion_id)
    except urllib.error.HTTPError as error:
        print(f"ERROR consultando la instalación: HTTP {error.code}")
        print(error.read().decode(errors="replace")[:400])
        sys.exit(1)

    cuenta = instalacion.get("account") or {}
    print(f"Instalación {instalacion_id}")
    print(f"  cuenta: {cuenta.get('login')}")
    print(f"  alcance de repositorios: {instalacion.get('repository_selection')}")
    print(f"  permisos: {json.dumps(instalacion.get('permissions', {}), sort_keys=True)}")
    print(f"  eventos: {sorted(instalacion.get('events', []))}")
    print()

    try:
        token = obtener_token_instalacion(instalacion_id)
    except ErrorDeToken as error:
        print(f"ERROR obteniendo token de instalación: {error}")
        sys.exit(1)

    # Nunca se imprime el token: sólo la evidencia de que existe y sirve.
    print(f"Token de instalación emitido correctamente ({len(token)} caracteres, no se muestra).")

    peticion = urllib.request.Request(
        "https://api.github.com/installation/repositories",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(peticion, timeout=10) as respuesta:
        datos = json.loads(respuesta.read())

    print(f"Repositorios alcanzables con ese token: {datos.get('total_count')}")
    for repositorio in datos.get("repositories", []):
        print(f"  - {repositorio['full_name']} (id GitHub {repositorio['id']})")

    print()
    print("La GitHub App está operativa.")


if __name__ == "__main__":
    main()
