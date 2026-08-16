"""Da de alta un departamento sin pasar por el panel.

Hace lo mismo que la pestaña Conexiones —departamento, repositorio, CEO de
servicio y conexión, todo en una transacción— pero desde la línea de comando,
que es lo que sirve cuando el panel no está levantado o cuando querés dejar el
alta anotada en un script.

    python herramientas/registrar_departamento.py fabrica-de-agentes \\
        "Fábrica de Agentes" CEO-QUANTUMHIVE/FABRICA-DE-AGENTES

Es idempotente: correrlo dos veces sobre el mismo código actualiza en vez de
duplicar.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.iniciar_panel import leer_variables as leer_variables_del_entorno  # noqa: E402
from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402


def main() -> None:
    analizador = argparse.ArgumentParser(description="Da de alta un departamento.")
    analizador.add_argument("codigo", help="código en minúsculas con guiones, p. ej. fabrica-de-agentes")
    analizador.add_argument("nombre", help="nombre visible, p. ej. «Fábrica de Agentes»")
    analizador.add_argument("repositorio", help="propietario/repositorio en GitHub")
    analizador.add_argument("--descripcion", default="", help="para qué es el departamento")
    analizador.add_argument("--prefijo-rama", default="quantumcore/",
                            help="único prefijo de rama donde el agente puede escribir")
    argumentos = analizador.parse_args()

    if "/" not in argumentos.repositorio:
        raise SystemExit("El repositorio va como «propietario/nombre».")

    instalacion = leer_variables_del_entorno().get("GITHUB_APP_INSTALLATION_ID", "").strip()
    if not instalacion:
        raise SystemExit("Falta GITHUB_APP_INSTALLATION_ID en .env.local.")

    with psycopg.connect(**cargar_configuracion(), autocommit=False) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                "select quantumcore.registrar_departamento(%s,%s,%s,%s,%s,%s,%s,%s)",
                (argumentos.codigo, argumentos.nombre, argumentos.descripcion,
                 f"https://github.com/{argumentos.repositorio}", argumentos.repositorio,
                 argumentos.prefijo_rama, int(instalacion), "https"),
            )
            resultado = cursor.fetchone()[0]
        conexion.commit()

    print(f"Departamento «{argumentos.nombre}» dado de alta.")
    print(json.dumps(resultado, indent=2))
    print()
    print("Para darle cuerpo a su CEO, cloná el repositorio y corré:")
    print(f'  python herramientas/ceo_departamental.py {argumentos.codigo} "<ruta local>"')


if __name__ == "__main__":
    main()
