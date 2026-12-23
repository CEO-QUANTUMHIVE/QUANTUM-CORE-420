"""Suma un repositorio más a un departamento que ya existe.

Sirve cuando un departamento tiene varios componentes, cada uno con su
repositorio: por ejemplo la Biblioteca Inteligente, con su repositorio
original y la app PWA con backend Neon. Sigue siendo un solo departamento
con un solo CEO.

A diferencia de `registrar_departamento.py`, no crea el departamento, no
toca su nombre, descripción, CEO ni conexión principal, y se niega a mover
un repositorio que ya pertenece a otro departamento.

    python herramientas/vincular_repositorio.py biblioteca-inteligente app-pwa \\
        CEO-QUANTUMHIVE/app-biblioteca-inteligente-

Es idempotente: correrlo dos veces con los mismos datos no duplica nada.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

_CODIGO = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_REPOSITORIO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_PREFIJO = re.compile(r"^[a-z][a-z0-9/_-]{0,49}/$")


def validar_argumentos(departamento: str, componente: str, repositorio: str,
                       prefijo_rama: str) -> None:
    """Rechaza antes de conectarse lo mismo que rechazaría la base."""
    if not _CODIGO.match(departamento):
        raise SystemExit("El departamento va en minúsculas con guiones.")
    if not _CODIGO.match(componente) or componente == "repositorio":
        raise SystemExit(
            "El componente va en minúsculas con guiones, y «repositorio» está "
            "reservado para la conexión principal."
        )
    if not _REPOSITORIO.match(repositorio):
        raise SystemExit("El repositorio va como «propietario/nombre».")
    if not _PREFIJO.match(prefijo_rama):
        raise SystemExit("El prefijo de rama termina en «/», p. ej. «quantumcore/».")


def main() -> None:
    analizador = argparse.ArgumentParser(
        description="Suma un repositorio a un departamento existente."
    )
    analizador.add_argument("departamento", help="código del departamento, p. ej. biblioteca-inteligente")
    analizador.add_argument("componente", help="nombre del componente, p. ej. app-pwa")
    analizador.add_argument("repositorio", help="propietario/repositorio en GitHub")
    analizador.add_argument("--prefijo-rama", default="quantumcore/",
                            help="único prefijo de rama donde el agente puede escribir")
    argumentos = analizador.parse_args()

    validar_argumentos(argumentos.departamento, argumentos.componente,
                       argumentos.repositorio, argumentos.prefijo_rama)

    # Se importan acá para que la validación y las pruebas no necesiten la base.
    import psycopg

    from herramientas.iniciar_panel import leer_variables as leer_variables_del_entorno
    from herramientas.validar_fase_2_remota import cargar_configuracion

    instalacion = leer_variables_del_entorno().get("GITHUB_APP_INSTALLATION_ID", "").strip()
    if not instalacion:
        raise SystemExit("Falta GITHUB_APP_INSTALLATION_ID en .env.local.")

    with psycopg.connect(**cargar_configuracion(), autocommit=False) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                "select quantumcore.vincular_repositorio_a_departamento(%s,%s,%s,%s,%s,%s,%s)",
                (argumentos.departamento, argumentos.componente,
                 f"https://github.com/{argumentos.repositorio}", argumentos.repositorio,
                 argumentos.prefijo_rama, int(instalacion), "https"),
            )
            resultado = cursor.fetchone()[0]
        conexion.commit()

    if resultado.get("error"):
        raise SystemExit(f"No se vinculó: {resultado['error']}")

    print(f"«{argumentos.repositorio}» vinculado a «{argumentos.departamento}» "
          f"como componente «{argumentos.componente}».")
    print(json.dumps(resultado, indent=2))
    if not resultado.get("es_principal"):
        print()
        print("Ojo: los trabajos que delega Dominus siguen yendo al repositorio "
              "principal del departamento.")
    print()
    print("Para equipar el repositorio con su contexto:")
    print(f'  python herramientas/equipar_departamento.py {argumentos.departamento} '
          f'"<ruta local>" --repositorio {argumentos.repositorio}')


if __name__ == "__main__":
    main()
