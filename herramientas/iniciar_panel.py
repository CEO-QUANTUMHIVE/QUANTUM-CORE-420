"""Levanta el panel con las variables del .env.local de la raíz.

Next busca su `.env.local` dentro de `interfaz/`, pero el archivo real vive en
la raíz del repositorio y ahí se queda: duplicar secretos en dos lugares es
pedir que uno de los dos se desactualice o se filtre.

Este lanzador lee la raíz, arma el entorno y ejecuta `npm run dev`.

    python herramientas/iniciar_panel.py
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ENV = REPO / ".env.local"
INTERFAZ = REPO / "interfaz"

INICIO_PEM = "-----BEGIN"
FIN_PEM = "-----END"


def leer_variables() -> dict[str, str]:
    """Lee el .env.local admitiendo valores de una línea y bloques PEM."""
    if not ENV.exists():
        raise SystemExit(f"No existe {ENV}")

    lineas = ENV.read_text(encoding="utf-8", errors="replace").splitlines()
    variables: dict[str, str] = {}
    indice = 0

    while indice < len(lineas):
        coincidencia = re.match(r"^\s*([A-Z][A-Z0-9_]*)\s*=\s*(.*)$", lineas[indice])
        if not coincidencia:
            indice += 1
            continue

        nombre, valor = coincidencia.group(1), coincidencia.group(2)

        if INICIO_PEM in valor and FIN_PEM not in valor:
            partes = [valor.lstrip("\"'")]
            indice += 1
            while indice < len(lineas):
                partes.append(lineas[indice])
                if FIN_PEM in lineas[indice]:
                    break
                indice += 1
            valor = "\n".join(partes)

        variables[nombre] = valor.strip().strip("\"'")
        indice += 1

    return variables


def escribir_env_de_interfaz(variables: dict[str, str]) -> Path:
    """Copia las variables al .env.local que lee Vite.

    Las rutas del panel corren en el entorno aislado de Cloudflare y no ven
    `process.env` del proceso padre; Vite sólo inyecta lo que encuentra en el
    `.env.local` de `interfaz/`. Ese archivo es generado y está ignorado por
    git: la fuente sigue siendo el de la raíz.
    """
    destino = INTERFAZ / ".env.local"
    lineas = ["# GENERADO por herramientas/iniciar_panel.py — no editar a mano.",
              "# La fuente es el .env.local de la raíz del repositorio.", ""]
    for nombre, valor in variables.items():
        if "\n" in valor:
            # Un PEM multilínea entra escapado, que es como lo lee Vite.
            lineas.append(f'{nombre}="{valor}"'.replace("\n", "\\n"))
        elif "$" in valor:
            # Vite expande `$NOMBRE` dentro de los valores, así que un secreto
            # con `$` —una clave, por ejemplo— llega vacío o mutilado si va
            # suelto. Entre comillas simples se lee tal cual.
            lineas.append(f"{nombre}='{valor}'")
        else:
            lineas.append(f"{nombre}={valor}")
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return destino


def token_de_gcloud() -> str:
    """Pide a gcloud un token de acceso para Vertex AI.

    Vertex no usa una clave de API: usa la sesión de `gcloud`. El token dura
    una hora, así que se pide en cada arranque. Si vence, el panel devuelve un
    401 con la pista de reiniciar. Para producción hace falta una cuenta de
    servicio, no la sesión personal.
    """
    try:
        salida = subprocess.run(
            ["gcloud", "auth", "print-access-token"],
            capture_output=True, text=True, timeout=30, shell=(os.name == "nt"),
        )
    except Exception:
        return ""
    return salida.stdout.strip() if salida.returncode == 0 else ""


def main() -> None:
    variables = leer_variables()

    if (variables.get("GCP_PROJECT") or "").strip():
        token = token_de_gcloud()
        if token:
            variables["GCP_ACCESS_TOKEN"] = token

    entorno = {**os.environ, **variables}
    escribir_env_de_interfaz(variables)

    cerebros = {
        "Groq": "GROQ_API_KEY",
        "Vertex AI": "GCP_ACCESS_TOKEN",
        "Azure": "AZURE_OPENAI_API_KEY",
        "OpenAI": "OPENAI_API_KEY",
        "OpenRouter": "OPENROUTER_API_KEY",
        "Gemini": "GOOGLE_API_KEY",
        "DeepSeek": "DEEPSEEK_API_KEY",
        "Alibaba": "DASHSCOPE_API_KEY",
    }
    listos = [n for n, v in cerebros.items() if (variables.get(v) or "").strip()]
    faltan = [f"{n} ({v})" for n, v in cerebros.items() if not (variables.get(v) or "").strip()]

    print(f"Variables cargadas: {len(variables)}")
    print(f"Cerebros disponibles: {', '.join(listos) if listos else 'NINGUNO'}")
    if faltan:
        print(f"Sin credencial: {', '.join(faltan)}")
    if not listos:
        print("\nAVISO: sin al menos un cerebro, el chat de Dominus no va a responder.")

    github = "sí" if (variables.get("GITHUB_APP_ID") or "").strip() else "NO"
    print(f"GitHub App configurada: {github}")
    print(f"\nPanel en http://localhost:3000/dominus\n")

    subprocess.run(
        ["npm.cmd" if os.name == "nt" else "npm", "run", "dev"],
        cwd=INTERFAZ,
        env=entorno,
        check=False,
    )


if __name__ == "__main__":
    main()
